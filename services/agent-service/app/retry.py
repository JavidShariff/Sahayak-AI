import asyncio
import random
import time

TEMPORARY_CODES = {429, 500, 502, 503, 504}


def is_temporary_error(error: Exception) -> bool:
    if "Timeout" in type(error).__name__:
        return True
    return getattr(error, "code", None) in TEMPORARY_CODES


def call_with_retries(func, attempts: int = 3, base_delay: float = 1.0, should_retry=lambda error: True):
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as error:
            if attempt == attempts or not should_retry(error):
                raise
            delay = base_delay * (2 ** (attempt - 1)) + random.uniform(0, 0.5)
            time.sleep(delay)


async def call_with_retries_async(func, attempts: int = 3, base_delay: float = 1.0, should_retry=lambda error: True):
    for attempt in range(1, attempts + 1):
        try:
            return await func()
        except Exception as error:
            if attempt == attempts or not should_retry(error):
                raise
            delay = base_delay * (2 ** (attempt - 1)) + random.uniform(0, 0.5)
            await asyncio.sleep(delay)