import pytest
# This test uses pretend Gemini so it never needs the internet or a real API key.
# It checks the same important story as our app:
# Gemini asks for a tool -> our app runs the tool -> Gemini receives the result.

# Our Gemini function is async, which means it can wait for network work.
# asyncio.run gives us a simple way to start that async function inside this test.
import asyncio

# The real Gemini SDK returns objects with named fields, such as .name and .args.
# SimpleNamespace makes small pretend objects with those same kinds of fields.
from types import SimpleNamespace

# Import the real Sahayak Gemini code. We test its tool loop, not a copy of it.
from app import gemini
from fastapi.testclient import TestClient
from app.agent_core.state import AgentStopped
from app import main
client = TestClient(main.app)

def test_loop_stops_after_max_rounds(monkeypatch):
    # Make the pretend tool keep asking to be run again.
    # The agent should run it once, refuse the duplicate, and still stop at its round limit.
    tool_runs = []

    def add_numbers(left: int, right: int) -> dict:
        tool_runs.append((left, right))
        return {"total": left + right}

    function_call = SimpleNamespace(name="add_numbers", args={"left": 2, "right": 3})
    always_asks = SimpleNamespace(
        function_calls=[function_call],
        usage_metadata=SimpleNamespace(
            total_token_count=1,
            prompt_token_count=40,
            candidates_token_count=10,
        ),
        candidates=[
            SimpleNamespace(
                content=SimpleNamespace(
                    role="model",
                    parts=[SimpleNamespace(text=None, function_call=function_call, function_response=None)],
                )
            )
        ],
    )

    requests = []

    async def fake_generate_content(**kwargs):
        requests.append(kwargs)
        return always_asks

    fake_client = SimpleNamespace(
        aio=SimpleNamespace(models=SimpleNamespace(generate_content=fake_generate_content))
    )

    monkeypatch.setattr(gemini.config, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini.genai, "Client", lambda **kwargs: fake_client)
    monkeypatch.setattr(gemini, "MAX_TOOL_ROUNDS", 3)

    with pytest.raises(RuntimeError):
        asyncio.run(gemini.ask_gemini_async("What is 2 + 3?", tools=[add_numbers]))

    assert len(requests) == 3
    assert tool_runs == [(2, 3)]

    # Gemini's second request includes the app's safe error instead of running
    # the same tool a second time.
    repeated_result = requests[1]["contents"][-1].parts[0].function_response
    assert repeated_result.response == {
        "result": {
            "ok": False,
            "error_code": "REPEATED_TOOL_CALL",
            "hint": (
                "You already made this exact tool request. Review its "
                "previous result, or ask the customer for different information."
            ),
        }
    }


def test_token_budget_stops_before_running_tool(monkeypatch):
    # Pretend Gemini used the whole token budget while asking for a tool.
    # The app must stop before running that tool or asking Gemini again.
    tool_runs = []

    def add_numbers(left: int, right: int) -> dict:
        tool_runs.append((left, right))
        return {"total": left + right}

    function_call = SimpleNamespace(name="add_numbers", args={"left": 2, "right": 3})
    response = SimpleNamespace(
        function_calls=[function_call],
        usage_metadata=SimpleNamespace(
            total_token_count=10,
            prompt_token_count=40,
            candidates_token_count=10,
        ),
        candidates=[
            SimpleNamespace(
                content=SimpleNamespace(
                    role="model",
                    parts=[
                        SimpleNamespace(
                            text=None,
                            function_call=function_call,
                            function_response=None,
                        )
                    ],
                )
            )
        ],
    )
    requests = []

    async def fake_generate_content(**kwargs):
        requests.append(kwargs)
        return response

    fake_client = SimpleNamespace(
        aio=SimpleNamespace(
            models=SimpleNamespace(generate_content=fake_generate_content)
        )
    )
    monkeypatch.setattr(gemini.config, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini.genai, "Client", lambda **kwargs: fake_client)
    monkeypatch.setattr(gemini, "MAX_TOKENS_PER_RUN", 10)

    with pytest.raises(RuntimeError, match="token budget exceeded"):
        asyncio.run(gemini.ask_gemini_async("What is 2 + 3?", tools=[add_numbers]))

    assert len(requests) == 1
    assert tool_runs == []


def test_tool_result_goes_back_to_gemini(monkeypatch):
    # pytest finds and runs functions whose names start with "test_".
    # monkeypatch is pytest's helper for temporarily swapping real things for fakes.

    # This list is a notebook for the test. The tool will write its input here.
    # Later, we check the notebook to prove our app really ran the tool.
    tool_runs = []

    def add_numbers(left: int, right: int) -> dict:
        # This is a tiny pretend project tool, like a calculator.
        # In the real project, a tool could check availability or save a booking.
        tool_runs.append((left, right))

        # Return the answer in a dictionary, the same general shape as our tools.
        # Example: add_numbers(2, 3) returns {"total": 5}.
        return {"total": left + right}

    # Pretend Gemini has chosen add_numbers and supplied these two arguments.
    # It is only a request: Gemini does not run the Python function itself.
    function_call = SimpleNamespace(
        name="add_numbers",
        args={"left": 2, "right": 3},
    )

    # Make the pretend first response look enough like a real Gemini response
    # for app/gemini.py to read it.
    #
    # function_calls is how the app sees that Gemini wants a tool.
    # candidates[0].content is the model message that the app saves in its
    # conversation before sending the tool's answer back to Gemini.
    first_response = SimpleNamespace(
        function_calls=[function_call],
        usage_metadata=SimpleNamespace(
            total_token_count=25,
            prompt_token_count=40,
            candidates_token_count=10,
        ),
        candidates=[
            SimpleNamespace(
                content=SimpleNamespace(
                    # "model" means this message came from Gemini, not the user.
                    role="model",
                    parts=[
                        SimpleNamespace(
                            # There are no normal written words in this message.
                            text=None,
                            # This part asks our app to run add_numbers.
                            function_call=function_call,
                            # There is no tool answer yet; our app has not run it.
                            function_response=None,
                        )
                    ],
                )
            )
        ],
    )

    # After our app runs add_numbers and sends back 5, Gemini answers the user.
    # An empty function_calls list tells the app that there is no more tool to run.
    final_response = SimpleNamespace(
        function_calls=[],
        usage_metadata=SimpleNamespace(
            total_token_count=10,
            prompt_token_count=40,
            candidates_token_count=10,
        ),
        text="The total is 5.",
    )

    # This second notebook stores every request our app sends to pretend Gemini.
    # We use it later to check that the tool result was sent back.
    requests = []

    async def fake_generate_content(**kwargs):
        # The real SDK receives details such as the conversation ("contents").
        # **kwargs collects those named details into one dictionary for our fake.
        requests.append(kwargs)

        # On the first conversation turn, pretend Gemini asks for the tool.
        if len(requests) == 1:
            return first_response

        # On the next turn, the app has sent the tool result, so give the final answer.
        return final_response

    # app/gemini.py normally calls:
    # client.aio.models.generate_content(...)
    # Build pretend objects with that same path, and make the last part our fake.
    fake_client = SimpleNamespace(
        aio=SimpleNamespace(
            models=SimpleNamespace(generate_content=fake_generate_content)
        )
    )

    # ask_gemini_async checks that an API key exists, so give it harmless test text.
    # This is not a real key and is never sent anywhere.
    monkeypatch.setattr(gemini.config, "GEMINI_API_KEY", "test-key")

    # Replace the real SDK client with our fake client for this test only.
    # When app/gemini.py tries to create a Gemini client, it gets this fake instead.
    monkeypatch.setattr(gemini.genai, "Client", lambda **kwargs: fake_client)

    # Start the real Sahayak tool loop with the user's pretend question.
    # tools=[add_numbers] tells our app this is the tool Gemini is allowed to request.
    # The app runs it, puts its result into the next conversation turn, then asks again.
    result = asyncio.run(
        gemini.ask_gemini_async("What is 2 + 3?", tools=[add_numbers])
    )

    # Check the first notebook: the app really ran the tool with 2 and 3.
    assert tool_runs == [(2, 3)]

    # Check the second notebook: Gemini was called twice.
    # First call: Gemini asks for the tool. Second call: it sees the tool result.
    assert len(requests) == 2

    # Find the last piece of the second request's conversation.
    # That last piece should be the tool answer our app sent back to Gemini.
    returned_part = requests[1]["contents"][-1].parts[0].function_response

    # Check the answer names the right tool and carries the result {"total": 5}.
    # "result" is the wrapper app/gemini.py adds around each tool's returned value.
    assert returned_part.name == "add_numbers"
    assert returned_part.response == {"result": {"total": 5}}

    # Finally, check that our app returned Gemini's final words to its caller.
    assert result == "The total is 5."

def test_chat_stopped_agent_gives_friendly_reply(monkeypatch):
    async def fake_ask(prompt, tools=None, history=None):
        raise AgentStopped("budget_exceeded", "Agent token budget exceeded.")

    monkeypatch.setattr("app.main.ask_gemini_async", fake_ask)

    
    response = client.post("/chat", json={"message": "hi", "phone": "9876543210"})

    assert response.status_code == 200
    assert response.json()["needs_human"] is True
    assert "clinic team" in response.json()["reply"]