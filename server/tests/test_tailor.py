import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import llm
import tailor

FACTS = json.loads((Path(__file__).resolve().parents[2] / "contracts/facts.json").read_text(encoding="utf-8-sig"))
JOB = {"title": "Backend Engineer", "company": "Acme Ltd", "keywords": ["Python", "SQL", "Kubernetes", "Rust"]}


def test_unproven_keywords_are_never_written(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    out = tailor.tailor(FACTS, JOB, year=2026)
    assert out["matched_keywords"] == ["Python", "SQL"]
    assert out["unproven_keywords"] == ["Kubernetes", "Rust"]
    text = (out["cv_markdown"] + out["cover_letter"]).lower()
    for banned in ("kubernetes", "rust", "right to work in the uk"):
        assert banned not in text
    assert out["used_llm"] is False


def test_cv_has_xyz_bullet_harvard_refs_and_fact_ids(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    out = tailor.tailor(FACTS, JOB, year=2026)
    cv = out["cv_markdown"]
    assert "Accomplished:" in cv and "as measured by [add a measurable result]" in cv
    assert "(Rivera, 2026, cv:line 6" in cv and "[f4" in cv
    assert "## References (Harvard)" in cv and "Rivera, A. (2026) *Curriculum vitae*, cv:line 6." in cv
    assert out["xyz_gaps"] and out["xyz_gaps"][0].startswith("f4")


def test_keyword_in_not_claimed_is_unproven_even_if_in_cv_text():
    facts = {**FACTS, "not_claimed": FACTS["not_claimed"] + ["Python"]}
    matched, unproven = tailor.match_keywords(facts, ["Python"])
    assert matched == {} and unproven == ["Python"]


def test_llm_draft_with_banned_term_is_discarded(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "complete", lambda prompt, **k: "Expert in Kubernetes and Python")
    out = tailor.tailor(FACTS, JOB, year=2026)
    assert "Kubernetes" not in out["cv_markdown"] and out["used_llm"] is False


def test_clean_llm_draft_is_used(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "complete", lambda prompt, **k: "Python intern [f4] (Rivera, 2026, cv:line 6)")
    out = tailor.tailor(FACTS, JOB, year=2026)
    assert out["used_llm"] is True and out["cv_markdown"].startswith("Python intern")


def test_llm_error_falls_back(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: True)

    def boom(prompt, **k):
        raise RuntimeError("api down")

    monkeypatch.setattr(llm, "complete", boom)
    out = tailor.tailor(FACTS, JOB, year=2026)
    assert out["used_llm"] is False and "## Experience" in out["cv_markdown"]


def test_complete_without_key_raises(monkeypatch):
    for v in ("XAI_API_KEY", "GROQ_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(llm, "_load_env", lambda: None)
    try:
        llm.complete("hi")
        assert False, "expected LLMUnavailable"
    except llm.LLMUnavailable:
        pass
