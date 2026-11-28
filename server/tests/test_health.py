"""GET /health reports whether HAI_API_KEY is set, and never echoes the key."""
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import health  # noqa: E402

app = FastAPI()
app.include_router(health.router)
client = TestClient(app)


def test_health_key_set(monkeypatch):
    monkeypatch.setenv("HAI_API_KEY", "sk-secret-value")
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True, "hai_api_key_set": True}
    assert "sk-secret-value" not in response.text


@pytest.mark.parametrize("value", [None, "", "   "])
def test_health_key_missing_or_blank(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("HAI_API_KEY", raising=False)
    else:
        monkeypatch.setenv("HAI_API_KEY", value)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True, "hai_api_key_set": False}
