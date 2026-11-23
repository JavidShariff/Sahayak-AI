from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_chat_returns_reply(monkeypatch):
    monkeypatch.setattr(main, "ask_gemini", lambda prompt: "fake reply")

    response = client.post("/chat", json={"message": "hi"})

    assert response.status_code == 200
    assert response.json() == {"reply": "fake reply"}


def test_chat_returns_502_when_gemini_fails(monkeypatch):
    def broken(prompt):
        raise RuntimeError("gemini is down")

    monkeypatch.setattr(main, "ask_gemini", broken)

    response = client.post("/chat", json={"message": "hi"})

    assert response.status_code == 502