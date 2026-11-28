import json
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from jsonschema import validate

SERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER))
import verifier


def test_receipt_endpoint(monkeypatch):
    app = FastAPI()
    app.include_router(verifier.router)
    client = TestClient(app)
    monkeypatch.setattr(verifier, "_latest", None)
    assert client.get("/api/receipt").status_code == 404
    result = verifier.VerifierResult(reference="VA-DEMO01", fields=[
        {"field": "Full name", "value": "Demo"},
        {"field": "Email", "value": "changed"},
        {"field": "Cover note (optional)", "value": "Left blank"},
    ])
    records = [dict(field=f, value=v, source=s) for f, v, s in [
        ("full_name", "Demo", "f1"), ("email", "original", "user"),
        ("cover_note", "", "blank"), ("phone", "", "blank")]]
    receipt = verifier.build_receipt("demo", records, result, "verifier", "replay", "filler", "fill-url")
    monkeypatch.setattr(verifier, "_latest", receipt)
    body = client.get("/api/receipt").json()
    validate(body, json.loads((SERVER.parent / "contracts/schemas/receipt.schema.json").read_text()))
    assert [row["checked"] for row in body["fields"]] == [True, False, True, False]
    assert body["fields"][1]["seen_value"] == "changed"
    assert body["counts"] == {"from_cv": 1, "from_user": 1, "blank": 2}
