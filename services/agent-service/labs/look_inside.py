from google import genai
from google.genai import types

from app import config
from app.tools import CHECK_AVAILABILITY_DEFINITION

client = genai.Client(api_key=config.GEMINI_API_KEY)
settings = types.GenerateContentConfig(
    tools=[types.Tool(function_declarations=[CHECK_AVAILABILITY_DEFINITION])]
)

response = client.models.generate_content(
    model=config.GEMINI_MODEL,
    contents="Is Saturday free for a root canal consultation?",
    config=settings,
)

print("1. candidates is a list of length:", len(response.candidates))
message = response.candidates[0].content
print("2. who wrote it (role):", message.role)
print("3. how many pieces (parts):", len(message.parts))
print("4. first piece has function_call:", message.parts[0].function_call is not None)
print("5. shortcut gives the same thing:", response.function_calls[0].name)
