import asyncio
import time


async def slow_lookup(name: str) -> str:
    await asyncio.sleep(2)
    return f"{name} done"


async def main():
    start = time.perf_counter()
    result = await slow_lookup("availability")
    print(result, round(time.perf_counter() - start, 1), "seconds")


asyncio.run(main())