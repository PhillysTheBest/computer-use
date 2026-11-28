"""Unit tests for the filler: event -> narration mapping on recorded and fake events, run control.

No network: the H client is faked. Run: pytest server/tests/test_filler.py
"""

from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

SERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER))

import events  # noqa: E402
import filler  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
FACTS = filler.load_facts()


def policy(content="", reasoning="", tool_reqs=None):
    return {"type": "AgentEvent", "data": {"kind": "policy_event", "content": content, "reasoning_content": reasoning, "tool_reqs": tool_reqs or []}}


# ------------------------------------------------------------ mapping on the recorded T2 session


def test_recorded_hello_session_maps_to_one_narration():
    evs = json.loads((FIXTURES / "hello_events.json").read_text(encoding="utf-8"))
    mapper = filler.EventMapper(FACTS)
    out = [item for ev in evs for item in mapper.process(ev)]
    narr = [f for t, f in out if t == "narration"]
    assert len(narr) == 1
    # content was empty and there is no Say: line, so the tool request (answer) names the step
    assert narr[0]["text"] == "Done, reporting what was filled"
    assert narr[0]["step"] == 1
    assert mapper.answer == {"url": "https://example.com/", "title": "Example Domain", "first_link_text": "Learn more"}
    # idle state change is not a status we forward
    assert not [f for t, f in out if t == "status"]


# ------------------------------------------------------------ narration rules


def test_say_line_wins_and_names_a_fact_field():
    mapper = filler.EventMapper(FACTS)
    out = mapper.process(policy(reasoning="Say: Typing job title from f4\nThe field is empty, I will type.", tool_reqs=[{"tool_name": "type", "args": {"text": "Backend Intern"}}]))
    assert out[0] == ("narration", {"text": "Typing job title from f4", "step": 1})
    assert out[1] == ("field", {"field": "job_title", "value": "Backend Intern", "source": "f4", "status": "filled"})


def test_trailing_full_stop_is_dropped_but_urls_kept():
    assert filler.clamp_words("Typing phone from f3.") == "Typing phone from f3"
    assert filler.clamp_words("The page is at https://example.com/.") == "The page is at https://example.com/."


def test_narration_is_at_most_12_words():
    mapper = filler.EventMapper(FACTS)
    out = mapper.process(policy(content="Say: " + " ".join(f"w{i}" for i in range(30))))
    assert len(out[0][1]["text"].split()) == 12


def test_repeated_intent_is_not_re_emitted_but_step_counts():
    mapper = filler.EventMapper(FACTS)
    a = mapper.process(policy(content="Say: Clicking the continue arrow"))
    b = mapper.process(policy(content="Say: Clicking the continue arrow"))
    c = mapper.process(policy(content="Say: Typing email from f2"))
    assert [t for t, _ in a] == ["narration"]
    assert b == []
    assert c[0][1] == {"text": "Typing email from f2", "step": 3}


def test_reasoning_first_sentence_is_last_resort():
    mapper = filler.EventMapper(FACTS)
    out = mapper.process(policy(reasoning="I need to scroll down to find the date. Then pick it."))
    assert out == [("narration", {"text": "I need to scroll down to find the date", "step": 1})]


def test_tool_request_fallback_when_no_text():
    mapper = filler.EventMapper(FACTS)
    out = mapper.process(policy(tool_reqs=[{"tool_name": "ask_user", "args": {"field": "right_to_work", "question": "Right to work?"}}]))
    assert out == [("narration", {"text": "Asking you about right_to_work", "step": 1})]
    assert filler.describe_tool("click_element", {"element": "the arrow button"}) == "Clicking the arrow button"
    assert filler.describe_tool("request_approval", {}) == "Asking you to approve the review page"


def test_ask_user_result_becomes_asked_or_blank_record():
    mapper = filler.EventMapper(FACTS)
    asked = mapper.process({"type": "AgentEvent", "data": {"kind": "tool_result", "tool_req": {"tool_name": "ask_user", "args": {"field": "right_to_work"}}, "result": '{"answer": "yes"}'}})
    blank = mapper.process({"type": "AgentEvent", "data": {"kind": "tool_result", "tool_req": {"tool_name": "ask_user", "args": {"field": "cover_note"}}, "result": {"answer": ""}}})
    assert asked == [("field", {"field": "right_to_work", "value": "yes", "source": "user", "status": "asked"})]
    assert blank == [("field", {"field": "cover_note", "value": "", "source": "blank", "status": "blank"})]


def test_pause_and_error_events():
    mapper = filler.EventMapper(FACTS)
    assert mapper.process({"type": "ActiveStateChangeEvent", "data": {"state": "paused"}}) == [("status", {"state": "paused"})]
    assert mapper.process({"type": "AgentEvent", "data": {"kind": "error_event", "error": "boom"}}) == [("error", {"message": "boom"})]


def test_final_field_records_from_answer():
    recs = filler.final_field_records(json.dumps({"reached_review": True, "submitted": False, "fields": [{"field": "email", "value": "alex.rivera@example.test", "source": "f2", "status": "filled"}]}))
    assert recs == [{"field": "email", "value": "alex.rivera@example.test", "source": "f2", "status": "filled"}]
    assert filler.final_field_records(None) == []


def test_final_records_use_form_names_and_empty_blanks():
    # shape seen in live run f3be3aec: labels instead of names, prose in blank values
    recs = filler.final_field_records({"fields": [
        {"field": "Full name", "value": "Alex Rivera", "source": "f1", "status": "filled"},
        {"field": "Skills", "value": "Python, SQL", "source": "f6", "status": "filled"},
        {"field": "Right to work in the UK", "value": "(left blank - not claimed)", "source": "blank", "status": "blank"},
        {"field": "Cover note (optional)", "value": "(left blank)", "source": "blank", "status": "blank"},
    ]})
    assert [r["field"] for r in recs] == ["full_name", "skills", "right_to_work", "cover_note"]
    assert recs[2] == {"field": "right_to_work", "value": "", "source": "blank", "status": "blank"}


def test_task_never_lists_not_claimed_as_facts():
    task = filler.build_task("https://x.test/form/index.html", FACTS)
    facts_part, _, rest = task.partition("NOT CLAIMED")
    assert "Kubernetes" not in facts_part and "Kubernetes" in rest
    assert "f4: job_title = Backend Intern" in facts_part


def test_task_asks_the_user_instead_of_forbidding_the_field():
    # live runs 051dfb13 and 4d0dfa7a: right_to_work was listed as "never enter", so ask_user never ran
    task = filler.build_task("https://x.test/form/index.html", FACTS)
    ask_part = task.partition("ASK THE USER")[2].partition("NOT CLAIMED")[0]
    never_part = task.partition("NOT CLAIMED")[2].partition("Steps:")[0]
    assert "right_to_work = Right to work in the UK" in ask_part
    assert "Right to work" not in never_part
    assert "Kubernetes" in never_part and "Cover note" in never_part
    assert "cover_note" not in ask_part


def test_skill_file_parses():
    skill = filler.load_skill(SERVER / "skills" / "narrate-and-gate.md")
    assert skill.name == "narrate-and-gate"
    assert "request_approval" in skill.body


# ------------------------------------------------------------ run control with a fake H client


class FakeHandle:
    def __init__(self):
        self.id = "sess-fake"
        self.calls: list[str] = []
        self.done = threading.Event()

    def get(self):
        return SimpleNamespace(agent_view_url=f"https://platform.hcompany.ai/agents/sessions/{self.id}")

    def wait_for_completion(self, **_):
        self.done.wait(5)
        status = "interrupted" if "cancel" in self.calls else "idle"
        return SimpleNamespace(status=status, answer={"reached_review": True, "submitted": False, "fields": []}, error=None)

    def pause(self):
        self.calls.append("pause")

    def resume(self):
        self.calls.append("resume")

    def send_message(self, text):
        self.calls.append(f"msg:{text}")

    def cancel(self):
        self.calls.append("cancel")
        self.done.set()


class FakeClient:
    def __init__(self, handle):
        self.handle = handle
        self.created: dict = {}
        self.sessions = SimpleNamespace(get_session_changes=self._changes)
        self._sent = False

    def start_session(self, **params):
        self.created = params
        return self.handle

    def _changes(self, session_id, from_index=0, **_):
        if self._sent:
            time.sleep(0.05)
            return None
        self._sent = True
        return SimpleNamespace(new_events=[SimpleNamespace(model_dump=lambda mode="json": policy(content="Say: Typing full name from f1"))])


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://tunnel.test/")
    handle = FakeHandle()
    client = FakeClient(handle)
    r = filler.FillerRun(client_factory=lambda: client)
    q = events.subscribe(replay=False)
    yield r, handle, client, q
    handle.done.set()
    events.unsubscribe(q)


def drain(q, until_type=None, until_state=None, timeout=3.0, until_text=None):
    got, end = [], time.time() + timeout
    while time.time() < end:
        try:
            ev = q.get(timeout=0.1)
        except Exception:
            continue
        got.append(ev)
        if until_type and ev["type"] == until_type and (until_text is None or ev.get("text") == until_text):
            break
        if until_state and ev["type"] == "status" and ev.get("state") == until_state:
            break
    return got


def test_run_emits_live_view_and_narration_then_409_then_cancel(run):
    r, handle, client, q = run
    r.start()
    got = drain(q, until_type="narration", until_text="Typing full name from f1")
    types = [e["type"] for e in got]
    assert "live_view" in types and types[-1] == "narration"
    boot = [e for e in got if e["type"] == "narration" and e["step"] == 0]
    assert boot and boot[0]["text"] == "Opening the application form"
    assert got[-1]["text"] == "Typing full name from f1" and "ts" in got[-1]
    assert events.STATE["job_url"] == "https://tunnel.test/form/index.html"
    assert events.STATE["fields"]["full_name"]["source"] == "f1"
    # session params: our browser start URL, answer schema, no queueing
    env = client.created["agent"].environments[0]
    assert env.start_url == "https://tunnel.test/form/index.html"
    assert client.created["queue"] is False
    with pytest.raises(filler.RunActive):
        r.start()
    r.pause()
    r.resume()
    r.send_message("I typed the phone myself")
    r.cancel()
    got = drain(q, until_state="cancelled")
    assert handle.calls[:4] == ["pause", "resume", "msg:I typed the phone myself", "cancel"]
    r._thread.join(3)
    assert not r.active
    assert events.STATE["state"] == "cancelled"


def test_idle_finish_cancels_session_and_reports_done(run):
    r, handle, client, q = run
    r.start()
    drain(q, until_type="narration", until_text="Typing full name from f1")
    handle.done.set()  # session settles idle without approval
    drain(q, until_state="done")
    r._thread.join(3)
    assert "cancel" in handle.calls  # idle slot released
    assert events.STATE["state"] == "done"


@pytest.mark.parametrize("gate_state,expected", [("submitting", "submitting"), ("asking", "asking"), ("paused", "running")])
def test_session_running_event_does_not_override_gate_states(gate_state, expected):
    r = filler.FillerRun(client_factory=lambda: None)
    resumed = SimpleNamespace(model_dump=lambda mode="json": {"type": "ActiveStateChangeEvent", "data": {"state": "running"}})
    batches = [SimpleNamespace(new_events=[resumed])]
    client = SimpleNamespace(sessions=SimpleNamespace(get_session_changes=lambda *a, **k: batches.pop() if batches else None))
    r._stop.set()
    events.STATE["state"] = gate_state
    r._tail(client, "sess-fake", filler.EventMapper(FACTS))
    assert events.STATE["state"] == expected


def test_live_view_prefers_public_share_link_on_the_api_host():
    handle = FakeHandle()
    client = SimpleNamespace(
        sessions=SimpleNamespace(share_session=lambda sid: SimpleNamespace(share_url=f"/share/{sid}")),
        _client_wrapper=SimpleNamespace(get_base_url=lambda: "https://agp.eu.hcompany.ai/api/v2"),
    )
    assert filler.FillerRun._live_view_url(client, handle) == "https://agp.eu.hcompany.ai/share/sess-fake"


def test_live_view_falls_back_to_the_eu_host(monkeypatch):
    monkeypatch.delenv("HAI_REGION", raising=False)
    client = SimpleNamespace(sessions=SimpleNamespace())  # sharing unavailable
    assert filler.FillerRun._live_view_url(client, FakeHandle()) == "https://platform.eu.hcompany.ai/agent-view/sess-fake"


def test_steering_without_run_raises():
    r = filler.FillerRun(client_factory=lambda: None)
    with pytest.raises(filler.NoRun):
        r.pause()


def test_start_requires_public_base_url(monkeypatch):
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)
    with pytest.raises(ValueError):
        filler.FillerRun(client_factory=lambda: None).start()


def test_events_is_one_module_under_both_import_names():
    sys.path.insert(0, str(SERVER.parent))
    import importlib

    pkg_events = importlib.import_module("server.events")
    assert pkg_events is events and pkg_events.STATE is events.STATE


def test_start_resets_gate_between_runs(monkeypatch, run):
    r, handle, client, q = run
    calls = []
    monkeypatch.setitem(sys.modules, "gate", SimpleNamespace(reset=lambda: calls.append("reset"), build_gate_tools=lambda: []))
    r.start()
    drain(q, until_type="narration", until_text="Typing full name from f1")
    assert calls == ["reset"]


# ------------------------------------------------------------ live agent screen


def test_observation_event_becomes_screen_with_page_url():
    evs = json.loads((FIXTURES / "hello_events.json").read_text(encoding="utf-8"))
    mapper = filler.EventMapper(FACTS)
    screens = [f for ev in evs for t, f in mapper.process(ev) if t == "screen"]
    assert screens, "the recorded session has an observation with a screenshot"
    assert "/resources/" in screens[0]["source"] and screens[0]["page"] == "https://example.com/"


def test_screen_store_fetches_once_by_bucket_and_key():
    calls = []

    class Sessions:
        def get_session_resource(self, sid, bucket, key):
            calls.append((sid, bucket, key))
            return iter([b"\x89PNG", b"rest"])

    client = SimpleNamespace(sessions=Sessions())
    store = filler.ScreenStore()
    n = store.add(client, "s1", "https://agp.eu.hcompany.ai/api/v1/trajectories/s1/resources/bucket-x/s1/shot.png")
    assert store.get(n) == b"\x89PNGrest" and store.get(n) == b"\x89PNGrest"
    assert calls == [("s1", "bucket-x", "s1/shot.png")]
    assert store.get(n + 1) is None
    store.reset()
    assert store.get(n) is None


# ------------------------------------------------------------ early cancel (#19, session d7ce4b83)


class BootingHandle(FakeHandle):
    """H ignores a cancel sent while it is still booting the browser; the next one works."""

    def __init__(self, ignore=1):
        super().__init__()
        self.ignore = ignore

    def status(self):
        return SimpleNamespace(status="interrupted" if self.done.is_set() else "running")

    def cancel(self):
        self.calls.append("cancel")
        if self.calls.count("cancel") > self.ignore:
            self.done.set()


def test_ignored_early_cancel_is_resent_until_the_session_stops(monkeypatch):
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://tunnel.test/")
    monkeypatch.setattr(filler, "CANCEL_RECHECK_S", 0.02)
    handle = BootingHandle()
    r = filler.FillerRun(client_factory=lambda: FakeClient(handle))
    q = events.subscribe(replay=False)
    try:
        r.start()
        drain(q, until_type="narration")  # Esc right after the opening narration
        r.cancel()
        r._thread.join(3)
        assert handle.calls.count("cancel") >= 2 and handle.done.is_set()
        assert not r.active  # so the next POST /api/run is not a 409
        assert events.STATE["state"] == "cancelled"
        r2 = BootingHandle(ignore=0)
        r._client_factory = lambda: FakeClient(r2)
        r.start()  # no RunActive
        drain(q, until_type="live_view")
        r.cancel()
        r._thread.join(3)
    finally:
        handle.done.set()
        events.unsubscribe(q)


def test_cancel_while_starting_stops_the_session_once_it_exists(monkeypatch):
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://tunnel.test/")
    handle, release = FakeHandle(), threading.Event()

    class SlowClient(FakeClient):
        def start_session(self, **params):
            release.wait(3)
            return super().start_session(**params)
    r = filler.FillerRun(client_factory=lambda: SlowClient(handle))
    q = events.subscribe(replay=False)
    try:
        r.start()
        r.cancel()  # Esc during "starting": used to raise NoRun and leave the run going
        assert events.STATE["state"] == "cancelled" and events.STATE["cancelled"] is True
        release.set()
        r._thread.join(3)
        assert not r.active and "cancel" in handle.calls
        got = drain(q, timeout=0.3)
        assert not [e for e in got if e["type"] in ("live_view", "narration")]
        assert not [e for e in got if e["type"] == "status" and e["state"] == "running"]
        assert events.STATE["state"] == "cancelled"
    finally:
        release.set()
        handle.done.set()
        events.unsubscribe(q)


def test_cancel_without_a_run_still_raises():
    with pytest.raises(filler.NoRun):
        filler.FillerRun(client_factory=lambda: None).cancel()


def test_esc_during_verifying_cancels_after_the_filler_exited():
    # Young (#19, 87b8479): POST /api/cancel returned 409 here, so the verifier's H session kept running.
    events.STATE["state"] = "verifying"
    try:
        filler.FillerRun(client_factory=lambda: None).cancel()
        assert events.STATE["state"] == "cancelled" and events.STATE["cancelled"] is True
    finally:
        events.STATE["state"] = "idle"
        events.STATE["cancelled"] = False


# ---- #5 heartbeat / stall detection and #9 reconnect with backoff (docs/missing-and-partial-tasks.md)

def _tail_in_thread(r, client):
    t = threading.Thread(target=r._tail, args=(client, "sess-fake", filler.EventMapper(FACTS)), daemon=True)
    t.start()
    return t


def test_quiet_agent_is_flagged_stalled_then_recovers(monkeypatch):
    monkeypatch.setattr(filler, "STALL_S", 0.05)
    events.STATE["state"] = "running"
    step = SimpleNamespace(model_dump=lambda mode="json": {"type": "ActiveStateChangeEvent", "data": {"state": "running"}})
    moving = threading.Event()

    def changes(*a, **k):
        time.sleep(0.01)
        return SimpleNamespace(new_events=[step] if moving.is_set() else [])

    r = filler.FillerRun(client_factory=lambda: None)
    q = events.subscribe(replay=False)
    t = _tail_in_thread(r, SimpleNamespace(sessions=SimpleNamespace(get_session_changes=changes)))
    try:
        stall = drain(q, until_type="heartbeat")[-1]
        assert stall["stalled"] is True and stall["last_change_s"] >= 0.05
        assert events.STATE["heartbeat"]["stalled"] is True
        moving.set()
        recovered = drain(q, until_type="heartbeat")[-1]
        assert recovered["stalled"] is False
    finally:
        r._stop.set()
        moving.clear()
        t.join(3)
        events.unsubscribe(q)
    assert not t.is_alive()


def test_waiting_on_the_human_is_not_a_stall(monkeypatch):
    monkeypatch.setattr(filler, "STALL_S", 0.0)
    events.STATE["state"] = "asking"
    r = filler.FillerRun(client_factory=lambda: None)
    r._stop.set()  # one poll, then stop
    q = events.subscribe(replay=False)
    try:
        r._tail(SimpleNamespace(sessions=SimpleNamespace(get_session_changes=lambda *a, **k: SimpleNamespace(new_events=[]))),
                "sess-fake", filler.EventMapper(FACTS))
        assert events.STATE["heartbeat"]["stalled"] is False
        assert not [e for e in iter(lambda: None if q.empty() else q.get_nowait(), None) if e["type"] in ("heartbeat", "narration")]
    finally:
        events.unsubscribe(q)


def test_transport_errors_back_off_and_resume_from_the_same_cursor(monkeypatch):
    import httpx

    monkeypatch.setattr(filler, "RECONNECT_BASE_S", 0.001)
    events.STATE["state"] = "running"
    ev = SimpleNamespace(model_dump=lambda mode="json": {"type": "ActiveStateChangeEvent", "data": {"state": "running"}})
    script = [httpx.ConnectError("down"), httpx.ConnectError("down"), [ev], None]
    seen = []
    r = filler.FillerRun(client_factory=lambda: None)

    def changes(session_id, from_index, **k):
        seen.append(from_index)
        step = script.pop(0) if script else None
        if isinstance(step, Exception):
            raise step
        if step is None:
            r._stop.set()
            return None
        return SimpleNamespace(new_events=step)

    q = events.subscribe(replay=False)
    try:
        r._tail(SimpleNamespace(sessions=SimpleNamespace(get_session_changes=changes)), "sess-fake", filler.EventMapper(FACTS))
        got = []
        while not q.empty():
            got.append(q.get_nowait())
    finally:
        events.unsubscribe(q)
    assert seen[:3] == [0, 0, 0]  # the cursor is kept across the failures
    assert seen[3] == 1  # and advances once the batch is read
    assert r.reconnects == 2
    beats = [e for e in got if e["type"] == "heartbeat"]
    assert [b["reconnecting"] for b in beats] == [True, False]  # one drop, one recovery, not one per retry
    lines = [e["text"] for e in got if e["type"] == "narration"]
    assert lines == ["Lost contact with the agent, reconnecting", "Reconnected, picking up where it left off"]
    assert events.STATE["heartbeat"]["reconnects"] == 2


# ---- #2 Cognee memory in the run path, #3 local fallback (docs/missing-and-partial-tasks.md)

def _collect(q):
    got = []
    while not q.empty():
        got.append(q.get_nowait())
    return got


def test_cognee_off_leaves_facts_and_task_unchanged(monkeypatch):
    import memory

    monkeypatch.setattr(memory, "enabled", lambda: False)
    q = events.subscribe(replay=False)
    try:
        assert filler.cv_evidence(FACTS) is FACTS
        assert not [e for e in _collect(q) if e["type"] == "memory"]
    finally:
        events.unsubscribe(q)


def test_cognee_hits_offer_only_the_matched_facts(monkeypatch):
    import memory

    by_label = {"Full name": "f1", "Email": "f2"}
    monkeypatch.setattr(memory, "enabled", lambda: True)

    def fake_ids(question, client=None, timeout=None):
        hit = [fid for label, fid in by_label.items() if label in question]
        return hit or ["f1"]  # every other field also "hits" f1

    monkeypatch.setattr(memory, "candidate_ids", fake_ids)
    q = events.subscribe(replay=False)
    try:
        offered = filler.cv_evidence(FACTS)
        got = _collect(q)
    finally:
        events.unsubscribe(q)
    assert [f["id"] for f in offered["facts"]] == ["f1", "f2"]
    task = filler.build_task("https://tunnel.test/form/index.html", offered)
    assert "- f1:" in task and "- f2:" in task and "- f3:" not in task
    mem = [e for e in got if e["type"] == "memory"]
    assert len(mem) == 6 and all(e["status"] == "hit" and e["source"] == "cognee" and "ms" in e for e in mem)
    assert {e["field"]: e["ids"] for e in mem}["email"] == ["f2"]


def test_cognee_timeout_falls_back_to_all_local_facts(monkeypatch):
    import httpx
    import memory

    monkeypatch.setattr(memory, "enabled", lambda: True)

    def slow(question, client=None, timeout=None):
        raise httpx.ReadTimeout("cognee slow")

    monkeypatch.setattr(memory, "candidate_ids", slow)
    q = events.subscribe(replay=False)
    try:
        offered = filler.cv_evidence(FACTS)
        got = _collect(q)
    finally:
        events.unsubscribe(q)
    assert [f["id"] for f in offered["facts"]] == [f["id"] for f in FACTS["facts"]]
    task = filler.build_task("https://tunnel.test/form/index.html", offered)
    assert all(f"- {f['id']}:" in task for f in FACTS["facts"])
    mem = [e for e in got if e["type"] == "memory"]
    assert mem and all(e["status"] == "timeout" and e["source"] == "local" for e in mem)


def test_screen_urls_differ_between_runs(monkeypatch):
    # QA 28 Nov: n restarts at 0 each run and the browser cached /api/screen/<n>, so run 2 showed run 1
    shot = {"type": "AgentEvent", "data": {"kind": "observation_event", "image": {
        "source": "https://agp.eu.hcompany.ai/api/v1/trajectories/s/resources/bucket/s/shot.png"}, "metadata": {"url": "https://x/form"}}}
    seen = []
    monkeypatch.setattr(events, "emit", lambda type, **f: seen.append((type, f)))
    urls = []
    for sid in ("run-one", "run-two"):
        filler.SCREENS.reset()
        r = filler.FillerRun(client_factory=lambda: None)
        batches = [SimpleNamespace(new_events=[SimpleNamespace(model_dump=lambda mode="json": shot)])]
        client = SimpleNamespace(sessions=SimpleNamespace(get_session_changes=lambda *a, **k: batches.pop() if batches else None))
        r._stop.set()
        r._tail(client, sid, filler.EventMapper(FACTS))
        urls.append([f["url"] for t, f in seen if t == "screen"][-1])
    assert urls[0] != urls[1]
    assert all(u.startswith("/api/screen/0?run=") for u in urls)
