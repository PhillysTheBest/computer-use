import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tts  # noqa: E402


@pytest.fixture
def client(monkeypatch):
    tts._cache.clear()
    app = FastAPI()
    app.include_router(tts.router)
    return TestClient(app)


def test_without_key_reports_disabled_and_503(client, monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    assert client.get("/api/tts").json() == {"enabled": False}
    assert client.post("/api/tts", json={"text": "Typing full name"}).status_code == 503


def test_synthesise_calls_elevenlabs_once_per_line(monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    monkeypatch.delenv("ELEVENLABS_VOICE_ID", raising=False)
    tts._cache.clear()
    calls = []

    class Resp:
        status_code = 200
        content = b"ID3audio"

    def post(url, **kw):
        calls.append((url, kw))
        return Resp()

    assert tts.synthesise("Typing  full name", post=post) == b"ID3audio"
    assert tts.synthesise("Typing full name", post=post) == b"ID3audio"
    assert len(calls) == 1
    url, kw = calls[0]
    assert url.endswith("/" + tts.DEFAULT_VOICE)
    assert kw["headers"]["xi-api-key"] == "test-key" and kw["json"]["text"] == "Typing full name"


def test_upstream_error_is_502(monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    tts._cache.clear()

    class Resp:
        status_code = 401
        content = b""

    with pytest.raises(tts.HTTPException) as exc:
        tts.synthesise("hello", post=lambda url, **kw: Resp())
    assert exc.value.status_code == 502


def test_upstream_timeout_is_bounded_so_narration_falls_back_fast(monkeypatch):
    import httpx
    import tts

    monkeypatch.setenv("ELEVENLABS_API_KEY", "k")
    seen = {}

    def slow(*a, **kw):
        seen["timeout"] = kw["timeout"]
        raise httpx.ReadTimeout("slow")

    tts._cache.clear()
    try:
        tts.synthesise("hello there", post=slow)
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 502
    else:
        raise AssertionError("expected 502")
    assert seen["timeout"].read <= 5 and seen["timeout"].connect <= 2
