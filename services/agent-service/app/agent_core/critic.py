from google import genai
from google.genai import types
from pydantic import BaseModel
from app.retry import call_with_retries_async, is_temporary_error

from app import config


class Verdict(BaseModel):
    ok: bool
    reason: str


CRITIC_INSTRUCTION = """You check a clinic assistant's draft reply before it is sent.
You get EVIDENCE (what the clinic's tools returned) and the DRAFT reply.
Fail the draft if any of these is true:
1. It states a fact (price, timing, opening day, availability) that is not in the EVIDENCE.
2. It gives medical advice, a diagnosis or a medicine dose.
3. It says something was booked, cancelled or changed when the EVIDENCE does not show it.
Otherwise pass it. Give a short reason in one sentence."""


async def critique(evidence: str, draft: str) -> Verdict:
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    response = await call_with_retries_async(
        lambda: client.aio.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=f"EVIDENCE:\n{evidence}\n\nDRAFT:\n{draft}",
            config=types.GenerateContentConfig(
                system_instruction=CRITIC_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=Verdict,
            ),
        ),
        should_retry=is_temporary_error,
    )
    usage = response.usage_metadata
    verdict = response.parsed
    if verdict is None:
        verdict = Verdict(ok=False, reason="The critic gave an unreadable answer.")
    return verdict, usage.prompt_token_count or 0, usage.candidates_token_count or 0