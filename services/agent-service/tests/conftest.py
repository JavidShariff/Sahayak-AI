import pytest

from app import db

from app.agent_core.critic import Verdict


@pytest.fixture(autouse=True)
def fake_critic(monkeypatch):
    async def always_ok(evidence, draft):
        return Verdict(ok=True, reason="test"), 0, 0

    monkeypatch.setattr("app.gemini.critique", always_ok)
    
@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()