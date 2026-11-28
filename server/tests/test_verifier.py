import json
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from jsonschema import validate

SERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER))
import verifier


def test_receipt_endpoint(monkeypatch):
    app = FastAPI()
    app.include_router(verifier.router)
    client = TestClient(app)
    monkeypatch.setattr(verifier, "_latest", None)
    assert client.get("/api/receipt").status_code == 404
    result = verifier.VerifierResult(reference="VA-DEMO01", fields=[
        {"field": "Full name", "value": "Demo"},
        {"field": "Email", "value": "changed"},
        {"field": "Cover note (optional)", "value": "Left blank"},
    ])
    records = [dict(field=f, value=v, source=s) for f, v, s in [
        ("full_name", "Demo", "f1"), ("email", "original", "user"),
        ("cover_note", "", "blank"), ("phone", "", "blank")]]
    receipt = verifier.build_receipt("demo", records, result, "verifier", "replay", "filler", "fill-url")
    monkeypatch.setattr(verifier, "_latest", receipt)
    body = client.get("/api/receipt").json()
    validate(body, json.loads((SERVER.parent / "contracts/schemas/receipt.schema.json").read_text()))
    assert [row["checked"] for row in body["fields"]] == [True, False, True, False]
    assert body["fields"][1]["seen_value"] == "changed"
    assert body["counts"] == {"from_cv": 1, "from_user": 1, "blank": 2}


SCHEMA = json.loads((SERVER.parent / "contracts/schemas/receipt.schema.json").read_text())


def test_values_compare_like_a_reader():
    result = verifier.VerifierResult(reference="VA-DEMO02", fields=[
        {"field": "Skills", "value": "SQL, Python"},
        {"field": "Full name", "value": "  ada   LOVELACE "},
        {"field": "Phone", "value": "07700 900123"},
    ])
    records = [dict(field="skills", value="Python, SQL", source="f4"),
               dict(field="full_name", value="Ada Lovelace", source="f1"),
               dict(field="phone", value="07700 900999", source="f2")]
    rows = verifier.build_receipt("demo", records, result, "v", "r", "f", "fr")["fields"]
    assert [row["checked"] for row in rows] == [True, True, False]
    assert rows[2]["seen_value"] == "07700 900123"


def test_field_read_twice_is_not_checked():
    result = verifier.VerifierResult(reference="VA-DEMO03", fields=[
        {"field": "Email", "value": "a@b.c"}, {"field": "Email", "value": "a@b.c"}])
    rows = verifier.build_receipt("demo", [dict(field="email", value="a@b.c", source="f3")],
                                  result, "v", "r", "f", "fr")["fields"]
    assert rows[0]["checked"] is False and rows[0]["seen_value"] is None


class FakeEvents:
    def __init__(self):
        self.STATE = {"state": "running", "session_id": "filler-1", "live_view": "https://share/filler-1",
                      "fields": {"full_name": dict(field="full_name", value="Demo", source="f1", status="filled"),
                                 "cover_note": dict(field="cover_note", value="", source="blank", status="blank")}}
        self.events = []

    def emit(self, type, **fields):
        self.events.append((type, fields))
        if type == "status":
            self.STATE["state"] = fields["state"]


def _run_verifier(monkeypatch, observe, before_thread=None, submission_ref=None):
    fake = FakeEvents()
    monkeypatch.setattr(verifier, "_submission_reference", lambda: submission_ref)
    monkeypatch.setitem(sys.modules, "events", fake)
    monkeypatch.setattr(verifier, "_latest", None)
    monkeypatch.setattr(verifier, "observe", observe)
    threads = []

    class Inline:
        def __init__(self, target, **_):
            threads.append(target)

        def start(self):
            if before_thread:
                before_thread(fake)
            threads[-1]()

    monkeypatch.setattr(verifier.threading, "Thread", Inline)
    verifier.start_verifier("https://tunnel/form/index.html")
    return fake


def test_start_verifier_emits_receipt_then_done(monkeypatch):
    observed = verifier.VerifierResult(reference="VA-DEMO04", fields=[
        {"field": "Full name", "value": "Demo"}, {"field": "Cover note (optional)", "value": "Left blank"}])
    fake = _run_verifier(monkeypatch, lambda **_: (observed, "verifier-1", "https://share/verifier-1"),
                         submission_ref="VA-DEMO04")
    types = [t for t, _ in fake.events]
    assert types == ["status", "receipt", "status"]
    assert fake.events[0][1]["state"] == "verifying" and fake.events[2][1]["state"] == "done"
    receipt = fake.events[1][1]["receipt"]
    validate(receipt, SCHEMA)
    assert receipt["replay_url"] == "https://share/filler-1"
    assert receipt["verifier_replay_url"] == "https://share/verifier-1"
    assert receipt["confirmation_id"] == "VA-DEMO04"
    assert receipt["submitted"] is True
    assert [r["checked"] for r in receipt["fields"]] == [True, True]
    assert verifier._latest == receipt


def test_start_verifier_failure_reports_error(monkeypatch):
    def boom(**_):
        raise RuntimeError("session failed")
    fake = _run_verifier(monkeypatch, boom)
    assert [t for t, _ in fake.events] == ["status", "error", "status"]
    assert fake.events[2][1]["state"] == "failed"
    assert verifier._latest is None


def test_cancelled_run_drops_late_receipt(monkeypatch):
    observed = verifier.VerifierResult(reference="VA-DEMO05", fields=[{"field": "Full name", "value": "Demo"}])

    def cancel(fake):
        fake.STATE["state"] = "cancelled"
    fake = _run_verifier(monkeypatch, lambda **_: (observed, "v", "r"), before_thread=cancel)
    assert [t for t, _ in fake.events] == ["status"]
    assert verifier._latest is None


def test_replay_link_falls_back_to_agent_view(monkeypatch):
    class Sessions:
        def share_session(self, _):
            raise RuntimeError("no share")

    class Client:
        sessions = Sessions()
    monkeypatch.delenv("HAI_REGION", raising=False)
    assert verifier._replay_link(Client(), "abc") == "https://platform.eu.hcompany.ai/agent-view/abc"


def test_submitted_only_when_page_shows_stored_reference():
    observed = verifier.VerifierResult(reference="VA-AAAAAA", fields=[{"field": "Full name", "value": "Demo"}])
    records = [dict(field="full_name", value="Demo", source="f1")]
    build = lambda ref: verifier.build_receipt("demo", records, observed, "v", "r", "f", "fr", ref)["submitted"]
    assert build("VA-AAAAAA") is True
    assert build("VA-BBBBBB") is False  # stale or different submission
    assert build(None) is False  # nothing was submitted


def test_submission_reference_reads_gate(monkeypatch):
    import gate
    monkeypatch.setattr(gate.GATE, "submission", None)
    assert verifier._submission_reference() is None
    monkeypatch.setattr(gate.GATE, "submission", {"reference": "VA-XYZ123"})
    assert verifier._submission_reference() == "VA-XYZ123"


class FakeHandle:
    def __init__(self):
        self.cancels = 0

    def cancel(self):
        self.cancels += 1


def test_cancel_interrupts_verifier_session():
    import threading
    handle, done, stop = FakeHandle(), threading.Event(), {"now": False}
    watcher = threading.Thread(target=verifier._stop_when, args=(handle, lambda: stop["now"], done, 0.01))
    watcher.start()
    stop["now"] = True
    watcher.join(2)
    assert not watcher.is_alive() and handle.cancels == 1


def test_finished_verifier_is_not_interrupted():
    import threading
    handle, done = FakeHandle(), threading.Event()
    done.set()
    verifier._stop_when(handle, lambda: True, done, 0.01)
    assert handle.cancels == 0


def test_start_verifier_stops_when_run_leaves_verifying(monkeypatch):
    observed = verifier.VerifierResult(reference="VA-DEMO06", fields=[{"field": "Full name", "value": "Demo"}])
    seen, box = {}, {}

    def observe(should_stop=None):
        seen["before"] = should_stop()
        box["fake"].STATE["state"] = "cancelled"
        seen["after"] = should_stop()
        return observed, "v", "r"
    _run_verifier(monkeypatch, observe, before_thread=lambda fake: box.update(fake=fake))
    assert seen == {"before": False, "after": True}
    assert verifier._latest is None


def test_rows_say_where_each_value_came_from():
    observed = verifier.VerifierResult(reference="VA-DEMO07", fields=[{"field": "Full name", "value": "Alex Rivera"}])
    records = [dict(field="full_name", value="Alex Rivera", source="f1"),
               dict(field="right_to_work", value="Yes", source="user"),
               dict(field="cover_note", value="", source="blank")]
    rows = verifier.build_receipt("demo", records, observed, "v", "r", "f", "fr")["fields"]
    validate(dict(job_url="d", submitted=False, counts={"from_cv": 1, "from_user": 1, "blank": 1}, fields=rows,
                  verifier_session="v", replay_url="r", checked_at="2026-11-28T14:00:00+00:00"), SCHEMA)
    assert rows[0]["source_text"] == "cv:line 1"  # from contracts/facts.json
    assert rows[1]["source_text"] == "told by you"
    assert "source_text" not in rows[2]


def test_one_retry_after_a_transient_verifier_failure(monkeypatch):
    observed = verifier.VerifierResult(reference="VA-DEMO08", fields=[{"field": "Full name", "value": "Demo"}])
    calls = []

    def flaky(should_stop=None):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("Verifier session did not finish successfully")
        return observed, "verifier-2", "https://share/verifier-2"
    fake = _run_verifier(monkeypatch, flaky, submission_ref="VA-DEMO08")
    assert len(calls) == 2
    assert [t for t, _ in fake.events] == ["status", "receipt", "status"]
    assert fake.events[1][1]["receipt"]["verifier_session"] == "verifier-2"


def test_no_retry_after_cancel_or_on_a_setup_error(monkeypatch):
    calls = []

    def fails(exc):
        def observe(should_stop=None):
            calls.append(1)
            raise exc
        return observe
    monkeypatch.setattr(verifier, "observe", fails(RuntimeError("x")))
    try:
        verifier.observe_with_retry(lambda: True)  # run already cancelled
    except RuntimeError:
        pass
    assert len(calls) == 1
    calls.clear()
    monkeypatch.setattr(verifier, "observe", fails(KeyError("PUBLIC_BASE_URL")))
    try:
        verifier.observe_with_retry(lambda: False)
    except KeyError:
        pass
    assert len(calls) == 1


def test_rate_limit_is_retried_but_bad_key_is_not():
    from hai_agents.core.api_error import ApiError
    assert verifier._transient(ApiError(status_code=429))
    assert verifier._transient(ApiError(status_code=503))
    assert not verifier._transient(ApiError(status_code=401))
