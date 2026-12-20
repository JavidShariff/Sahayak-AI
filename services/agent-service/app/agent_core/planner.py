from google import genai
from google.genai import types
from pydantic import BaseModel

from app import config

# NOT USED YET: kept for the M12 supervisor (decides "simple message or big task"). Nothing imports this in the app.

class Plan(BaseModel):
    steps: list[str]


PLANNER_INSTRUCTION = """You plan the work of a clinic front-desk assistant.
The assistant can: get clinic info, list services and prices, check free slots,
save booking details, request an appointment (the customer must confirm with yes),
and save a lead.
Break the customer's message into the smallest ordered list of steps.
Write each step as one short sentence. Use exactly one step for a simple message.
Do not answer the customer. Only write the plan."""


async def make_plan(message: str) -> Plan:
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    response = await client.aio.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=message,
        config=types.GenerateContentConfig(
            system_instruction=PLANNER_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=Plan,
        ),
    )
    return response.parsed