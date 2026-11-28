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
    assert "[add a measurable result]" not in cv  # placeholders live in xyz_gaps, not the CV
    assert "(Rivera, 2026, l.6)" in cv and "## References (Harvard)" in cv
    assert "Rivera, A. (2026) *Curriculum vitae*, lines" in cv
    assert out["xyz_gaps"] and out["xyz_gaps"][0].startswith("f4")
    assert out["trace"]["f4"] == "cv:line 6"


def test_stacked_cv_orders_bullets_by_job_and_bolds_matches(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    facts = tailor.load_facts()
    out = tailor.tailor(facts, {"title": "Data Engineer", "company": "Acme", "keywords": ["SQL", "Rust"]}, year=2026)
    cv = out["cv_markdown"]
    bullets = [ln for ln in cv.splitlines() if ln.startswith("- ") and "ExampleCo" not in ln][:3]
    assert "**SQL**" in bullets[0] and "report" in bullets[0]  # the SQL bullet leads
    assert "as measured by" in bullets[0] and "by adding" in bullets[0]  # XYZ shape kept
    for section in ("## Profile", "## Experience", "## Projects", "## Education", "## Skills", "## References (Harvard)"):
        assert section in cv
    assert "rust" not in cv.lower() and "kubernetes" not in cv.lower()
    assert out["unproven_keywords"] == ["Rust"] and out["xyz_gaps"] == []


def test_every_number_in_the_stacked_cv_comes_from_the_facts():
    facts = tailor.load_facts()
    out = tailor.tailor(facts, {"title": "Backend", "company": "Acme", "keywords": ["Python"]}, use_llm=False, year=2026)
    assert tailor._invented_numbers(out["cv_markdown"] + out["cover_letter"], facts, 2026) == []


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


def test_llm_draft_with_invented_metrics_is_discarded(monkeypatch):
    # XYZ bullets invite numbers; the CV has none, so a new number is an invented claim.
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "complete", lambda prompt, **k:
                        "- Led a team of 5 and cut API latency by 40% using Python, SQL. (Rivera, 2026, cv:line 6) [f4]")
    out = tailor.tailor(FACTS, JOB, year=2026)
    assert out["used_llm"] is False and "40%" not in out["cv_markdown"] + out["cover_letter"]
    assert tailor._invented_numbers("cv:line 6 [f4] 2026 07700 900123", FACTS, 2026) == []


def test_job_title_naming_a_banned_skill_is_not_a_claim(monkeypatch):
    job = {**JOB, "title": "Kubernetes Platform Engineer"}
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "complete", lambda prompt, **k:
                        "I am applying for the Kubernetes Platform Engineer role with Python [f6] (Rivera, 2026, cv:line 10).")
    out = tailor.tailor(FACTS, job, year=2026)
    assert out["used_llm"] is True  # used to be discarded whenever the title held a banned term
    assert tailor._violates("Expert in Kubernetes. Kubernetes Platform Engineer role", FACTS, ["Kubernetes"], job)  # a real claim is still caught


def test_empty_candidate_name_does_not_crash(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    out = tailor.tailor({**FACTS, "candidate": ""}, JOB, year=2026)
    assert "## References (Harvard)" in out["cv_markdown"]
