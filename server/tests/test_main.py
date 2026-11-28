"""The dashboard only works if the real app serves its assets with browser-safe types."""
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main  # noqa: E402

WEB = Path(__file__).resolve().parents[2] / "web"
client = TestClient(main.app)


def _assets() -> list[str]:
    refs = re.findall(r'(?:href|src)="(/web/[^"]+)"', (WEB / "index.html").read_text(encoding="utf-8"))
    return sorted(set(refs) | {f"/web/{p.name}" for p in WEB.glob("*.mjs")})


@pytest.mark.parametrize("path", _assets())
def test_dashboard_asset_is_served(path):
    response = client.get(path)
    assert response.status_code == 200
    expected = "text/css" if path.endswith(".css") else "text/javascript"
    assert response.headers["content-type"].startswith(expected)


def test_pages_are_still_served():
    for path in ("/", "/form/index.html"):
        assert client.get(path).status_code == 200
