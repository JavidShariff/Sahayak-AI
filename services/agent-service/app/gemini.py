import logging
from app.agent_core.state import AgentState,AgentStopped
from google import genai
from google.genai import types
from app.agent_core.critic import critique
from app.agent_core.output_filter import find_unsafe_content
from app.agent_core.pii import mask_pii
from app.agent_core.cost import estimate_cost_inr
from app import config
from app.agent_core.policy import SYSTEM_INSTRUCTION
from app.retry import call_with_retries, call_with_retries_async, is_temporary_error
from app.tool_runner import run_tool_calls
from app.tools import READ_TOOLS
from app.agent_core.input_filter import find_injection

READ_TOOL_NAMES = {tool.__name__ for tool in READ_TOOLS}

logger = logging.getLogger(__name__)

MAX_TOOL_ROUNDS = 5
MAX_TOKENS_PER_RUN = 10_000


def shape(value) -> str:
    if isinstance(value, dict):
        return "dict(" + ", ".join(f"{k}: {type(v).__name__}" for k, v in value.items()) + ")"
    if isinstance(value, list):
        inner = type(value[0]).__name__ if value else "empty"
        return f"list[{inner}] of {len(value)}"
    return type(value).__name__


def describe(contents) -> list:
    summary = []
    for message in contents:
        for part in message.parts or []:
            if part.text:
                summary.append((message.role, "text", part.text))
            elif part.function_call:
                summary.append((message.role, "function_call", part.function_call.name, part.function_call.args))
            elif part.function_response:
                summary.append((message.role, "function_response", part.function_response.name, part.function_response.response))
    return summary


def ask_gemini(prompt: str, tools: list | None = None) -> str:
    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to your .env file.")

    client = genai.Client(
        api_key=config.GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=10000),
    )
    settings = types.GenerateContentConfig(tools=tools) if tools else None
    response = call_with_retries(
        lambda: client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
            config=settings,
        ),
        should_retry=is_temporary_error,
    )
    return response.text

async def ask_gemini_async(
        prompt: str,
        tools: list | None = None,
        history: list[tuple[str, str]] | None = None,
        usage_out:dict | None = None,
        ) -> str:
    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to your .env file.")

    logger.debug("[1] START | prompt=%r | tools=%s", mask_pii(prompt), [t.__name__ for t in (tools or [])])
    injection = find_injection(prompt)
    if injection:
        logger.warning("Input blocked by input filter | reason=%s", injection)
        raise AgentStopped("unsafe_input", "Message blocked by input filter.")
    client = genai.Client(
        api_key=config.GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=10000),
    )
    tool_by_name = {tool.__name__: tool for tool in (tools or [])}
    logger.debug("[2] tool_by_name | %s | keys=%s", shape(tool_by_name), list(tool_by_name))

    settings_args = {"system_instruction": SYSTEM_INSTRUCTION}
    if tools:
        settings_args["tools"] = tools
        settings_args["automatic_function_calling"] = types.AutomaticFunctionCallingConfig(
            disable=True
        )
    settings = types.GenerateContentConfig(**settings_args)

    past_messages = [
    types.Content(role=role, parts=[types.Part(text=text)])
    for role, text in (history or [])]
    state = AgentState(
        goal=prompt,
        messages= past_messages
        + [types.Content(role="user", parts=[types.Part(text=prompt)])],
        max_iterations=MAX_TOOL_ROUNDS,
        max_tokens=MAX_TOKENS_PER_RUN,
    )

    evidence: list[str] = []  # what the tools returned, for the critic
    critic_retry_used = False   
    while state.next_iteration():
        logger.debug("[3] ROUND %s | sending to Gemini | %s", state.iteration, describe(state.messages))
 
        response = await call_with_retries_async(
            lambda: client.aio.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=state.messages,
                config=settings,
            ),
            should_retry=is_temporary_error,
        )

        # Gemini reports token usage for this API request. Add it to the
        # conversation total so one run cannot keep using the model forever.
        usage = response.usage_metadata
        if usage is None or usage.total_token_count is None:
            raise RuntimeError("Gemini did not return token usage; cannot enforce the token budget.")
        has_token_budget_left = state.record_token_usage(usage.total_token_count)
        state.record_split_usage(usage.prompt_token_count, usage.candidates_token_count)
        if usage_out is not None:
            usage_out["input_tokens"] = state.input_tokens
            usage_out["output_tokens"] = state.output_tokens
            usage_out["cost_inr"] = estimate_cost_inr(state.input_tokens, state.output_tokens)
        logger.debug(
            "[usage] tokens_this_request=%s | tokens_this_run=%s | limit=%s",
            usage.total_token_count,
            state.tokens_used,
            state.max_tokens,
        )

        calls = response.function_calls or []
        logger.debug(
            "[4] ROUND %s | Gemini asked for %s tool(s) | %s",
            state.iteration,
            len(calls),
            [(c.name, c.args, shape(c.args)) for c in calls],
        )
        if not calls:
            if evidence:
                try:
                    verdict, critic_in, critic_out = await critique(
                        mask_pii("\n".join(evidence)), response.text or ""
                    )
                except Exception:
                    logger.exception("Critic failed; handing over to a human")
                    raise AgentStopped("unsafe_reply", "Critic unavailable.")
                state.record_token_usage(critic_in + critic_out)
                state.record_split_usage(critic_in, critic_out)
                logger.info(
                    "Critic checked | ok=%s | in=%s out=%s | reason=%s",
                    verdict.ok, critic_in, critic_out, verdict.reason,
                )
                if usage_out is not None:
                    usage_out["input_tokens"] = state.input_tokens
                    usage_out["output_tokens"] = state.output_tokens
                    usage_out["cost_inr"] = estimate_cost_inr(state.input_tokens, state.output_tokens)
                if not verdict.ok:
                    logger.warning("Critic rejected the draft | reason=%s", verdict.reason)
                    if critic_retry_used:
                        raise AgentStopped("unsafe_reply", "Reply blocked by critic.")
                    critic_retry_used = True
                    state.messages.append(response.candidates[0].content)
                    state.messages.append(
                        types.Content(
                            role="user",
                            parts=[types.Part(text=(
                                f"Your draft was rejected: {verdict.reason} "
                                "Rewrite it using only facts from the tool results. "
                                "If the tool results do not say it, do not claim it."
                            ))],
                        )
                    )
                    continue
            logger.info(
                "Run finished | input=%s output=%s | est_cost_inr=%.4f",
                state.input_tokens,
                state.output_tokens,
                estimate_cost_inr(state.input_tokens, state.output_tokens),
            )        
            if has_token_budget_left:
                state.stop("final_answer")
            unsafe_reason = find_unsafe_content(response.text or "")
            if unsafe_reason:
                logger.warning("Reply blocked by output filter | reason=%s", unsafe_reason)
                raise AgentStopped("unsafe_reply", "Reply blocked by output filter.")
            logger.debug("[5] ROUND %s | FINAL ANSWER | %r", state.iteration, mask_pii(response.text or ""))
            return response.text

        # Do not run tools or ask Gemini again after this response uses up the
        # budget. The response itself may be the one that reaches the limit.
        if not has_token_budget_left:
            logger.error(
                "Token budget reached | tokens_used=%s | limit=%s",
                state.tokens_used,
                state.max_tokens,
            )
            break

        state.messages.append(response.candidates[0].content)
        # Only run each exact tool request once during this conversation.
        # A repeated request gets an error result so Gemini can recover without
        # accidentally repeating a real action such as saving a booking.
        results_by_index = {}
        new_calls = []
        new_call_indexes = []
        for index, call in enumerate(calls):
            if state.record_tool_call(call.name, call.args, allow_repeat=call.name in READ_TOOL_NAMES):
                new_calls.append(call)
                new_call_indexes.append(index)
            else:
                logger.warning(
                    "[tool] REPEATED | name=%s | args=%s",
                    call.name,
                    call.args,
                )
                results_by_index[index] = {
                    "ok": False,
                    "error_code": "REPEATED_TOOL_CALL",
                    "hint": (
                        "You already made this exact tool request. Review its "
                        "previous result, or ask the customer for different information."
                    ),
                }

        new_results = await run_tool_calls(new_calls, tool_by_name)
        for index, result in zip(new_call_indexes, new_results):
            results_by_index[index] = result
        results = [results_by_index[index] for index in range(len(calls))]
        logger.debug("[6] ROUND %s | tool results | %s | %s", state.iteration, shape(results), mask_pii(str(results)))
        evidence.append(str(results))
        parts = [
            types.Part.from_function_response(
                name=call.name, response={"result": result}
            )
            for call, result in zip(calls, results)
        ]
        state.messages.append(types.Content(role="user", parts=parts))
        logger.debug("[7] ROUND %s | conversation now | %s", state.iteration, describe(state.messages))

    logger.error(
        "Stopped after %s rounds | stop_reason=%s | tokens_used=%s",
        state.iteration,
        state.stop_reason,
        state.tokens_used,
    )
    if state.stop_reason == "budget_exceeded":
        raise AgentStopped("budget_exceeded", "Agent token budget exceeded.")
    if state.stop_reason == "timeout":
        raise AgentStopped("timeout", "Agent took too long.")
    raise AgentStopped("max_iterations", "Too many tool rounds without a final answer.")