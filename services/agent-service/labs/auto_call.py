from google import genai
from google.genai import types

from app import config
from app.tools import check_availability

client = genai.Client(api_key=config.GEMINI_API_KEY)

response = client.models.generate_content(
    model=config.GEMINI_MODEL,
    contents="Is a root canal consultation slot free on Saturday?",
    config=types.GenerateContentConfig(tools=[check_availability]),
)
print(response.text)

print(response.automatic_function_calling_history)