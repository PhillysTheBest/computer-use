"""Optional Cognee Cloud evidence lookup (builder-1 brief, P2). OFF unless COGNEE_ENABLED=1.

Cognee is a hint, never the authority: it returns candidate fact IDs, which are mapped back
onto the local contracts/facts.json list. Unknown IDs are dropped. Any timeout, HTTP error,
empty result or disabled state falls back to the full local list, so correctness never
depends on the remote service. No approvals, answers or verifier state are ever sent.

Env (server-side only): COGNEE_ENABLED, COGNEE_API_KEY, COGNEE_BASE_URL
(tenant host from the Cognee Cloud dashboard), COGNEE_DATASET (default verified_apply_demo).

Seed once (synthetic facts only):  python server/memory.py seed
Check a lookup:                    python server/memory.py search "Do you know Python?"
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx

FACTS_PATH = Path(__file__).resolve().parents[1] / "contracts" / "facts.json"
TIMEOUT_S = 1.5
_ID = re.compile(r"\bFACT (f\d+)\b")


def _cfg() -> dict:
    return {
        "enabled": os.getenv("COGNEE_ENABLED", "").strip().lower() in {"1", "true", "yes"},
        "key": os.getenv("COGNEE_API_KEY", "").strip(),
        "base": os.getenv("COGNEE_BASE_URL", "").strip().rstrip("/"),
        "dataset": os.getenv("COGNEE_DATASET", "verified_apply_demo").strip(),
    }


def enabled() -> bool:
    c = _cfg()
    return bool(c["enabled"] and c["key"] and c["base"])


def load_facts(path: Path = FACTS_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def fact_lines(data: dict) -> list[str]:
    """One text entry per fact with a stable ID, plus the explicit negative restrictions."""
    lines = [f"FACT {f['id']}: {f.get('field', '')} = {f.get('text', f.get('value', ''))}" for f in data.get("facts", [])]
    lines += [f"NOT CLAIMED (never state this): {x}" for x in data.get("not_claimed", [])]
    return lines


def _client(c: dict, timeout: float) -> httpx.Client:
    return httpx.Client(base_url=c["base"], headers={"X-Api-Key": c["key"]}, timeout=timeout)


def seed(data: dict | None = None, client: httpx.Client | None = None) -> dict:
    """Add + cognify the synthetic facts once (POST /api/v1/remember). Never call on the run path."""
    c = _cfg()
    data = data or load_facts()
    cl = client or _client(c, 120)
    # multipart/form-data; a None filename makes each part a plain form field.
    parts = [("datasetName", (None, c["dataset"]))] + [("raw_data", (None, line)) for line in fact_lines(data)]
    r = cl.post("/api/v1/remember", files=parts)
    r.raise_for_status()
    return {"status": r.status_code, "dataset": c["dataset"], "entries": len(parts) - 1}


def candidate_ids(question: str, client: httpx.Client | None = None, timeout: float = TIMEOUT_S) -> list[str]:
    """Fact IDs Cognee thinks are relevant. Raises on any transport or HTTP error."""
    c = _cfg()
    cl = client or _client(c, timeout)
    r = cl.post("/api/v1/search", json={"query": question, "search_type": "CHUNKS", "datasets": [c["dataset"]]})
    r.raise_for_status()
    # The search response shape is not documented, so read IDs from the raw body.
    return list(dict.fromkeys(_ID.findall(r.text)))


def find_evidence(question: str, facts: list[dict], client: httpx.Client | None = None,
                  timeout: float = TIMEOUT_S) -> tuple[list[dict], dict]:
    """Return (facts to offer, sanitized log). Falls back to all `facts` on anything but a hit.

    Retrieval is not entailment: the caller still checks the fact supports the exact answer
    and uses ask_user or leaves the field blank otherwise.
    """
    t0 = time.monotonic()
    log: dict[str, Any] = {"status": "disabled"}
    if not enabled():
        return facts, log
    try:
        ids = set(candidate_ids(question, client, timeout))
        matches = [f for f in facts if f.get("id") in ids]
        log = {"status": "hit" if matches else "miss", "ids": [f["id"] for f in matches]}
    except httpx.TimeoutException:
        matches, log = [], {"status": "timeout"}
    except httpx.HTTPStatusError as exc:
        matches, log = [], {"status": "error", "http": exc.response.status_code}
    except httpx.HTTPError as exc:
        matches, log = [], {"status": "error", "kind": type(exc).__name__}
    log["ms"] = round((time.monotonic() - t0) * 1000)
    return (matches or facts), log


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from hai_client import load_dotenv

    load_dotenv()
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "seed":
        print(json.dumps(seed()))
    elif cmd == "search":
        os.environ.setdefault("COGNEE_ENABLED", "1")
        facts = load_facts()["facts"]
        _, log = find_evidence(" ".join(sys.argv[2:]) or "What is the candidate's email?", facts, timeout=10)
        print(json.dumps(log))
    else:
        print(__doc__)
