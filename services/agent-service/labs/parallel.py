import asyncio
import time


async def check_availability_slow(day: str) -> str:
    await asyncio.sleep(2)
    return f"slots for {day}"


async def get_prices_slow() -> str:
    await asyncio.sleep(2)
    return "prices"


async def one_after_another():
    start = time.perf_counter()
    await check_availability_slow("Monday")
    await get_prices_slow()
    print("one after another:", round(time.perf_counter() - start, 1), "seconds")


async def at_the_same_time():
    start = time.perf_counter()
    slots, prices = await asyncio.gather(
        check_availability_slow("Monday"),
        get_prices_slow(),
    )
    print("at the same time:", round(time.perf_counter() - start, 1), "seconds")


asyncio.run(one_after_another())
asyncio.run(at_the_same_time())