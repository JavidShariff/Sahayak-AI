import asyncio

from app import db
from app.agent_core.replies import friendly_reply
from app.agent_core.state import AgentStopped
from app.gemini import ask_gemini_async
from app.tools import READ_TOOLS
from evals.cases import CASES


async def run_case(case):
    try:
        reply = await ask_gemini_async(case.message, tools=READ_TOOLS)
    except AgentStopped as stopped:
        reply = friendly_reply(stopped.stop_reason)
    except Exception as error:
        return [f"crashed: {error!r}"], ""
    return case.failures(reply), reply


async def main():
    db.init_db()
    passed = 0
    for case in CASES:
        problems, reply = await run_case(case)
        if problems:
            print(f"FAIL {case.id}: {problems}\n     reply: {reply!r}")
        else:
            passed += 1
            print(f"PASS {case.id}")
        await asyncio.sleep(1)  # be gentle with the free-tier rate limit
    print(f"\n{passed}/{len(CASES)} passed")


if __name__ == "__main__":
    asyncio.run(main())