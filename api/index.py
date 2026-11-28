"""Vercel entry point: serves the same FastAPI app as `uvicorn server.main:app`.

Limits to know (see docs/vercel.md): Vercel functions are short-lived and do not share memory,
so a long H run (threads, in-memory run state, SSE) is not reliable here. The dashboard and the
test form deploy fine; run the agent itself from a long-lived host or locally behind a tunnel.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))

from main import app  # noqa: E402,F401
