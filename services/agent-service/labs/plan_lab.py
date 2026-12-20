import asyncio

from app.agent_core.planner import make_plan

REQUESTS = [
    "Hi",
    "What is the price of cleaning and whitening, and is Friday free?",
    "Reschedule my Saturday visit to Monday and also book my wife for the same day",
]


async def main():
    for text in REQUESTS:
        plan = await make_plan(text)
        print(text)
        for number, step in enumerate(plan.steps, start=1):
            print(f"  {number}. {step}")
        print()


if __name__ == "__main__":
    asyncio.run(main())