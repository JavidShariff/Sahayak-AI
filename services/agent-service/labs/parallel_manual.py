import asyncio
import time

from google import genai
from google.genai import types

from app import config

T0 = time.perf_counter()


def stamp(text: str) -> None:
    print(f"{time.perf_counter() - T0:5.1f}s  {text}")


async def check_availability_async(day: str) -> dict:
    """Check which appointment slots are free on a given day.

    Use this when the customer asks if a day or time is available.

    Args:
        day: Day of the week, like 'Monday'.
    """
    stamp("availability START")
    await asyncio.sleep(3)
    stamp("availability END")
    return {"day": day, "free_slots": ["10:00 AM", "11:30 AM"]}


async def get_services_and_prices_async() -> dict:
    """List the services the clinic offers and what each costs in rupees.

    Use this when the customer asks what services exist or how much they cost.
    """
    stamp("prices START")
    await asyncio.sleep(3)
    stamp("prices END")
    return {"cleaning": 800, "root canal consultation": 500}


TOOLS = [check_availability_async, get_services_and_prices_async]
TOOLS_BY_NAME = {tool.__name__: tool for tool in TOOLS}

SETTINGS = types.GenerateContentConfig(
    tools=TOOLS,
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
)


async def main():
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    contents = [
        types.Content(
            role="user",
            parts=[types.Part(text="Is Monday free, and how much is a cleaning? Check both.")],
        )
    ]

    first = await client.aio.models.generate_content(
        model=config.GEMINI_MODEL, contents=contents, config=SETTINGS
    )
    calls = first.function_calls or []
    stamp(f"model asked for {len(calls)} tool(s)")

    contents.append(first.candidates[0].content)

    results = await asyncio.gather(
        *[TOOLS_BY_NAME[call.name](**call.args) for call in calls]
    )

    parts = [
        types.Part.from_function_response(name=call.name, response={"result": result})
        for call, result in zip(calls, results)
    ]
    contents.append(types.Content(role="user", parts=parts))

    final = await client.aio.models.generate_content(
        model=config.GEMINI_MODEL, contents=contents, config=SETTINGS
    )
    stamp("final answer")
    print(final.text)


asyncio.run(main())