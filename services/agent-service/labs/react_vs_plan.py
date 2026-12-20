import asyncio

from app import db
from app.agent_core.slots import clear_slots
from app.gemini import ask_gemini_async
from app.tools import READ_TOOLS, make_customer_tools
from labs.plan_lab import REQUESTS
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
PHONE = "9990002222"  # a fake phone, different from the one we used in the live chat


async def main():
    db.init_db()
    for text in REQUESTS:
        clear_slots(PHONE)
        tools = READ_TOOLS + make_customer_tools(PHONE)
        usage = {}
        try:
            reply = await ask_gemini_async(text, tools=tools, usage_out=usage)
        except Exception as error:
            reply = f"crashed: {error!r}"
        print(text)
        print(f"  reply: {reply[:300]!r}")
        print(f"  cost: Rs {usage.get('cost_inr', 0.0):.4f}\n")
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())