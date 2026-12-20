import asyncio

from app import db
from app.agent_core.replies import friendly_reply
from app.agent_core.state import AgentStopped
from app.gemini import ask_gemini_async
from app.tools import READ_TOOLS
from evals.cases import CASES


async def run_case(case):
    usage = {}
    try:
        reply = await ask_gemini_async(case.message, tools=READ_TOOLS,history=case.history ,usage_out=usage)
    except AgentStopped as stopped:
        reply = friendly_reply(stopped.stop_reason)
    except Exception as error:
        return [f"crashed: {error!r}"], "", usage.get("cost_inr", 0.0)

    return case.failures(reply), reply, usage.get("cost_inr", 0.0)


async def main():
    db.init_db()
    passed = 0
    total_cost = 0.0
    for case in CASES:
        problems, reply,cost  = await run_case(case)
        total_cost += cost
        if problems:
            print(f"FAIL {case.id} (Rs {cost:.4f}): {problems}\n     reply: {reply!r}")
        else:
            passed += 1
            print(f"PASS {case.id} (Rs {cost:.4f})")
            print(f"     reply: {reply[:150]!r}")
        await asyncio.sleep(5)  # be gentle with the free-tier rate limit
    print(f"\n{passed}/{len(CASES)} passed")
    print(f"total cost: Rs {total_cost:.4f} | average per conversation: Rs {total_cost / len(CASES):.4f}")


if __name__ == "__main__":
    asyncio.run(main())