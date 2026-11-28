"""T2 hello run: one H agent opens a URL and returns structured output.

Usage:
    python server/hello.py [URL] [--agent h/web-surfer-pro] [--quota]

Prints the session id, status, structured answer and Agent View replay link.
Writes the result to server/runs/hello-<session id>.json (gitignored).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pydantic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hai_client import make_client  # noqa: E402

RUNS_DIR = Path(__file__).resolve().parent / "runs"


class PageSummary(pydantic.BaseModel):
    url: str = pydantic.Field(description="The address of the page you ended on")
    title: str = pydantic.Field(description="The page title or main heading")
    first_link_text: str = pydantic.Field(description="Visible text of the first link in the page body, or empty")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("url", nargs="?", default="https://example.com")
    ap.add_argument("--agent", default="h/web-surfer-pro")
    ap.add_argument("--quota", action="store_true", help="only check the key via GET /sessions/quota")
    ap.add_argument("--max-steps", type=int, default=10)
    args = ap.parse_args()

    client = make_client()
    if args.quota:
        print(client.sessions.get_session_quota())
        return 0

    t0 = time.time()
    handle = client.start_session(
        agent=args.agent,
        messages=f"Open {args.url}. Read the page and report its URL, title and the text of the first link. Do not click anything.",
        overrides={"agent.environments[kind=web].start_url": args.url},
        max_steps=args.max_steps,
        answer_schema=PageSummary,
    )
    print(f"session: {handle.id}", flush=True)
    result = handle.wait_for_completion(timeout_seconds=300)
    session = handle.get()
    replay = getattr(session, "agent_view_url", None)
    share_url = None
    try:  # public no-login replay link; share_url is a path on the API host
        shared = client.sessions.share_session(handle.id)
        path = getattr(shared, "share_url", None)
        if path:
            share_url = path if path.startswith("http") else client._client_wrapper.get_base_url().split("/api")[0] + path
    except Exception as exc:  # sharing is optional for the hello run
        share_url = f"share failed: {type(exc).__name__}"

    answer = result.answer.model_dump() if isinstance(result.answer, pydantic.BaseModel) else result.answer
    out = {
        "session_id": handle.id,
        "agent": args.agent,
        "status": str(result.status),
        "outcome": result.outcome,
        "error": result.error,
        "answer": answer,
        "replay_url": replay,
        "share_url": share_url,
        "events": len(result.events),
        "seconds": round(time.time() - t0, 1),
    }
    RUNS_DIR.mkdir(exist_ok=True)
    (RUNS_DIR / f"hello-{handle.id}.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(json.dumps(out, indent=2, default=str))
    # h/web-surfer-pro settles as "idle" (waiting for a next message) and keeps holding a
    # concurrency slot; cancel it once we have the answer.
    if str(result.status) == "idle":
        handle.cancel()
    ok = str(result.status) in ("completed", "idle") and answer is not None
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
