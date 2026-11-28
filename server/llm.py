"""One swappable text-completion function for the tailoring step (issue #47).

`complete(prompt)` uses the Anthropic Messages API when ANTHROPIC_API_KEY is set (env or repo
.env). Without a key it raises LLMUnavailable and callers fall back to the deterministic
templates in server/tailor.py, so the demo never depends on an LLM key.
Only fake CV text may be sent here. The key is never logged.
"""
import os

import httpx

DEFAULT_MODEL = "claude-sonnet-5-5"


class LLMUnavailable(RuntimeError):
    pass


def available() -> bool:
    _load_env()
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def _load_env():
    try:
        from hai_client import load_dotenv
    except ImportError:  # imported as server.llm
        from server.hai_client import load_dotenv
    load_dotenv()


def complete(prompt: str, max_tokens: int = 1200, timeout: float = 60.0) -> str:
    _load_env()
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise LLMUnavailable("ANTHROPIC_API_KEY is not set")
    resp = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
        json={
            "model": os.getenv("ANTHROPIC_MODEL", DEFAULT_MODEL),
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=timeout,
    )
    resp.raise_for_status()
    return "".join(b.get("text", "") for b in resp.json().get("content", []) if b.get("type") == "text")
