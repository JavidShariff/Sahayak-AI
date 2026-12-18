from fastapi.testclient import TestClient
from app.tools import WRITE_TOOLS
from app import main
from pydantic import BaseModel, Field

client = TestClient(main.app)


def test_chat_returns_reply(monkeypatch):
    async def fake_ask(prompt, tools=None, history=None):
        return "fake reply"

    monkeypatch.setattr(main, "ask_gemini_async", fake_ask)

    response = client.post("/chat", json={"message": "hello", "phone": "9876543210"})

    assert response.status_code == 200
    assert response.json() == {"reply": "fake reply"}


def test_chat_returns_502_when_gemini_fails(monkeypatch):
    
    async def broken(prompt, tools=None):          # NEW (correct)
        raise RuntimeError("gemini is down")

    monkeypatch.setattr(main, "ask_gemini_async", broken)   # NEW (correct)

    response = client.post("/chat", json={"message": "hello", "phone": "9876543210"})

    assert response.status_code == 502            

def test_chat_gives_gemini_only_read_tools(monkeypatch):
    received = {}

    async def fake_ask(prompt, tools=None, history=None):
        received["tools"] = tools
        return "fake reply"

    monkeypatch.setattr(main, "ask_gemini_async", fake_ask)
    client.post("/chat", json={"message": "hello", "phone": "9876543210"})

    given = {tool.__name__ for tool in received["tools"]}
    write_names = {tool.__name__ for tool in WRITE_TOOLS}
    assert given.isdisjoint(write_names)