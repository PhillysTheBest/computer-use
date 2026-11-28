# Portions adapted from hcompai/computer-use-agents-demos
# (examples/counterfeit_detection/local_tools.py, build_record_tool).
#
# MIT License
#
# Copyright (c) 2026 H Company
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
"""Human gate: ask_user, request_approval, page-state fingerprint, tamper switch, submission.

The two tools run in OUR process, not in the agent's cloud browser: the SDK polling loop calls them
when the agent invokes them and posts the return value back into the session. So a tool can emit an
event to the web UI and then block on a threading.Event until the human answers over HTTP.

The SDK does not re-dispatch tool calls that already have a result (see
counterfeit_detection/main.py `_run_watched`), but it runs tools at least once, so both tools are
idempotent: an identical call that is still pending joins the same wait and reuses its call id, and
an identical ask_user that was already answered returns the same answer.

Contract: contracts/api.md and contracts/tools.json.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import logging
import secrets
import string
import sys
import threading
import time
import types
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# Import P1's events module the same way main.py and verifier.py do (bare `import events` with
# server/ on sys.path), so the gate's events reach the same STATE and SSE subscribers.
_SERVER_DIR = str(Path(__file__).resolve().parent)
if _SERVER_DIR not in sys.path:
    sys.path.insert(0, _SERVER_DIR)

try:
    import events  # P1 owns server/events.py
except ModuleNotFoundError as exc:  # only when events.py itself is absent; its own errors still raise
    if exc.name != "events":
        raise
    logging.getLogger(__name__).warning("server/events.py not found: gate events go to the log only")
    events = types.ModuleType("events")
    events.STATE = {}
    events.emit = lambda type, **fields: logging.getLogger("events").info("event %s %s", type, fields)
    sys.modules["events"] = events

from events import STATE, emit  # noqa: E402 - STATE is mutated in place by events.py, never rebound
from fingerprint import fingerprint, url_path  # noqa: E402

logger = logging.getLogger(__name__)

ASK_TIMEOUT_S = 120.0
APPROVAL_TIMEOUT_S = 300.0
ACCOUNT_TIMEOUT_S = 600.0  # a human creating an account or signing in on a real site needs minutes, not 2
REVIEW_PATH_SUFFIX = "review.html"


@dataclass
class _Pending:
    call_id: str
    key: str
    done: threading.Event = field(default_factory=threading.Event)  # the human acted (or timeout)
    final: threading.Event = field(default_factory=threading.Event)  # the tool result is settled
    result: Any = None


@dataclass
class _Gate:
    lock: threading.Lock = field(default_factory=threading.Lock)
    calls: dict = field(default_factory=dict)  # call_id -> _Pending
    by_key: dict = field(default_factory=dict)  # idempotency key -> call_id
    answers: dict = field(default_factory=dict)  # idempotency key -> answered ask_user result
    page_state: Optional[dict] = None  # latest {"url", "fields", "fingerprint"}
    review_state: Optional[dict] = None  # latest page-state on the review page
    grant: Optional[dict] = None  # {"fingerprint", "used"}: single-use approval
    tamper_on: bool = False
    submission: Optional[dict] = None

    def next_id(self, prefix: str) -> str:
        # Unique across reset(): the web UI drops a question/approval whose call_id it already showed,
        # so a new run restarting at ask-1 would never show its question after a timeout or Esc.
        return f"{prefix}-{next(_CALL_IDS)}"


_CALL_IDS = itertools.count(1)  # module-level so reset() does not restart it


GATE = _Gate()


def reset() -> None:
    """Clear all gate state (new run, and between tests).

    Any tool still blocked is released first (ask_user -> blank answer, request_approval -> not approved),
    so it returns promptly instead of waiting out its timeout against a gate that no longer knows its call id.
    """
    global GATE
    old = GATE
    with old.lock:
        for pending in old.calls.values():
            if not pending.done.is_set():
                if pending.call_id.startswith("ask-"):
                    pending.result = {"answer": ""}
                pending.done.set()
    GATE = _Gate()


def _set_state(state: str) -> None:
    STATE["state"] = state
    emit("status", state=state, session_id=STATE.get("session_id"))


def _wait(event: threading.Event, timeout: float) -> bool:
    """Wait for `event`, but give up early when the run is cancelled (P1 sets STATE['cancelled'] on Esc)."""
    end = time.monotonic() + timeout
    while not event.is_set():
        left = end - time.monotonic()
        if left <= 0 or STATE.get("cancelled"):
            return event.is_set()
        event.wait(min(0.25, left))
    return True


def _released(pending: "_Pending") -> bool:
    """True when the run was cancelled or reset() dropped this call: the tool must not touch the status."""
    return bool(STATE.get("cancelled")) or GATE.calls.get(pending.call_id) is not pending


def _key(tool: str, args: dict) -> str:
    args = {**args, "_session": STATE.get("session_id")}  # never reuse a call across runs
    raw = json.dumps({"tool": tool, "args": args}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _open_call(prefix: str, key: str) -> tuple[_Pending, bool]:
    """Return (pending, is_new). An identical call still pending is joined, not duplicated."""
    with GATE.lock:
        existing = GATE.calls.get(GATE.by_key.get(key, ""))
        if existing is not None and not existing.done.is_set():
            return existing, False
        pending = _Pending(call_id=GATE.next_id(prefix), key=key)
        GATE.calls[pending.call_id] = pending
        GATE.by_key[key] = pending.call_id
        return pending, True


def _approval_valid() -> tuple[bool, str]:
    """Callers hold GATE.lock, so this check and the submission that follows are one atomic step."""
    if STATE.get("cancelled"):
        # Esc after Enter: H can still run a step or two after cancel, so the grant must die here,
        # not when the provider confirms. It never comes back; a new run starts with a fresh gate.
        GATE.grant = None
        return False, "run cancelled"
    grant, state = GATE.grant, GATE.page_state
    if grant is None:
        return False, "not approved"
    if grant["used"]:
        return False, "approval already used"
    if state is None or state["fingerprint"] != grant["fingerprint"]:
        return False, "page changed after approval"
    return True, "approved"


def _page_true_fields(fields: list, snapshot: Optional[dict]) -> list:
    """The approval panel shows the values on the page the fingerprint covers, not the agent's account.

    The agent describes the review page in its own words; if it misread a value (or the page changed
    before it called), the human would approve text that differs from what gets submitted. Each record
    whose `field` names a page field gets the page's value; the agent's source and status are kept.
    """
    page = (snapshot or {}).get("fields") or {}
    shown = []
    for record in fields if isinstance(fields, list) else []:
        if isinstance(record, dict) and record.get("field") in page:
            value = page[record["field"]]
            record = {**record, "value": "" if value is None else str(value)}
        shown.append(record)
    return shown


# ---------------------------------------------------------------- tools


def _real_job_run() -> bool:
    """True for a job-URL run on a real company form (not our test form)."""
    job_url = STATE.get("job_url")
    return bool(job_url) and url_path(job_url) != TEST_FORM_START


def ask_user_impl(field: str, question: str, timeout: float = ASK_TIMEOUT_S) -> dict:
    if field.strip().lower() == "account":
        timeout = max(timeout, ACCOUNT_TIMEOUT_S)
    elif _real_job_run():
        # Real form: never stall the run on something the CV cannot answer. Leave it blank, keep going, and
        # list it (with the question) in the dashboard's "Needs your confirmation" panel for the human to fix.
        emit("field", field=field, value="", source="blank", status="blank", question=question)
        return {"answer": ""}
    key = _key("ask_user", {"field": field, "question": question})
    with GATE.lock:
        if key in GATE.answers:
            return GATE.answers[key]
    pending, is_new = _open_call("ask", key)
    if is_new:
        emit("question", call_id=pending.call_id, field=field, question=question)
        _set_state("asking")
    answered = _wait(pending.done, timeout)
    with GATE.lock:
        if not pending.done.is_set() or pending.result is None:
            pending.result = {"answer": ""}
            pending.done.set()
            logger.info("ask_user %s got no answer; leaving %s blank", pending.call_id, field)
            answered = False
        released = _released(pending)
        if is_new and answered and not released:  # cache only a real answer from the human
            GATE.answers[key] = pending.result
    if is_new and not released:
        _set_state("running")
    return pending.result


NOT_TEST_FORM = "not the test form: stop before submit and do not call request_approval again"
TEST_FORM_START = "/form/index.html"  # the filler's default job_url path (filler.py)


def _on_real_form() -> bool:
    """True when this run is not on our test form (job-URL stretch), so nothing may be approved.

    Two independent signals: only our test form posts page-state, and a job_url run names a page
    other than the test form. Either one is enough, so a stale test-form page-state left over from
    an earlier run can never turn a real form's approval into a submit.
    """
    job_url = STATE.get("job_url")
    if job_url and url_path(job_url) != TEST_FORM_START:
        return True
    with GATE.lock:
        return GATE.page_state is None


def request_approval_impl(summary: str, fields: list, timeout: float = APPROVAL_TIMEOUT_S) -> dict:
    key = _key("request_approval", {"summary": summary, "fields": fields})
    if _on_real_form():
        # Real form: never ask the human to approve, never allow a submit, and tell the agent to stop
        # rather than "call again", which would loop until the step limit.
        result = {"approved": False, "reason": NOT_TEST_FORM}
        emit("approval_result", **result)
        return result
    pending, is_new = _open_call("approve", key)
    if not is_new:
        _wait(pending.final, timeout)
        return pending.result if pending.final.is_set() else {"approved": False, "reason": "timed out"}

    with GATE.lock:
        snapshot = GATE.review_state or GATE.page_state
        asked_fp = snapshot["fingerprint"] if snapshot else ""
        shown = _page_true_fields(fields, snapshot)
        GATE.grant = None  # a new request supersedes any earlier approval
    emit("approval", call_id=pending.call_id, summary=summary, fields=shown, fingerprint=asked_fp)
    _set_state("approving")

    decided = _wait(pending.done, timeout)
    with GATE.lock:
        decision = pending.result if decided else None
        current = GATE.page_state["fingerprint"] if GATE.page_state else ""
        if decision is None:
            if STATE.get("cancelled"):
                reason = "run cancelled"
            elif decided:
                reason = "run reset"
            else:
                reason = "timed out waiting for the user"
            result = {"approved": False, "reason": reason}
        elif not decision.get("approved"):
            result = {"approved": False, "reason": "rejected by the user"}
        elif not asked_fp:
            result = {"approved": False, "reason": "no review page seen; open the review page and call again"}
        elif current != asked_fp:
            result = {"approved": False, "reason": "page changed"}
        else:
            GATE.grant = {"fingerprint": asked_fp, "used": False}
            result = {"approved": True, "reason": "approved by the user"}
        pending.result = result
        pending.done.set()
        pending.final.set()
        released = _released(pending)
        dropped = GATE.calls.get(pending.call_id) is not pending  # reset() started a new run
    if not dropped:
        emit("approval_result", approved=result["approved"], reason=result["reason"])
    if not released:  # after Esc or reset() the filler owns the status, so do not flip it back
        _set_state("submitting" if result["approved"] else "running")
    return result


def build_gate_tools() -> list:
    """Return [ask_user, request_approval] as hai_agents tools for run_session(tools=...)."""
    from hai_agents import tool

    @tool(name="ask_user")
    def ask_user(field: str, question: str) -> dict:
        """Ask the user for a form field the CV cannot answer. Call this instead of guessing.

        `field` is the form field name, e.g. right_to_work; `question` is one short plain question.
        Type exactly the answer returned in {"answer": ...}; an empty answer means leave the field blank.
        """
        return ask_user_impl(field, question)

    @tool(name="request_approval")
    def request_approval(summary: str, fields: list[dict]) -> dict:
        """Call on the review page before clicking submit, with what you see on the page.

        `summary` e.g. '8 fields: 6 from CV, 1 from you, 1 blank'; `fields` is one record per form field:
        {"field", "value", "source" (fact id, "user" or "blank"), "status" ("filled"|"asked"|"blank")}.
        Returns {"approved": bool, "reason": str}. Click submit only if approved is true. If approved is
        false, re-read the review page and call again.
        """
        return request_approval_impl(summary, fields)

    return [ask_user, request_approval]


# ---------------------------------------------------------------- HTTP API

router = APIRouter()


class AnswerBody(BaseModel):
    call_id: str
    answer: str = ""


class ApproveBody(BaseModel):
    call_id: str
    approved: bool


class TamperBody(BaseModel):
    on: bool


class PageStateBody(BaseModel):
    url: str
    fields: dict[str, Any] = {}


def _resolve(call_id: str, prefix: str, result: dict) -> dict:
    with GATE.lock:
        pending = GATE.calls.get(call_id)
        if pending is None or not call_id.startswith(prefix):
            raise HTTPException(404, f"unknown call_id {call_id}")
        if pending.done.is_set() or pending.result is not None:
            return {"ok": True, "duplicate": True}
        pending.result = result
        if prefix == "ask-":
            pending.done.set()
    if prefix == "approve-":
        pending.done.set()  # request_approval_impl re-checks the fingerprint and sets the final result
    return {"ok": True}


@router.post("/api/answer")
def post_answer(body: AnswerBody) -> dict:
    return _resolve(body.call_id, "ask-", {"answer": body.answer})


@router.post("/api/approve")
def post_approve(body: ApproveBody) -> dict:
    return _resolve(body.call_id, "approve-", {"approved": body.approved})


@router.post("/api/tamper")
def post_tamper(body: TamperBody) -> dict:
    GATE.tamper_on = body.on
    return {"on": GATE.tamper_on}


@router.get("/api/tamper")
def get_tamper() -> dict:
    return {"on": GATE.tamper_on}


@router.post("/api/page-state")
def post_page_state(body: PageStateBody) -> dict:
    fields = {k: "" if v is None else str(v) for k, v in body.fields.items()}
    path = url_path(body.url)
    state = {"url": path, "fields": fields, "fingerprint": fingerprint(path, fields)}
    with GATE.lock:
        GATE.page_state = state
        if path.endswith(REVIEW_PATH_SUFFIX):
            GATE.review_state = state
        if GATE.grant is not None and GATE.grant["fingerprint"] != state["fingerprint"]:
            GATE.grant = None  # any change after approval voids it
    STATE["page_state"] = {"url": path, "fields": fields}  # binding STATE shape (board #7239797139)
    return {"fingerprint": state["fingerprint"]}


@router.get("/api/submit-allowed")
def get_submit_allowed() -> dict:
    with GATE.lock:
        allowed, reason = _approval_valid()
    return {"allowed": allowed, "reason": reason}


def _new_reference() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "VA-" + "".join(secrets.choice(alphabet) for _ in range(6))


@router.post("/api/submission")
def post_submission(body: PageStateBody):
    with GATE.lock:
        allowed, reason = _approval_valid()
        path = url_path(body.url)
        fields = {k: "" if v is None else str(v) for k, v in body.fields.items()}
        if allowed and fingerprint(path, fields) != GATE.grant["fingerprint"]:
            allowed, reason = False, "submitted fields differ from the approved page"
        if not allowed:
            return JSONResponse({"allowed": False, "reason": reason}, status_code=403)
        GATE.grant["used"] = True  # single-use
        GATE.submission = {
            "reference": _new_reference(),
            "submitted_at": datetime.now(timezone.utc).isoformat(),
            "url": path,
            "fields": fields,
        }
        sub = GATE.submission
    return {"reference": sub["reference"], "submitted_at": sub["submitted_at"]}


@router.get("/api/submission")
def get_submission():
    with GATE.lock:
        sub = GATE.submission
    if sub is None:
        return JSONResponse({"detail": "No submission yet"}, status_code=404)
    return sub


# ---------------------------------------------------------------- live check


def _live_ask(auto_answer: Optional[str] = None) -> int:
    """Live acceptance: one short H session that must call ask_user once and wait for the terminal.

    Usage: python -m server.gate --live-ask [--answer Yes]   (needs HAI_API_KEY in .env; uses 1 session, <= 5 steps)
    """
    import time

    from server.hai_client import make_client

    def terminal_ui() -> None:  # stands in for web/: answers the first question from stdin
        while True:
            pending = [p for p in list(GATE.calls.values()) if p.call_id.startswith("ask-") and not p.done.is_set()]
            if pending:
                answer = auto_answer if auto_answer is not None else input(f"[{pending[0].call_id}] your answer: ")
                print(f"ANSWER {pending[0].call_id} -> {answer!r}", flush=True)
                _resolve(pending[0].call_id, "ask-", {"answer": answer})
                return
            time.sleep(0.2)

    def show(type: str, **f: Any) -> None:  # noqa: A002
        print(f"EVENT {type} {f}", flush=True)

    globals()["emit"] = show
    threading.Thread(target=terminal_ui, daemon=True).start()
    client = make_client()
    handle = client.start_session(
        agent="h/web-surfer-flash",
        messages=(
            "Do not browse. Call the ask_user tool exactly once with field='right_to_work' and "
            "question='Do you have the right to work in the UK?'. Then reply with the answer you got."
        ),
        tools=build_gate_tools(),
        max_steps=5,
    )
    print(f"session: {handle.id}", flush=True)
    t0 = time.time()
    result = handle.wait_for_completion(timeout_seconds=300)
    print(f"status={result.status} answer={result.answer!r} error={result.error} after {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    import sys

    if "--live-ask" in sys.argv:
        auto = sys.argv[sys.argv.index("--answer") + 1] if "--answer" in sys.argv else None
        raise SystemExit(_live_ask(auto))
    print("usage: python -m server.gate --live-ask")
