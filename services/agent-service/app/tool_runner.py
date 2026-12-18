import asyncio
import inspect
import logging

TOOL_TIMEOUT_SECONDS = 8
logger = logging.getLogger(__name__)


async def run_one_tool(call, tool_by_name: dict) -> dict:
    tool = tool_by_name.get(call.name)
    if tool is None:
        logger.warning("[tool] UNKNOWN | name=%s", call.name)
        return {
            "ok": False,
            "error_code": "UNKNOWN_TOOL",
            "hint": f"There is no tool named {call.name}.",
        }

    logger.debug("[tool] START | name=%s | args=%s", call.name, call.args)
    
    try:
        if inspect.iscoroutinefunction(tool):
            work = tool(**(call.args or {}))
        else:
            work = asyncio.to_thread(tool, **(call.args or {}))
        result = await asyncio.wait_for(work, timeout=TOOL_TIMEOUT_SECONDS)
    except asyncio.TimeoutError:
        logger.error("[tool] TIMEOUT | name=%s | after=%ss", call.name, TOOL_TIMEOUT_SECONDS)
        return {
            "ok": False,
            "error_code": "TOOL_TIMEOUT",
            "hint": "The tool took too long. Tell the customer you are checking, or hand over to a human.",
        }
    except Exception:
        logger.exception("[tool] FAILED | name=%s", call.name)
        return {
            "ok": False,
            "error_code": "TOOL_FAILED",
            "hint": "The tool failed. Try once more, or hand over to a human.",
        }
    logger.debug("[tool] DONE | name=%s | result=%s", call.name, result)
    return result


async def run_tool_calls(calls, tool_by_name: dict) -> list:
    return await asyncio.gather(
        *[run_one_tool(call, tool_by_name) for call in calls]
    )