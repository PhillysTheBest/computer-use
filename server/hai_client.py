"""Shared H Agents API client setup for server/.

Reads HAI_API_KEY from the environment or from the repo-root .env (gitignored).
The key is never printed or logged.
"""

from __future__ import annotations

import os
from pathlib import Path

from hai_agents import Client
from hai_agents.environment import HaiAgentsEnvironment

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_dotenv(path: Path | None = None) -> None:
    """Minimal .env loader (KEY=VALUE lines); does not override existing env vars."""
    for candidate in [path] if path else [Path.cwd() / ".env", REPO_ROOT / ".env"]:
        if candidate and candidate.is_file():
            for line in candidate.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
            return


def make_client() -> Client:
    """Client for HAI_BASE_URL if set, else the EU region unless HAI_REGION=US."""
    load_dotenv()
    base_url = os.getenv("HAI_BASE_URL", "").strip().rstrip("/")
    if base_url:
        return Client(base_url=base_url.removesuffix("/api/v2").removesuffix("/api"))
    region = os.getenv("HAI_REGION", "EU").upper()
    env = HaiAgentsEnvironment.US if region == "US" else HaiAgentsEnvironment.EU
    return Client(environment=env)


# One module object whether imported as `hai_client` (server/ on sys.path) or `server.hai_client`
# (repo root on sys.path, as gate.py and verifier.py do); otherwise STATE/subscribers split.
import sys as _sys  # noqa: E402

for _alias in ("hai_client", "server.hai_client"):
    _sys.modules.setdefault(_alias, _sys.modules[__name__])
