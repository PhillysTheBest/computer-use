import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import chat
import events
import llm
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()
app.include_router(chat.router)
client = TestClient(app)


def say(text):
    return client.post("/api/chat", json={"text": text}).json()


def test_commands_map_to_actions(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    assert say("please apply for this job")["action"] == "run"
    assert say("pause for a second")["action"] == "pause"
    assert say("ok continue")["action"] == "resume"
    assert say("stop everything")["action"] == "cancel"


def test_voice_can_never_approve(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    r = say("yes approve and submit it")
    assert r["action"] is None and "Enter" in r["reply"]


def test_status_reads_state(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    monkeypatch.setitem(events.STATE, "state", "approving")
    assert "Enter" in say("what's the status")["reply"]


def test_unknown_uses_llm_when_available_and_trims(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "complete", lambda prompt, **k: "word " * 80)
    assert len(say("tell me a joke")["reply"].split()) <= 40


def test_llm_failure_falls_back(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: True)

    def boom(prompt, **k):
        raise RuntimeError("down")

    monkeypatch.setattr(llm, "complete", boom)
    assert "start, pause" in say("hello there")["reply"]


def test_empty_text_rejected():
    assert client.post("/api/chat", json={"text": ""}).status_code == 422


def test_provider_order(monkeypatch):
    monkeypatch.setattr(llm, "_load_env", lambda: None)
    for v in ("XAI_API_KEY", "GROQ_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(v, raising=False)
    assert llm.provider() is None
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    assert llm.provider() == "anthropic"
    monkeypatch.setenv("GROQ_API_KEY", "x")
    assert llm.provider() == "groq"
    monkeypatch.setenv("XAI_API_KEY", "x")
    assert llm.provider() == "xai"


def test_empty_llm_reply_falls_back_to_the_help_line(monkeypatch):
    # reasoning models can spend the whole token budget thinking and return ""
    from fastapi.testclient import TestClient
    try:
        import main
        import chat
    except ImportError:
        from server import main, chat
    monkeypatch.setattr(chat.llm, "available", lambda: True)
    monkeypatch.setattr(chat.llm, "complete", lambda *a, **k: "  ")
    r = TestClient(main.app).post("/api/chat", json={"text": "tell me about yourself"})
    assert r.json()["reply"].startswith("I can start, pause")
