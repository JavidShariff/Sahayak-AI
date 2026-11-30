import asyncio

import pytest

from app import retry


def test_retries_then_succeeds(monkeypatch):
    monkeypatch.setattr(retry.time, "sleep", lambda seconds: None)
    calls = {"count": 0}

    def flaky():
        calls["count"] += 1
        if calls["count"] < 3:
            raise RuntimeError("temporary failure")
        return "ok"

    assert retry.call_with_retries(flaky) == "ok"
    assert calls["count"] == 3


def test_gives_up_after_all_attempts(monkeypatch):
    monkeypatch.setattr(retry.time, "sleep", lambda seconds: None)

    def always_fails():
        raise RuntimeError("down")

    with pytest.raises(RuntimeError):
        retry.call_with_retries(always_fails, attempts=3)

class FakeApiError(Exception):
    def __init__(self, code):
        self.code = code


def test_temporary_error_codes():
    assert retry.is_temporary_error(FakeApiError(503)) is True
    assert retry.is_temporary_error(FakeApiError(401)) is False


def test_does_not_retry_permanent_error(monkeypatch):
    monkeypatch.setattr(retry.time, "sleep", lambda seconds: None)
    calls = {"count": 0}

    def bad_key():
        calls["count"] += 1
        raise FakeApiError(401)

    with pytest.raises(FakeApiError):
        retry.call_with_retries(bad_key, should_retry=retry.is_temporary_error)
    assert calls["count"] == 1

class ConnectTimeout(Exception):
    pass

def test_timeout_is_temporary():
    assert retry.is_temporary_error(ConnectTimeout()) is True

def test_async_retries_then_succeeds(monkeypatch):
    async def fast_sleep(seconds):
        return None

    monkeypatch.setattr(retry.asyncio, "sleep", fast_sleep)
    calls = {"count": 0}

    async def flaky():
        calls["count"] += 1
        if calls["count"] < 3:
            raise RuntimeError("temporary failure")
        return "ok"

    result = asyncio.run(retry.call_with_retries_async(flaky))
    assert result == "ok"
    assert calls["count"] == 3