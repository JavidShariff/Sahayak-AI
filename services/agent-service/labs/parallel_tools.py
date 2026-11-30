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


async def main():
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    response = await client.aio.models.generate_content(
        model=config.GEMINI_MODEL,
        contents="Is Monday free, and how much is a cleaning? Check both.",
        config=types.GenerateContentConfig(
            tools=[check_availability_async, get_services_and_prices_async]
        ),
    )
    stamp("final answer")
    print(response.text)


asyncio.run(main())