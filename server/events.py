"""Server -> web event bus (contracts/api.md, "Server-Sent Events at GET /api/stream").

`emit(type, **fields)` stamps `ts` and fans the event out to every SSE subscriber.
Safe to call from any thread (the filler and the gate tools run in worker threads).

`STATE` is the shared run state other modules read:
  state       one of the `status` states in contracts/api.md
  session_id  the filler's H session id
  page_state  latest {"url", "fields"} posted by the testform (written by gate.py)
  fields      {field name: field record} the filler has emitted (read by verifier.py)
  job_url     the form start URL of the current run
  approved    last approval_result.approved (None until one is emitted)
  live_view   Agent View URL of the filler session
"""

from __future__ import annotations

import json
import queue
import threading
from datetime import datetime, timezone
from typing import Any, Iterator

STATE: dict[str, Any] = {
    "state": "idle",
    "session_id": None,
    "page_state": None,
    "fields": {},
    "job_url": None,
    "approved": None,
    "live_view": None,
}

_lock = threading.Lock()
_subscribers: list[queue.Queue] = []
_history: list[dict] = []  # events of the current run, replayed to late subscribers
_HISTORY_MAX = 500


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def emit(type: str, **fields: Any) -> dict:
    """Publish one event `{"type": type, "ts": ISO, **fields}` and keep STATE in sync."""
    event = {"type": type, "ts": now_iso(), **fields}
    with _lock:
        if type == "status":
            STATE["state"] = fields.get("state", STATE["state"])
            if "session_id" in fields:
                STATE["session_id"] = fields["session_id"]
        elif type == "field" and isinstance(fields.get("field"), str):
            STATE["fields"][fields["field"]] = {k: fields[k] for k in ("field", "value", "source", "status") if k in fields}
        elif type == "approval_result":
            STATE["approved"] = bool(fields.get("approved"))
        elif type == "live_view":
            STATE["live_view"] = fields.get("url")
        _history.append(event)
        del _history[:-_HISTORY_MAX]
        subscribers = list(_subscribers)
    for q in subscribers:
        q.put(event)
    return event


def reset_run(job_url: str | None = None) -> None:
    """Clear per-run state at the start of a new run (keeps page_state, which the form owns)."""
    with _lock:
        _history.clear()
        STATE.update(session_id=None, fields={}, job_url=job_url, approved=None, live_view=None)


def subscribe(replay: bool = True) -> queue.Queue:
    q: queue.Queue = queue.Queue()
    with _lock:
        if replay and _history:
            for ev in _history:
                q.put(ev)
        else:
            q.put({"type": "status", "ts": now_iso(), "state": STATE["state"], "session_id": STATE["session_id"]})
        _subscribers.append(q)
    return q


def unsubscribe(q: queue.Queue) -> None:
    with _lock:
        if q in _subscribers:
            _subscribers.remove(q)


def sse_lines(q: queue.Queue, keepalive_s: float = 15.0) -> Iterator[str]:
    """Blocking generator of SSE frames for one subscriber; yields a comment as keepalive."""
    while True:
        try:
            event = q.get(timeout=keepalive_s)
        except queue.Empty:
            yield ": keepalive\n\n"
            continue
        yield f"data: {json.dumps(event, default=str)}\n\n"


# One module object whether imported as `events` (server/ on sys.path) or `server.events`
# (repo root on sys.path, as gate.py and verifier.py do); otherwise STATE/subscribers split.
import sys as _sys  # noqa: E402

for _alias in ("events", "server.events"):
    _sys.modules.setdefault(_alias, _sys.modules[__name__])
