"""Page-state fingerprint (contracts/api.md, "Fingerprint").

sha256(url + "\\n" + sorted "name=value" lines joined by "\\n"), hex, prefixed "sha256:".
`url` is the path only, so the tunnel host never changes the fingerprint.
"""

import hashlib
from typing import Mapping
from urllib.parse import urlsplit


def url_path(url: str) -> str:
    """Return only the path part of `url` ("https://x/form/review.html?a=1" -> "/form/review.html")."""
    return urlsplit(url or "").path or (url or "")


def fingerprint(url: str, fields: Mapping[str, object]) -> str:
    lines = sorted(f"{name}={'' if value is None else value}" for name, value in (fields or {}).items())
    payload = url_path(url) + "\n" + "\n".join(lines)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()
