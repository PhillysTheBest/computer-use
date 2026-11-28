"""GET /health: is the server up, and is HAI_API_KEY set? Reports a boolean only, never the key."""

from __future__ import annotations

import os

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"ok": True, "hai_api_key_set": bool(os.getenv("HAI_API_KEY", "").strip())}
