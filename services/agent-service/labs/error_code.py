from google import genai

from app import config

client = genai.Client(api_key=config.GEMINI_API_KEY)

try:
    client.models.generate_content(model="not-a-real-model", contents="hi")
except Exception as error:
    print(type(error).__name__, getattr(error, "code", None))