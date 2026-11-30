from google import genai
from google.genai import types

from app import config
from app.tools import CHECK_AVAILABILITY_DEFINITION, check_availability

client = genai.Client(api_key=config.GEMINI_API_KEY)
tool = types.Tool(function_declarations=[CHECK_AVAILABILITY_DEFINITION])
settings = types.GenerateContentConfig(tools=[tool])


def show(notepad, title):
    print(f"\n--- {title} ---")
    for number, message in enumerate(notepad, 1):
        for part in message.parts or []:
            if part.function_call:
                kind = f"function_call: {part.function_call.name} {part.function_call.args}"
            elif part.function_response:
                kind = f"function_response: {part.function_response.name} {part.function_response.response}"
            elif part.text:
                kind = f"text: {part.text}"
            else:
                kind = "other"
            print(f"{number}. {message.role:5} | {kind}")


question = "Is Saturday free for a root canal consultation?"
notepad = [types.Content(role="user", parts=[types.Part(text=question)])]
show(notepad, "Moment 1: Karthik asks")

first = client.models.generate_content(
    model=config.GEMINI_MODEL, contents=notepad, config=settings
)
notepad.append(first.candidates[0].content)
show(notepad, "Moment 2: the waiter asks the kitchen")

call = first.function_calls[0]
result = check_availability(**call.args)
notepad.append(
    types.Content(
        role="user",
        parts=[types.Part.from_function_response(name=call.name, response={"result": result})],
    )
)
show(notepad, "Moment 3: the kitchen answers")

second = client.models.generate_content(
    model=config.GEMINI_MODEL, contents=notepad, config=settings
)
notepad.append(second.candidates[0].content)
show(notepad, "Moment 4: the waiter replies to Karthik")