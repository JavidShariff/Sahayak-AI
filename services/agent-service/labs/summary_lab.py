import asyncio

from google import genai
from google.genai import types

from app import config
from app.agent_core.cost import estimate_cost_inr

SUMMARY_INSTRUCTION = """You shorten the start of a clinic chat.
Write at most 3 short sentences.
Keep only facts the customer gave: name, service, preferred days or times, other people they mention, and anything still unanswered.
Do not add anything new. Do not give advice."""

CHAT = [
    ("user", "Hi, I am Karthik. I want a root canal consultation, I prefer Saturday evenings."),
    ("model", "Hello Karthik! Saturday 5:30 PM is free. Shall I save that?"),
    ("user", "Let me think. What does cleaning cost?"),
    ("model", "Dental cleaning costs Rs 800."),
    ("user", "ok. Is parking available?"),
    ("model", "Please ask our clinic team about parking."),
    ("user", "What are your timings?"),
    ("model", "We are open Monday to Friday, 9 AM to 6 PM."),
    ("user", "Is there a doctor for skin problems too?"),
    ("model", "Yes, we have a skin clinic. Would you like an appointment?"),
]
WINDOW = 6


async def summarize(turns):
    text = "\n".join(f"{role}: {message}" for role, message in turns)
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    response = await client.aio.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=text,
        config=types.GenerateContentConfig(system_instruction=SUMMARY_INSTRUCTION),
    )
    usage = response.usage_metadata
    return response.text, usage.prompt_token_count or 0, usage.candidates_token_count or 0


async def main():
    kept = CHAT[-WINDOW:]
    dropped = CHAT[:-WINDOW]
    kept_text = " ".join(message for _, message in kept)
    print(f"Window keeps the last {WINDOW} turns. Still knows the name? {'Karthik' in kept_text}")

    summary, tokens_in, tokens_out = await summarize(dropped)
    print("Summary of the dropped turns:", summary)
    print("Summary knows the name?", "Karthik" in summary)
    print(f"Summary cost: Rs {estimate_cost_inr(tokens_in, tokens_out):.4f}")


if __name__ == "__main__":
    asyncio.run(main())