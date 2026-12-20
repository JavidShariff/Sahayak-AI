import asyncio
from types import SimpleNamespace

import pytest
from google.genai import types

from app import gemini
from app.agent_core.critic import Verdict
from app.agent_core.state import AgentStopped


def get_business_info() -> dict:
    """Clinic info."""
    return {"ok": True, "hours": "Mon-Fri 9 to 6"}


TOOL_CALL = SimpleNamespace(name="get_business_info", args={})


def fake_response(text=None, calls=None):
    return SimpleNamespace(
        usage_metadata=SimpleNamespace(
            total_token_count=10, prompt_token_count=7, candidates_token_count=3
        ),
        function_calls=calls or [],
        text=text,
        candidates=[
            SimpleNamespace(
                content=types.Content(role="model", parts=[types.Part(text=text or "calling a tool")])
            )
        ],
    )


class FakeClient:
    def __init__(self, responses):
        self._responses = list(responses)
        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=self._next))

    async def _next(self, **kwargs):
        return self._responses.pop(0)


def run_agent(monkeypatch, responses, verdicts):
    critic_calls = []

    async def fake_critic(evidence, draft):
        critic_calls.append((evidence, draft))
        return verdicts.pop(0), 0, 0

    monkeypatch.setattr(gemini.config, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini.genai, "Client", lambda **kw: FakeClient(responses))
    monkeypatch.setattr("app.gemini.critique", fake_critic)
    reply = asyncio.run(gemini.ask_gemini_async("are you open?", tools=[get_business_info]))
    return reply, critic_calls


def ok():
    return Verdict(ok=True, reason="fine")


def bad():
    return Verdict(ok=False, reason="not in the evidence")


def test_critic_runs_after_a_tool_call(monkeypatch):
    reply, critic_calls = run_agent(
        monkeypatch,
        [fake_response(calls=[TOOL_CALL]), fake_response(text="We open Mon-Fri.")],
        [ok()],
    )
    assert reply == "We open Mon-Fri."
    assert len(critic_calls) == 1
    assert "Mon-Fri" in critic_calls[0][0]


def test_critic_is_skipped_when_no_tool_was_used(monkeypatch):
    reply, critic_calls = run_agent(monkeypatch, [fake_response(text="Hello!")], [])
    assert reply == "Hello!"
    assert critic_calls == []


def test_a_rejected_draft_gets_one_rewrite(monkeypatch):
    reply, critic_calls = run_agent(
        monkeypatch,
        [
            fake_response(calls=[TOOL_CALL]),
            fake_response(text="We are closed on Fridays!"),
            fake_response(text="We open Mon-Fri."),
        ],
        [bad(), ok()],
    )
    assert reply == "We open Mon-Fri."
    assert len(critic_calls) == 2


def test_two_rejections_stop_the_agent(monkeypatch):
    with pytest.raises(AgentStopped):
        run_agent(
            monkeypatch,
            [
                fake_response(calls=[TOOL_CALL]),
                fake_response(text="Closed on Fridays!"),
                fake_response(text="Still closed on Fridays!"),
            ],
            [bad(), bad()],
        )

def test_unreadable_critic_answer_counts_as_not_ok(monkeypatch):
    from app.agent_core import critic

    class Client:
        def __init__(self, **kwargs):
            self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=self.generate))

        async def generate(self, **kwargs):
            return SimpleNamespace(
                parsed=None,
                usage_metadata=SimpleNamespace(prompt_token_count=5, candidates_token_count=2),
            )

    monkeypatch.setattr(critic.config, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(critic.genai, "Client", Client)
    verdict, tokens_in, tokens_out = asyncio.run(critic.critique("evidence", "draft"))
    assert verdict.ok is False
    assert (tokens_in, tokens_out) == (5, 2)


def test_critic_crash_hands_over_to_a_human(monkeypatch):
    async def broken_critic(evidence, draft):
        raise RuntimeError("critic is down")

    responses = [fake_response(calls=[TOOL_CALL]), fake_response(text="We open Mon-Fri.")]
    monkeypatch.setattr(gemini.config, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini.genai, "Client", lambda **kw: FakeClient(responses))
    monkeypatch.setattr("app.gemini.critique", broken_critic)
    with pytest.raises(AgentStopped):
        asyncio.run(gemini.ask_gemini_async("are you open?", tools=[get_business_info]))