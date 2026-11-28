"""One swappable text-completion function for tailoring and the voice agent (issues #47, voice).

complete(prompt, system=None) picks the first provider whose key is set (env or repo .env):
  XAI_API_KEY       -> xAI Grok   (https://api.x.ai/v1, OpenAI-compatible)
  GROQ_API_KEY      -> Groq       (https://api.groq.com/openai/v1, OpenAI-compatible)
  ANTHROPIC_API_KEY -> Anthropic  (Messages API)
Without a key it raises LLMUnavailable and callers use their deterministic fallback, so the
demo never depends on an LLM key. Writing only: browser actions always go through the H agent.
Only demo CV text may be sent here. Keys are never logged.
"""
import os
import re

import httpx

# (env var, base url, default model, model env override)
_OPENAI_COMPAT = [
    ("XAI_API_KEY", "https://api.x.ai/v1", "grok-4", "XAI_MODEL"),
    ("GROQ_API_KEY", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b", "GROQ_MODEL"),
]
DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-5-5"


def _strip_think(text):
    """Qwen3 and other reasoning models may prefix <think>...</think>; callers want the answer only."""
    return re.sub(r"<think>.*?</think>\s*", "", text, flags=re.S).strip()


class LLMUnavailable(RuntimeError):
    pass


def _load_env():
    try:
        from hai_client import load_dotenv
    except ImportError:  # imported as server.llm
        from server.hai_client import load_dotenv
    load_dotenv()


def provider() -> str | None:
    _load_env()
    for var, *_ in _OPENAI_COMPAT:
        if os.getenv(var):
            return var.split("_")[0].lower()
    return "anthropic" if os.getenv("ANTHROPIC_API_KEY") else None


def available() -> bool:
    return provider() is not None


def complete(prompt: str, max_tokens: int = 1200, timeout: float = 60.0, system: str | None = None) -> str:
    _load_env()
    for var, base, model, model_env in _OPENAI_COMPAT:
        key = os.getenv(var)
        if key:
            messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
            name = os.getenv(model_env, model)
            payload = {"model": name, "max_tokens": max_tokens, "messages": messages}
            if name.startswith("openai/gpt-oss"):
                payload["reasoning_effort"] = "low"  # reasoning tokens would otherwise eat a short answer budget
            resp = httpx.post(f"{base}/chat/completions", headers={"Authorization": f"Bearer {key}"},
                              json=payload, timeout=timeout)
            resp.raise_for_status()
            return _strip_think(resp.json()["choices"][0]["message"]["content"])
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise LLMUnavailable("no XAI_API_KEY, GROQ_API_KEY or ANTHROPIC_API_KEY set")
    body = {"model": os.getenv("ANTHROPIC_MODEL", DEFAULT_ANTHROPIC_MODEL), "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}]}
    if system:
        body["system"] = system
    resp = httpx.post("https://api.anthropic.com/v1/messages",
                      headers={"x-api-key": key, "anthropic-version": "2023-06-01"}, json=body, timeout=timeout)
    resp.raise_for_status()
    return "".join(b.get("text", "") for b in resp.json().get("content", []) if b.get("type") == "text")
