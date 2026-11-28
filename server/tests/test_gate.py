import sys
import threading
import time
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from server import gate  # noqa: E402
from server.fingerprint import fingerprint  # noqa: E402

REVIEW = "/form/review.html"
FIELDS = {"full_name": "Ada Lovelace", "job_title": "Backend intern", "right_to_work": "Yes"}


@pytest.fixture
def events(monkeypatch):
    log = []
    monkeypatch.setattr(gate, "emit", lambda type, **f: log.append({"type": type, **f}))
    monkeypatch.setattr(gate, "STATE", {})
    gate.reset()
    return log


@pytest.fixture
def client(events):
    app = FastAPI()
    app.include_router(gate.router)
    return TestClient(app)


def wait_for(events, type_, timeout=2.0):
    end = time.time() + timeout
    while time.time() < end:
        for e in events:
            if e["type"] == type_:
                return e
        time.sleep(0.01)
    raise AssertionError(f"no {type_} event")


def run_in_thread(fn, *args):
    out = {}
    t = threading.Thread(target=lambda: out.setdefault("r", fn(*args)), daemon=True)
    t.start()
    return t, out


def on_test_form(url="/form/index.html"):
    """The test form posts page-state on every page; only a real form never does."""
    gate.GATE.page_state = {"url": url, "fields": {}, "fingerprint": fingerprint(url, {})}


def approve(client, events, fields=FIELDS):
    client.post("/api/page-state", json={"url": REVIEW, "fields": fields})
    t, out = run_in_thread(gate.request_approval_impl, "3 fields", [])
    call = wait_for(events, "approval")
    client.post("/api/approve", json={"call_id": call["call_id"], "approved": True})
    t.join(2)
    return call, out["r"]


def test_fingerprint_stable_under_key_order():
    a = fingerprint(REVIEW, {"a": "1", "b": "2"})
    b = fingerprint(REVIEW, {"b": "2", "a": "1"})
    assert a == b and a.startswith("sha256:") and len(a) == len("sha256:") + 64
    assert fingerprint("https://x.trycloudflare.com/form/review.html", {"a": "1", "b": "2"}) == a
    assert fingerprint(REVIEW, {"a": "1", "b": "3"}) != a


def test_approval_matching_page_allows_submit_then_next_change_blocks(client, events):
    assert client.get("/api/submit-allowed").json()["allowed"] is False
    call, result = approve(client, events)
    assert call["fingerprint"] == fingerprint(REVIEW, FIELDS)
    assert gate.STATE["page_state"] == {"url": REVIEW, "fields": FIELDS}
    assert result == {"approved": True, "reason": "approved by the user"}
    assert client.get("/api/submit-allowed").json()["allowed"] is True
    changed = {**FIELDS, "job_title": "Backend intern (changed)"}
    client.post("/api/page-state", json={"url": REVIEW, "fields": changed})
    assert client.get("/api/submit-allowed").json() == {"allowed": False, "reason": "not approved"}


def test_approval_void_after_tamper_repost_before_enter(client, events):
    client.post("/api/page-state", json={"url": REVIEW, "fields": FIELDS})
    t, out = run_in_thread(gate.request_approval_impl, "3 fields", [])
    call = wait_for(events, "approval")
    client.post("/api/tamper", json={"on": True})
    assert client.get("/api/tamper").json() == {"on": True}
    client.post("/api/page-state", json={"url": REVIEW, "fields": {**FIELDS, "job_title": "x (changed)"}})
    client.post("/api/approve", json={"call_id": call["call_id"], "approved": True})
    t.join(2)
    assert out["r"] == {"approved": False, "reason": "page changed"}
    assert client.get("/api/submit-allowed").json()["allowed"] is False
    assert wait_for(events, "approval_result")["approved"] is False


def test_rejected_approval(client, events):
    client.post("/api/page-state", json={"url": REVIEW, "fields": FIELDS})
    t, out = run_in_thread(gate.request_approval_impl, "3 fields", [])
    call = wait_for(events, "approval")
    client.post("/api/approve", json={"call_id": call["call_id"], "approved": False})
    t.join(2)
    assert out["r"]["approved"] is False
    assert client.get("/api/submit-allowed").json()["allowed"] is False


def test_ask_user_unblocks_on_answer_and_is_idempotent(client, events):
    t, out = run_in_thread(gate.ask_user_impl, "right_to_work", "Do you have the right to work in the UK?")
    q = wait_for(events, "question")
    assert q["field"] == "right_to_work"
    assert gate.STATE["state"] == "asking"
    assert t.is_alive()
    assert client.post("/api/answer", json={"call_id": q["call_id"], "answer": "Yes"}).status_code == 200
    t.join(2)
    assert out["r"] == {"answer": "Yes"}
    assert gate.STATE["state"] == "running"
    # the SDK may run a tool twice: the same call returns the same answer without asking again
    assert gate.ask_user_impl("right_to_work", "Do you have the right to work in the UK?") == {"answer": "Yes"}
    assert [e["type"] for e in events].count("question") == 1
    assert client.post("/api/answer", json={"call_id": "ask-0", "answer": "x"}).status_code == 404


def test_ask_user_timeout_returns_blank(events):
    assert gate.ask_user_impl("salary", "Expected salary?", timeout=0.05) == {"answer": ""}


def test_submission_404_then_snapshot_and_single_use(client, events):
    assert client.get("/api/submission").status_code == 404
    assert client.post("/api/submission", json={"url": REVIEW, "fields": FIELDS}).status_code == 403
    approve(client, events)
    r = client.post("/api/submission", json={"url": REVIEW, "fields": FIELDS})
    assert r.status_code == 200
    ref = r.json()["reference"]
    assert ref.startswith("VA-") and len(ref) == 9
    got = client.get("/api/submission").json()
    assert got["reference"] == ref and got["fields"] == FIELDS and got["url"] == REVIEW
    assert got["submitted_at"] == r.json()["submitted_at"]
    # single-use: a second submit is refused
    assert client.get("/api/submit-allowed").json()["allowed"] is False
    assert client.post("/api/submission", json={"url": REVIEW, "fields": FIELDS}).status_code == 403


def test_build_gate_tools_names():
    pytest.importorskip("hai_agents")
    names = [t.name for t in gate.build_gate_tools()]
    assert names == ["ask_user", "request_approval"]


def test_cancel_stops_waiting(events):
    on_test_form()
    gate.STATE["cancelled"] = True
    t0 = time.time()
    assert gate.ask_user_impl("salary", "Expected salary?", timeout=30) == {"answer": ""}
    assert gate.request_approval_impl("x", [], timeout=30) == {"approved": False, "reason": "run cancelled"}
    assert time.time() - t0 < 2


def test_gate_shares_the_bare_events_module():
    # main.py and verifier.py do `import events`; the gate must use that same module, not a second copy
    import events

    assert sys.modules["events"] is events
    assert gate.events is events


def test_reset_releases_blocked_tools_and_new_run_asks_again(events):
    on_test_form()
    t1, out1 = run_in_thread(gate.ask_user_impl, "salary", "Expected salary?")
    wait_for(events, "question")
    t2, out2 = run_in_thread(gate.request_approval_impl, "x", [])
    wait_for(events, "approval")
    gate.reset()
    t1.join(2)
    t2.join(2)
    assert out1["r"] == {"answer": ""}
    assert out2["r"] == {"approved": False, "reason": "run reset"}
    # the blank answer from the old run is not cached into the new one
    events.clear()
    t3, _ = run_in_thread(gate.ask_user_impl, "salary", "Expected salary?", 0.3)
    assert wait_for(events, "question")["field"] == "salary"
    t3.join(2)


def _statuses_after(events, idx):
    return [e["state"] for e in events[idx:] if e["type"] == "status"]


def test_cancel_during_ask_does_not_flip_state_back_to_running(events):
    t, out = run_in_thread(gate.ask_user_impl, "salary", "Expected salary?")
    wait_for(events, "question")
    gate.STATE["state"] = "cancelled"
    mark = len(events)
    gate.STATE["cancelled"] = True
    t.join(2)
    assert out["r"] == {"answer": ""}
    assert gate.STATE["state"] == "cancelled"
    assert "running" not in _statuses_after(events, mark)
    # a cancelled ask is not cached: the next run asks again
    gate.STATE["cancelled"] = False
    t2, _ = run_in_thread(gate.ask_user_impl, "salary", "Expected salary?", 0.3)
    wait_for(events, "question", timeout=1)
    assert [e["type"] for e in events].count("question") == 2
    t2.join(2)


def test_cancel_during_approval_does_not_flip_state_back_to_running(client, events):
    client.post("/api/page-state", json={"url": REVIEW, "fields": FIELDS})
    t, out = run_in_thread(gate.request_approval_impl, "3 fields", [])
    wait_for(events, "approval")
    gate.STATE["state"] = "cancelled"
    mark = len(events)
    gate.STATE["cancelled"] = True
    t.join(2)
    assert out["r"] == {"approved": False, "reason": "run cancelled"}
    assert gate.STATE["state"] == "cancelled"
    assert _statuses_after(events, mark) == []
    assert wait_for(events, "approval_result")["approved"] is False


def test_reset_released_calls_emit_nothing_into_the_new_run(events):
    on_test_form()
    t1, _ = run_in_thread(gate.ask_user_impl, "salary", "Expected salary?")
    wait_for(events, "question")
    t2, _ = run_in_thread(gate.request_approval_impl, "x", [])
    wait_for(events, "approval")
    mark = len(events)
    gate.reset()
    t1.join(2)
    t2.join(2)
    assert events[mark:] == []


def test_ask_user_timeout_is_not_cached(events):
    assert gate.ask_user_impl("salary", "Expected salary?", timeout=0.05) == {"answer": ""}
    assert gate.ask_user_impl("salary", "Expected salary?", timeout=0.05) == {"answer": ""}
    assert [e["type"] for e in events].count("question") == 2


def test_new_session_asks_again(client, events):
    gate.STATE["session_id"] = "s1"
    t, out = run_in_thread(gate.ask_user_impl, "salary", "Expected salary?")
    q = wait_for(events, "question")
    client.post("/api/answer", json={"call_id": q["call_id"], "answer": "40k"})
    t.join(2)
    gate.STATE["session_id"] = "s2"
    t2, _ = run_in_thread(gate.ask_user_impl, "salary", "Expected salary?", 0.3)
    time.sleep(0.1)
    assert [e["type"] for e in events].count("question") == 2
    t2.join(2)


def test_submission_rejects_fields_that_differ_from_the_approved_page(client, events):
    approve(client, events)
    r = client.post("/api/submission", json={"url": REVIEW, "fields": {**FIELDS, "job_title": "x"}})
    assert r.status_code == 403
    assert r.json()["reason"] == "submitted fields differ from the approved page"
    assert client.post("/api/submission", json={"url": REVIEW, "fields": FIELDS}).status_code == 200


def test_call_ids_stay_unique_across_reset(events):
    # web/app.mjs ignores a question whose call_id it already showed; a timed-out or cancelled
    # question in run 1 must not hide run 2's question
    gate.ask_user_impl("salary", "Expected salary?", timeout=0.05)
    first = wait_for(events, "question")["call_id"]
    gate.reset()
    events.clear()
    gate.ask_user_impl("salary", "Expected salary?", timeout=0.05)
    assert wait_for(events, "question")["call_id"] != first


def test_real_form_without_page_state_stops_at_once_and_never_allows_submit(client, events):
    t0 = time.time()
    result = gate.request_approval_impl("5 fields", [], timeout=30)
    assert result == {"approved": False, "reason": gate.NOT_TEST_FORM}
    assert time.time() - t0 < 1  # the human is not asked to wait
    assert [e["type"] for e in events] == ["approval_result"]  # no approval panel, no status flip
    assert client.get("/api/submit-allowed").json()["allowed"] is False


def test_test_form_page_without_review_still_asks_the_human(client, events):
    client.post("/api/page-state", json={"url": "/form/index.html", "fields": {}})
    t, out = run_in_thread(gate.request_approval_impl, "x", [])
    call = wait_for(events, "approval")  # the test form is not treated as a real form
    client.post("/api/approve", json={"call_id": call["call_id"], "approved": True})
    t.join(2)
    assert out["r"]["reason"] != gate.NOT_TEST_FORM
    # bound to the page it was given on, so the review page's fields cannot be submitted with it
    r = client.post("/api/submission", json={"url": REVIEW, "fields": FIELDS})
    assert r.status_code == 403


def test_real_job_url_stops_even_with_stale_test_form_page_state(client, events):
    client.post("/api/page-state", json={"url": REVIEW, "fields": FIELDS})  # left over from a test-form run
    gate.STATE["job_url"] = "https://jobs.example.com/apply/123"
    result = gate.request_approval_impl("5 fields", [], timeout=30)
    assert result == {"approved": False, "reason": gate.NOT_TEST_FORM}
    assert [e["type"] for e in events] == ["approval_result"]
    assert client.get("/api/submit-allowed").json()["allowed"] is False


def test_test_form_job_url_keeps_the_normal_approval_flow(client, events):
    gate.STATE["job_url"] = "https://abc.trycloudflare.com/form/index.html"
    approve(client, events)
    assert client.get("/api/submit-allowed").json()["allowed"] is True

def test_approval_panel_shows_page_values_not_the_agents_account(client, events):
    client.post("/api/page-state", json={"url": REVIEW, "fields": FIELDS})
    told = [
        {"field": "job_title", "value": "Senior engineer", "source": "f4", "status": "filled"},  # misread
        {"field": "right_to_work", "value": "Yes", "source": "user", "status": "asked"},
        {"field": "not_on_page", "value": "z", "source": "blank", "status": "blank"},
    ]
    t, out = run_in_thread(gate.request_approval_impl, "3 fields", told)
    call = wait_for(events, "approval")
    assert call["fields"] == [
        {"field": "job_title", "value": "Backend intern", "source": "f4", "status": "filled"},
        {"field": "right_to_work", "value": "Yes", "source": "user", "status": "asked"},
        {"field": "not_on_page", "value": "z", "source": "blank", "status": "blank"},
    ]
    assert told[0]["value"] == "Senior engineer"  # the agent's list is not mutated
    client.post("/api/approve", json={"call_id": call["call_id"], "approved": True})
    t.join(2)
    assert out["r"]["approved"] is True


def test_cancel_after_approval_blocks_submission_for_good(client, events):
    """Enter then Esc: a late H step must not reach the confirmation page."""
    approve(client, events)
    assert client.get("/api/submit-allowed").json()["allowed"] is True
    gate.STATE["cancelled"] = True
    assert client.get("/api/submit-allowed").json() == {"allowed": False, "reason": "run cancelled"}
    r = client.post("/api/submission", json={"url": REVIEW, "fields": FIELDS})
    assert r.status_code == 403 and r.json()["reason"] == "run cancelled"
    assert client.get("/api/submission").status_code == 404
    gate.STATE["cancelled"] = False  # the flag clearing alone must not revive the old grant
    assert client.get("/api/submit-allowed").json() == {"allowed": False, "reason": "not approved"}
