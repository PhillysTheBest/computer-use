"""Cognee adapter: off by default, hints only, and every failure falls back to local facts."""
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import memory  # noqa: E402

FACTS = memory.load_facts()["facts"]


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "1")
    monkeypatch.setenv("COGNEE_API_KEY", "ck-secret")
    monkeypatch.setenv("COGNEE_BASE_URL", "https://tenant.example.test")


def client(handler):
    return httpx.Client(base_url="https://tenant.example.test", transport=httpx.MockTransport(handler))


def test_disabled_by_default(monkeypatch):
    monkeypatch.delenv("COGNEE_ENABLED", raising=False)
    facts, log = memory.find_evidence("email?", FACTS, client=client(lambda r: pytest.fail("no call when disabled")))
    assert facts == FACTS and log == {"status": "disabled"}


def test_enabled_without_base_url_stays_off(on, monkeypatch):
    monkeypatch.delenv("COGNEE_BASE_URL")
    assert not memory.enabled()


def test_hit_maps_to_local_facts_and_drops_unknown_ids(on):
    seen = {}

    def handler(req):
        seen["body"] = req.content
        return httpx.Response(200, json=[{"text": "FACT f2: email = x"}, {"text": "FACT f99: invented"}])

    facts, log = memory.find_evidence("What is your email?", FACTS, client=client(handler))
    assert [f["id"] for f in facts] == ["f2"]
    assert facts[0] is FACTS[1]  # local value, never the remote text
    assert log["status"] == "hit" and log["ids"] == ["f2"]
    assert b"What is your email?" in seen["body"]


def test_only_unknown_ids_is_a_miss_and_falls_back(on):
    facts, log = memory.find_evidence("q", FACTS, client=client(lambda r: httpx.Response(200, text="FACT f99")))
    assert facts == FACTS and log["status"] == "miss"


@pytest.mark.parametrize("code", [401, 429, 500])
def test_http_errors_fall_back(on, code):
    facts, log = memory.find_evidence("q", FACTS, client=client(lambda r: httpx.Response(code)))
    assert facts == FACTS and log["status"] == "error" and log["http"] == code


def test_timeout_falls_back(on):
    def handler(req):
        raise httpx.ReadTimeout("slow", request=req)

    facts, log = memory.find_evidence("q", FACTS, client=client(handler))
    assert facts == FACTS and log["status"] == "timeout"


def test_outage_falls_back(on):
    def handler(req):
        raise httpx.ConnectError("down", request=req)

    facts, log = memory.find_evidence("q", FACTS, client=client(handler))
    assert facts == FACTS and log["status"] == "error"


def test_log_never_holds_key_or_answers(on):
    _, log = memory.find_evidence("q", FACTS, client=client(lambda r: httpx.Response(200, text="FACT f1")))
    assert "ck-secret" not in str(log) and set(log) <= {"status", "ids", "ms", "http", "kind"}


def test_seed_sends_ids_and_negative_restrictions(on):
    sent = {}

    def handler(req):
        sent["path"], sent["body"] = req.url.path, req.content.decode()
        return httpx.Response(200, json={})

    out = memory.seed(client=client(handler))
    assert sent["path"] == "/api/v1/remember"
    assert "FACT f1:" in sent["body"] and "NOT CLAIMED (never state this): Kubernetes" in sent["body"]
    data = memory.load_facts()
    assert out["entries"] == len(data["facts"]) + len(data["not_claimed"])
