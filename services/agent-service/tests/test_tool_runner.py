import asyncio
import time
import asyncio
from types import SimpleNamespace

from app import tool_runner
from app.tool_runner import run_tool_calls


class FakeCall:
    def __init__(self, name, args):
        self.name = name
        self.args = args


async def slow_tool(x: str) -> dict:
    await asyncio.sleep(0.5)
    return {"ok": True, "x": x}


def quick_tool(x: str) -> dict:
    return {"ok": True, "x": x}


def broken_tool(x: str) -> dict:
    raise RuntimeError("boom")


TOOLS = {"slow_tool": slow_tool, "quick_tool": quick_tool, "broken_tool": broken_tool}


def test_runs_tools_in_parallel():
    calls = [FakeCall("slow_tool", {"x": "a"}), FakeCall("slow_tool", {"x": "b"})]
    start = time.perf_counter()
    results = asyncio.run(run_tool_calls(calls, TOOLS))
    elapsed = time.perf_counter() - start
    assert [r["x"] for r in results] == ["a", "b"]
    assert elapsed < 0.9

def test_unknown_and_broken_tools_return_errors():
    calls = [
        FakeCall("quick_tool", {"x": "a"}),
        FakeCall("nope", {}),
        FakeCall("broken_tool", {"x": "b"}),
    ]
    results = asyncio.run(run_tool_calls(calls, TOOLS))
    assert results[0]["ok"] is True
    assert results[1]["error_code"] == "UNKNOWN_TOOL"
    assert results[2]["error_code"] == "TOOL_FAILED"

def test_slow_tool_times_out(monkeypatch):
    async def slow_tool():
        await asyncio.sleep(5)
        return {"ok": True}

    monkeypatch.setattr(tool_runner, "TOOL_TIMEOUT_SECONDS", 0.1)
    call = SimpleNamespace(name="slow_tool", args=None)

    result = asyncio.run(tool_runner.run_one_tool(call, {"slow_tool": slow_tool}))

    assert result["error_code"] == "TOOL_TIMEOUT"