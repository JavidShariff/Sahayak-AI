from app import config


def estimate_cost_inr(input_tokens: int, output_tokens: int) -> float:
    usd = (
        input_tokens / 1_000_000 * config.INPUT_USD_PER_MILLION
        + output_tokens / 1_000_000 * config.OUTPUT_USD_PER_MILLION
    )
    return usd * config.USD_TO_INR