import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import jobreader
from fastapi import FastAPI
from fastapi.testclient import TestClient

ANSWER = {"title": "Backend Engineer", "company": "Acme", "description": "Build APIs.",
          "keywords": ["Python", " Python ", "SQL", ""], "requirements": ["2 years Python"]}


class FakeHandle:
    id = "sess-1"
    cancelled = False

    def __init__(self, status="completed", answer=ANSWER):
        self._r = SimpleNamespace(status=status, answer=answer)

    def wait_for_completion(self, timeout_seconds):
        return self._r

    def cancel(self):
        self.cancelled = True


class FakeClient:
    def __init__(self, handle):
        self.handle, self.kwargs = handle, None

    def start_session(self, **kw):
        self.kwargs = kw
        return self.handle


def test_read_job_parses_and_dedupes_keywords():
    info, sid = jobreader.read_job("https://example.test/job", client=FakeClient(FakeHandle()))
    assert sid == "sess-1" and info.keywords == ["Python", "SQL"] and info.title == "Backend Engineer"


def test_session_is_read_only_text_mode_and_bounded():
    c = FakeClient(FakeHandle())
    jobreader.read_job("https://example.test/job", client=c)
    assert c.kwargs["max_steps"] == 10 and c.kwargs["queue"] is False
    assert "Never click Apply" in c.kwargs["agent"].instructions


def test_failed_session_raises():
    try:
        jobreader.read_job("https://example.test/job", client=FakeClient(FakeHandle(status="failed")))
        assert False
    except RuntimeError:
        pass


def test_idle_session_is_cancelled():
    h = FakeHandle(status="idle")
    jobreader.read_job("https://example.test/job", client=FakeClient(h))
    assert h.cancelled


def test_endpoint_roundtrip_and_404(monkeypatch):
    app = FastAPI()
    app.include_router(jobreader.router)
    jobreader._latest = None
    c = TestClient(app)
    assert c.get("/api/job").status_code == 404
    monkeypatch.setattr(jobreader, "read_job", lambda url: (jobreader.JobInfo(**{**ANSWER, "keywords": ["Python"]}), "s9"))
    r = c.post("/api/job", json={"job_url": "https://example.test/job"})
    assert r.status_code == 200 and r.json()["session_id"] == "s9"
    assert c.get("/api/job").json()["keywords"] == ["Python"]
    assert c.post("/api/job", json={"job_url": "not a url"}).status_code == 422
