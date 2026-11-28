"""Verified Apply server: one process on http://localhost:8000 (contracts/api.md).

Run from the repo root:  python -m uvicorn --app-dir server main:app --port 8000
Serves web/ at / and /web/, testform/ at /form/, and the JSON API at /api/*.
"""

from __future__ import annotations

import asyncio
import mimetypes
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.responses import Response, StreamingResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from hai_agents.core.api_error import ApiError  # noqa: E402
from pydantic import BaseModel  # noqa: E402

import events  # noqa: E402
import filler  # noqa: E402
from hai_client import REPO_ROOT, load_dotenv  # noqa: E402

load_dotenv()
# Windows can map .mjs to text/plain, and browsers refuse module scripts served that way.
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("text/css", ".css")

app = FastAPI(title="Verified Apply")

# gate.py (P2) and verifier.py (P3) are owned by PhillysTheBest; mount them when present.
for _name in ("gate", "verifier", "tts", "jobreader", "chat", "health", "cvstore", "scorer"):
    try:
        app.include_router(__import__(_name).router)
    except ImportError:
        pass


class RunBody(BaseModel):
    """Optional job-URL run: a company apply page, plus the posting if already read (else read live)."""
    job_url: str | None = None
    job: dict | None = None


class Message(BaseModel):
    text: str


def _steer(action) -> dict:
    try:
        action()
    except filler.NoRun as exc:
        raise HTTPException(409, str(exc))
    except ApiError as exc:  # e.g. pause on a session that already settled
        raise HTTPException(409, f"H API refused: {exc.status_code}")
    return {"ok": True, "state": events.STATE["state"]}


@app.post("/api/run")
def run(body: RunBody | None = None) -> dict:
    body = body or RunBody()
    try:
        filler.RUN.start(job_url=body.job_url, job=body.job)
    except filler.RunActive as exc:
        raise HTTPException(409, str(exc))
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"ok": True, "state": events.STATE["state"]}


@app.post("/api/pause")
def pause() -> dict:
    return _steer(filler.RUN.pause)


@app.post("/api/resume")
def resume() -> dict:
    return _steer(filler.RUN.resume)


@app.post("/api/cancel")
def cancel() -> dict:
    return _steer(filler.RUN.cancel)


@app.post("/api/message")
def message(body: Message) -> dict:
    return _steer(lambda: filler.RUN.send_message(body.text))


@app.get("/api/screen/{n}")
def screen(n: int) -> Response:
    """PNG of the agent's browser at screenshot n of the current run (see filler.ScreenStore)."""
    try:
        png = filler.SCREENS.get(n)
    except Exception as exc:  # H resource fetch failed
        raise HTTPException(502, f"screenshot unavailable: {type(exc).__name__}")
    if png is None:
        raise HTTPException(404, "no such screenshot")
    # no-store: n is reused by the next run, so a cached copy would show the previous run's screen.
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.get("/api/state")
def state() -> dict:
    return {k: v for k, v in events.STATE.items() if k != "page_state"}


@app.get("/api/stream")
async def stream() -> StreamingResponse:
    q = events.subscribe(replay=True)

    async def gen():
        try:
            lines = events.sse_lines(q)
            while True:
                yield await asyncio.to_thread(next, lines)
        finally:
            events.unsubscribe(q)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# Static last so /api/* wins.
if (REPO_ROOT / "testform").is_dir():
    app.mount("/form", StaticFiles(directory=REPO_ROOT / "testform", html=True), name="form")
if (REPO_ROOT / "web").is_dir():
    # index.html asks for /web/style.css and /web/app.mjs (contracts/api.md).
    app.mount("/web", StaticFiles(directory=REPO_ROOT / "web"), name="web-assets")
    app.mount("/", StaticFiles(directory=REPO_ROOT / "web", html=True), name="web")
