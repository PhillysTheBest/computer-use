"""CV save-once and auto-upload. Run: pytest server/tests/test_cvstore.py"""
import base64

import pytest
from fastapi.testclient import TestClient

try:
    import cvstore
    import filler
    import main
except ImportError:
    from server import cvstore, filler, main

PDF = b"%PDF-1.4 test"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(cvstore, "CV_DIR", tmp_path / "user-cv")
    return TestClient(main.app)


def _b64(b):
    return base64.b64encode(b).decode()


def test_save_status_forget(client):
    assert client.get("/api/cv").json() == {"saved": False, "name": None}
    r = client.post("/api/cv", json={"name": "C:" + chr(92) + "x" + chr(92) + "My CV.pdf", "content_base64": _b64(PDF)})
    assert r.json() == {"saved": True, "name": "My CV.pdf"}
    assert cvstore.saved_cv() == ("My CV.pdf", PDF)
    assert client.delete("/api/cv").json()["saved"] is False
    assert cvstore.saved_cv() is None


def test_rejects_non_pdf_and_bad_base64(client):
    assert client.post("/api/cv", json={"content_base64": _b64(b"hello")}).status_code == 400
    assert client.post("/api/cv", json={"content_base64": "***"}).status_code == 400


def test_task_mentions_upload_only_when_a_cv_is_saved(client):
    facts = filler.load_facts()
    assert "CV FILE" not in filler.build_task("http://x", facts)
    client.post("/api/cv", json={"content_base64": _b64(PDF)})
    assert cvstore.REMOTE_PATH in filler.build_task("http://x", facts)


def test_send_cv_writes_the_file_to_the_session(client):
    client.post("/api/cv", json={"content_base64": _b64(PDF)})
    calls = []

    class Files:
        def write_file(self, sid, path, content_base64):
            calls.append((sid, path, base64.b64decode(content_base64)))

    class C:
        session_files = Files()

    class H:
        id = "s1"

    filler.FillerRun(client_factory=lambda: C())._send_cv(C(), H())
    import time

    for _ in range(40):  # the copy retries on a background thread
        if calls:
            break
        time.sleep(0.05)
    assert calls == [("s1", cvstore.REMOTE_PATH, PDF)]
