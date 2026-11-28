"""ElevenLabs narration voice (server-side proxy, so the API key never reaches the browser).

POST /api/tts {"text"} -> audio/mpeg. 503 when ELEVENLABS_API_KEY is not set, and the web page
then falls back to the browser's own speech. Lines are short and repeat across runs, so each
(voice, text) is synthesised once and cached in memory.

Env: ELEVENLABS_API_KEY (required), ELEVENLABS_VOICE_ID (optional), ELEVENLABS_MODEL (optional).
"""

from __future__ import annotations

import os
import threading

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

API = "https://api.elevenlabs.io/v1/text-to-speech"
DEFAULT_VOICE = "JBFqnCBsd6RMkjVDRZzb"  # "George", a stock ElevenLabs voice, British English
DEFAULT_MODEL = "eleven_flash_v2_5"  # the low-latency model, so narration keeps up with the agent
MAX_CHARS = 400

router = APIRouter()
# A slow voice must not hold narration: on timeout the web falls back to browser speech (narration.mjs).
TIMEOUT = httpx.Timeout(5.0, connect=2.0)
_cache: dict[tuple[str, str], bytes] = {}
_lock = threading.Lock()


class SpeakBody(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_CHARS)


def _key() -> str:
    return os.getenv("ELEVENLABS_API_KEY", "").strip()


def synthesise(text: str, post=httpx.post) -> bytes:
    key = _key()
    if not key:
        raise HTTPException(503, "ElevenLabs is not configured")
    voice = os.getenv("ELEVENLABS_VOICE_ID", "").strip() or DEFAULT_VOICE
    text = " ".join(text.split())
    with _lock:
        hit = _cache.get((voice, text))
    if hit is not None:
        return hit
    try:
        r = post(
            f"{API}/{voice}",
            params={"output_format": "mp3_44100_64"},
            headers={"xi-api-key": key, "accept": "audio/mpeg"},
            json={"text": text, "model_id": os.getenv("ELEVENLABS_MODEL", "").strip() or DEFAULT_MODEL},
            timeout=TIMEOUT,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"ElevenLabs unreachable: {type(exc).__name__}")
    if r.status_code != 200:
        raise HTTPException(502, f"ElevenLabs refused: {r.status_code}")
    with _lock:
        _cache[(voice, text)] = r.content
    return r.content


@router.get("/api/tts")
def tts_status() -> dict:
    return {"enabled": bool(_key())}


@router.post("/api/tts")
def tts(body: SpeakBody) -> Response:
    return Response(synthesise(body.text), media_type="audio/mpeg", headers={"Cache-Control": "no-store"})
