import os

from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
INPUT_USD_PER_MILLION = 0.30   # TODO: replace with the real price
OUTPUT_USD_PER_MILLION = 2.50   # TODO: replace with the real price
USD_TO_INR = 90.0              # rough rate; update when you like