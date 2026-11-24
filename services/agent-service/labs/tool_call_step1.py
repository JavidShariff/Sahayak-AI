from google import genai
from google.genai import types

from app import config
from app.tools import CHECK_AVAILABILITY_DEFINITION

client = genai.Client(api_key=config.GEMINI_API_KEY)

tool = types.Tool(function_declarations=[CHECK_AVAILABILITY_DEFINITION])

response = client.models.generate_content(
    model=config.GEMINI_MODEL,
    contents="Is Saturday free for a root canal consultation?",
    config=types.GenerateContentConfig(tools=[tool]),
)

print("Tool calls:", response.function_calls)
print("Text:", response.text)