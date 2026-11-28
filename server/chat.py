"""Voice-agent brain: POST /api/chat {"text": "..."} -> {"reply": str, "action": str | None}.

The browser turns speech into text (Web Speech API) and speaks `reply` (ElevenLabs via /api/tts).
`action` is one of run, pause, resume, cancel or None; the web UI calls the matching existing
endpoint (/api/run, /api/pause, ...). The agent can start, pause, resume, cancel and report status.
It can NOT approve a submission: approval stays a deliberate Enter key press on the approval panel,
so ambient speech can never approve. Chat text is data; it never reaches the H agent unfiltered.
"""
import re

from fastapi import APIRouter
from pydantic import BaseModel, Field

try:
    import events
    import llm
except ImportError:  # imported as server.chat
    from server import events, llm

router = APIRouter()

_INTENTS = [
    ("approve", r"\b(approve|submit|send it|confirm)\b"),
    ("cancel", r"\b(cancel|stop|abort|quit)\b"),
    ("pause", r"\b(pause|hold on|wait)\b"),
    ("resume", r"\b(resume|continue|carry on|go on)\b"),
    ("run", r"\b(apply|start|begin|go ahead|run)\b"),
    ("status", r"\b(status|where are you|what are you doing|progress|how is it going)\b"),
]

_STATUS_LINES = {
    "idle": "I'm ready. Say apply to start.",
    "starting": "I'm opening the application in the cloud browser.",
    "running": "I'm filling the application from your CV.",
    "paused": "I'm paused. Say resume to carry on.",
    "asking": "I need an answer from you. Check the question panel.",
    "approving": "Everything is filled. Press Enter to approve, or Escape to cancel.",
    "submitting": "I'm submitting the demo application.",
    "verifying": "I'm checking the confirmation page.",
    "done": "The run is complete. The receipt is on screen.",
    "cancelled": "The run was cancelled.",
    "failed": "The run failed. Check the error on screen.",
}

_SYSTEM = ("You are the voice assistant of Verified Apply, an app that fills job applications for the user "
           "using only facts from their CV. Answer in at most 25 words, plain speech, no markdown. You can start, "
           "pause, resume and cancel the run and report status. You cannot approve a submission: tell the user to "
           "press Enter on the approval panel. Never claim skills the CV does not show.")


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


def detect(text: str) -> str | None:
    t = text.lower()
    for name, pattern in _INTENTS:
        if re.search(pattern, t):
            return name
    return None


@router.post("/api/chat")
def chat(body: ChatIn) -> dict:
    intent = detect(body.text)
    state = events.STATE.get("state", "idle")
    if intent == "approve":
        return {"reply": "I can't approve by voice. Press Enter on the approval panel when the summary is right.",
                "action": None}
    if intent in ("run", "pause", "resume", "cancel"):
        said = {"run": "Starting the application.", "pause": "Pausing.", "resume": "Resuming.",
                "cancel": "Cancelling the run."}[intent]
        return {"reply": said, "action": intent}
    if intent == "status":
        return {"reply": _STATUS_LINES.get(state, "I'm working."), "action": None}
    if llm.available():
        try:
            reply = llm.complete(f"Current app state: {state}. User said: {body.text}", max_tokens=400,
                                 system=_SYSTEM).strip()
            if reply:
                return {"reply": " ".join(reply.split()[:40]), "action": None}
        except Exception:
            pass
    return {"reply": "I can start, pause, resume or cancel the application, or tell you where I am.", "action": None}
