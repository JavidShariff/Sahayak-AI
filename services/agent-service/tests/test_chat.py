from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_chat_returns_reply(monkeypatch):
    async def fake_ask(prompt, tools=None):
        return "fake reply"

    monkeypatch.setattr(main, "ask_gemini_async", fake_ask)

    response = client.post("/chat", json={"message": "hi"})

    assert response.status_code == 200
    assert response.json() == {"reply": "fake reply"}


def test_chat_returns_502_when_gemini_fails(monkeypatch):
    
    async def broken(prompt, tools=None):          # NEW (correct)
        raise RuntimeError("gemini is down")

    monkeypatch.setattr(main, "ask_gemini_async", broken)   # NEW (correct)

    response = client.post("/chat", json={"message": "hi"})

    assert response.status_code == 502            

