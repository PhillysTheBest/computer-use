import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import llm
import scorer
from fastapi import FastAPI
from fastapi.testclient import TestClient

FACTS = json.loads((Path(__file__).resolve().parents[2] / "contracts/facts.json").read_text(encoding="utf-8-sig"))
JOB = {"title": "Backend Engineer", "company": "Acme", "keywords": ["Python", "SQL", "Kubernetes", "Rust"],
       "requirements": ["Strong Python and SQL", "Kubernetes in production"]}


def _score(job=JOB, **kw):
    return scorer.score(FACTS, job, use_llm=False, **kw)


def test_proven_missing_and_not_claimed_states():
    states = {r["keyword"]: r["state"] for r in _score()["heatmap"]}
    assert states == {"Python": "proven", "SQL": "proven", "Kubernetes": "not_claimed", "Rust": "missing"}


def test_proven_rows_cite_fact_ids_and_unproven_have_none():
    rows = {r["keyword"]: r for r in _score()["heatmap"]}
    assert rows["Python"]["fact_ids"] == ["f6"] and rows["Kubernetes"]["fact_ids"] == []


def test_score_is_between_zero_and_hundred_and_orders_with_fit():
    good = _score({**JOB, "keywords": ["Python", "SQL"], "requirements": ["Python and SQL"]})
    bad = _score({**JOB, "keywords": ["Rust", "Go"], "requirements": ["Rust and Go"]})
    assert 0 <= bad["overall"] < good["overall"] <= 100


def test_requirement_coverage_is_per_requirement():
    reqs = {r["requirement"]: r["strength"] for r in _score()["requirements"]}
    assert reqs["Strong Python and SQL"] == 1.0 and reqs["Kubernetes in production"] == 0.0


def test_weaknesses_list_gaps_and_never_tell_user_to_claim_blocked_skill():
    w = _score()["weaknesses"]
    subjects = {x["subject"] for x in w}
    assert {"Kubernetes", "Rust"} <= subjects
    kube = next(x for x in w if x["subject"] == "Kubernetes" and x["kind"] == "not_claimed")
    assert "unless it is now true" in kube["advice"]
    assert any(x["kind"] == "evidence" for x in w)  # the CV role has no measurable result


def test_empty_job_scores_zero_without_crashing():
    assert _score({"keywords": [], "requirements": []})["overall"] == 0


def test_llm_advice_with_blocked_term_is_discarded(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "complete", lambda *a, **k: "Say you have Right to work in the UK\n" * 20)
    out = scorer.score(FACTS, {"keywords": ["Rust"]}, use_llm=True)
    assert out["used_llm"] is False
    assert all("Right to work" not in w["advice"] for w in out["weaknesses"])


def _client():
    app = FastAPI()
    app.include_router(scorer.router)
    return TestClient(app)


def test_api_score_and_rewrite(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    c = _client()
    r = c.post("/api/score", json={"job": JOB})
    assert r.status_code == 200 and r.json()["job"]["company"] == "Acme" and r.json()["heatmap"]
    rw = c.post("/api/rewrite", json={"job": JOB}).json()
    assert "kubernetes" not in (rw["cv_markdown"] + rw["cover_letter"]).lower()


def test_api_score_without_job_is_404_and_empty_job_400(monkeypatch):
    import jobreader
    monkeypatch.setattr(jobreader, "_latest", None)
    c = _client()
    assert c.post("/api/score", json={}).status_code == 404
    assert c.post("/api/score", json={"job": {"title": "x"}}).status_code == 400


def test_llm_strips_qwen_think_block():
    assert llm._strip_think("<think>\nplanning\n</think>\nHello") == "Hello"


def test_blocked_skill_advice_is_never_written_by_the_llm(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: True)
    seen = {}
    monkeypatch.setattr(llm, "complete", lambda prompt, **k: seen.setdefault("p", prompt) and "Only if true: add a result")
    out = scorer.score(FACTS, {"keywords": ["Kubernetes", "Rust"]}, use_llm=True)
    assert "Kubernetes (" not in seen["p"] and "Rust (keyword)" in seen["p"]
    kube = next(w for w in out["weaknesses"] if w["subject"] == "Kubernetes")
    assert "unless it is now true" in kube["advice"]
