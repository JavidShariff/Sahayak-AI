import logging

from google import genai
from google.genai import types

from app import config
from app.retry import call_with_retries, call_with_retries_async, is_temporary_error
from app.tool_runner import run_tool_calls

logger = logging.getLogger(__name__)

MAX_TOOL_ROUNDS = 5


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


async def ask_gemini_async(prompt: str, tools: list | None = None) -> str:
    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to your .env file.")

    logger.debug("[1] START | prompt=%r | tools=%s", prompt, [t.__name__ for t in (tools or [])])

    client = genai.Client(
        api_key=config.GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=10000),
    )
    tool_by_name = {tool.__name__: tool for tool in (tools or [])}
    logger.debug("[2] tool_by_name | %s | keys=%s", shape(tool_by_name), list(tool_by_name))

    settings = None
    if tools:
        settings = types.GenerateContentConfig(
            tools=tools,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

    contents = [types.Content(role="user", parts=[types.Part(text=prompt)])]

    for round_number in range(1, MAX_TOOL_ROUNDS + 1):
        logger.debug("[3] ROUND %s | sending to Gemini | %s", round_number, describe(contents))

        response = await call_with_retries_async(
            lambda: client.aio.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=contents,
                config=settings,
            ),
            should_retry=is_temporary_error,
        )

        calls = response.function_calls or []
        logger.debug(
            "[4] ROUND %s | Gemini asked for %s tool(s) | %s",
            round_number,
            len(calls),
            [(c.name, c.args, shape(c.args)) for c in calls],
        )
        if not calls:
            logger.debug("[5] ROUND %s | FINAL ANSWER | %r", round_number, response.text)
            return response.text

        contents.append(response.candidates[0].content)
        results = await run_tool_calls(calls, tool_by_name)
        logger.debug("[6] ROUND %s | tool results | %s | %s", round_number, shape(results), results)

        parts = [
            types.Part.from_function_response(
                name=call.name, response={"result": result}
            )
            for call, result in zip(calls, results)
        ]
        contents.append(types.Content(role="user", parts=parts))
        logger.debug("[7] ROUND %s | conversation now | %s", round_number, describe(contents))

    logger.error("Gave up after %s rounds without a final answer", MAX_TOOL_ROUNDS)
    raise RuntimeError("Too many tool rounds without a final answer.")