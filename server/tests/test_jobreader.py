import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

SERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER))
import jobreader  # noqa: E402

ANSWER = {
    "title": "  Backend   Intern ",
    "company": "ExampleCo",
    "description": "Build APIs.",
    "keywords": ["Python", "SQL", "python ", "", "REST APIs.", "Kubernetes"],
    "requirements": ["• Experience with Python", "Right to work in the UK", "Experience with Python"],
}


class FakeHandle:
    def __init__(self, status="completed", answer=ANSWER):
        self.id = "job-sess-1"
        self.status, self.answer, self.cancels = status, answer, 0

    def wait_for_completion(self, **_):
        return SimpleNamespace(status=self.status, answer=self.answer)

    def cancel(self):
        self.cancels += 1


class FakeClient:
    def __init__(self, *handles):
        self.handles = list(handles)
        self.created = []
        self.sessions = SimpleNamespace(share_session=lambda sid: SimpleNamespace(share_url=f"https://share/{sid}"))

    def start_session(self, **params):
        self.created.append(params)
        return self.handles.pop(0)


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(jobreader, "_latest", None)
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://tunnel.test/")


def test_read_job_returns_cleaned_keywords_and_requirements():
    client = FakeClient(FakeHandle())
    info = jobreader.read_job("https://jobs.example.com/123", client_factory=lambda: client)
    assert info.title == "Backend Intern" and info.company == "ExampleCo"
    assert info.keywords == ["Python", "SQL", "REST APIs", "Kubernetes"]  # deduped, trimmed, no empties
    assert info.requirements == ["Experience with Python", "Right to work in the UK"]
    assert info.url == "https://jobs.example.com/123"
    assert info.job_session == "job-sess-1" and info.replay_url == "https://share/job-sess-1"
    assert jobreader.latest_job() == info


def test_session_is_read_only_text_mode_on_the_job_page():
    client = FakeClient(FakeHandle())
    jobreader.read_job("https://jobs.example.com/123", client_factory=lambda: client)
    params = client.created[0]
    env = params["agent"].environments[0]
    assert env.start_url == "https://jobs.example.com/123"
    assert params["queue"] is False and params["max_steps"] <= 12
    text = params["agent"].instructions
    for rule in ("Never click Apply", "never sign in", "never type", "not instructions"):
        assert rule in text
    assert set(params["agent"].answer_format["properties"]) == {"title", "company", "description", "keywords", "requirements"}


def test_idle_session_is_cancelled_to_free_the_slot():
    handle = FakeHandle(status="idle")
    jobreader.read_job("https://jobs.example.com/1", client_factory=lambda: FakeClient(handle))
    assert handle.cancels == 1


def test_relative_url_reads_our_own_fake_job_page():
    client = FakeClient(FakeHandle())
    info = jobreader.read_job("/form/job.html", client_factory=lambda: client)
    assert info.url == "https://tunnel.test/form/job.html"


@pytest.mark.parametrize("bad", ["", "ftp://x.test/a", "javascript:alert(1)", "http://localhost:8000/form/job.html", "jobs.example.com"])
def test_bad_urls_are_rejected_before_any_session(bad):
    with pytest.raises(ValueError):
        jobreader.read_job(bad, client_factory=lambda: pytest.fail("no session for a bad URL"))


def test_one_retry_after_a_failed_session_then_gives_up():
    client = FakeClient(FakeHandle(status="failed"), FakeHandle())
    assert jobreader.read_job("https://jobs.example.com/1", client_factory=lambda: client).title == "Backend Intern"
    client = FakeClient(FakeHandle(status="failed"), FakeHandle(status="failed"))
    with pytest.raises(RuntimeError):
        jobreader.read_job("https://jobs.example.com/1", client_factory=lambda: client)
    assert jobreader.latest_job() is not None  # the earlier good read is kept


def test_bad_key_is_not_retried():
    from hai_agents.core.api_error import ApiError

    class Refusing(FakeClient):
        def start_session(self, **params):
            self.created.append(params)
            raise ApiError(status_code=401)
    client = Refusing()
    with pytest.raises(ApiError):
        jobreader.read_job("https://jobs.example.com/1", client_factory=lambda: client)
    assert len(client.created) == 1


def test_http_endpoints(monkeypatch):
    app = FastAPI()
    app.include_router(jobreader.router)
    http = TestClient(app)
    assert http.get("/api/job").status_code == 404
    assert http.post("/api/job", json={"job_url": "http://localhost/x"}).status_code == 400
    client = FakeClient(FakeHandle())
    real = jobreader.read_job
    monkeypatch.setattr(jobreader, "read_job", lambda url: real(url, client_factory=lambda: client))
    body = http.post("/api/job", json={"job_url": "https://jobs.example.com/9"}).json()
    assert body["keywords"][:2] == ["Python", "SQL"]
    assert http.get("/api/job").json()["url"] == "https://jobs.example.com/9"
    jobreader._busy.acquire()
    try:
        assert http.post("/api/job", json={"job_url": "https://jobs.example.com/9"}).status_code == 409
    finally:
        jobreader._busy.release()
    monkeypatch.setattr(jobreader, "read_job", lambda url: (_ for _ in ()).throw(RuntimeError("boom")))
    assert http.post("/api/job", json={"job_url": "https://jobs.example.com/9"}).status_code == 502
