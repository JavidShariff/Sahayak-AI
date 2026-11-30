from google import genai
from google.genai import types

from app import config

client = genai.Client(
    api_key=config.GEMINI_API_KEY,
    http_options=types.HttpOptions(timeout=1),
)

try:
    client.models.generate_content(model=config.GEMINI_MODEL, contents="hi")
except Exception as error:
    print(type(error).__name__, getattr(error, "code", None))