import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import events
import filler
import llm

JOB = {"title": "Software Developer", "company": "BASF", "keywords": ["Python", "Azure", "SQL"]}


def _tailored(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    run = filler.FillerRun(client_factory=lambda: None)
    return run._prepare_real("https://example.test/job", JOB, filler.load_facts())


def test_prepare_real_emits_job_and_tailored_and_never_claims(monkeypatch):
    seen = []
    monkeypatch.setattr(events, "emit", lambda type, **f: seen.append((type, f)))
    out = _tailored(monkeypatch)
    kinds = [t for t, _ in seen]
    assert "job" in kinds and "tailored" in kinds
    assert out["unproven_keywords"] == ["Azure"] and "Azure" not in out["cv_markdown"]


def test_real_task_contains_docs_and_stop_rules(monkeypatch):
    monkeypatch.setattr(events, "emit", lambda *a, **k: None)
    t = _tailored(monkeypatch)
    task = filler.build_task_real("https://example.test/job", filler.load_facts(), t, JOB)
    assert "TAILORED CV" in task and "COVER LETTER" in task and "Azure" in task.split("NOT CLAIMED")[1].split("TAILORED")[0]
    assert "request_approval" in task


def test_real_instructions_never_submit_and_never_touch_passwords():
    ins = " ".join(filler.REAL_INSTRUCTIONS.split())
    assert "Never click the final Submit" in ins
    assert "NEVER type, read or guess an email or password yourself" in ins and "fill_secret_at" in ins


def test_default_agent_unchanged():
    assert filler.build_agent("https://example.test/form/index.html").instructions == filler.INSTRUCTIONS
    assert filler.build_agent("https://example.test/job", real=True).instructions == filler.REAL_INSTRUCTIONS


def test_run_flag_and_no_verifier_for_real(monkeypatch):
    started = []
    monkeypatch.setattr(filler, "_start_verifier", lambda url: started.append(url) or True)
    monkeypatch.setattr(events, "emit", lambda *a, **k: None)
    monkeypatch.setitem(events.STATE, "approved", True)
    run = filler.FillerRun(client_factory=lambda: None)
    run._real = True
    run._finish("completed", None, "https://example.test/job")
    assert started == []
    run._real = False
    run._finish("completed", None, "https://example.test/form/index.html")
    assert started == ["https://example.test/form/index.html"]


def test_account_question_gets_a_long_timeout(monkeypatch):
    import gate

    seen = {}
    monkeypatch.setattr(gate, "_wait", lambda ev, t: seen.setdefault("t", t))
    monkeypatch.setattr(gate, "emit", lambda *a, **k: None)
    gate.reset()
    gate.ask_user_impl("Account", "Sign in?")
    assert seen["t"] == gate.ACCOUNT_TIMEOUT_S


def test_vault_is_bound_only_when_configured(monkeypatch):
    monkeypatch.delenv("HAI_VAULT_ID", raising=False)
    assert filler.browser_env("https://example.test/").vault_id is None
    monkeypatch.setenv("HAI_VAULT_ID", "vault-123")
    assert filler.browser_env("https://example.test/").vault_id == "vault-123"


def test_facts_path_env_overrides_default(monkeypatch, tmp_path):
    f = tmp_path / "mine.json"
    f.write_text('{"candidate": "Test Person", "facts": [], "not_claimed": []}', encoding="utf-8")
    monkeypatch.setenv("FACTS_FILE", str(f))
    assert filler.load_facts()["candidate"] == "Test Person"
    monkeypatch.delenv("FACTS_FILE")
    assert filler.load_facts()["candidate"] == "Alex Rivera"


def test_harvard_uses_explicit_surname():
    import tailor

    facts = {"candidate": "Anthony Tan Yen Kun", "surname": "Tan", "facts": [], "not_claimed": []}
    assert tailor._surname(facts) == "Tan"


def test_real_form_ask_user_does_not_block_and_is_listed(monkeypatch):
    import gate

    seen = []
    monkeypatch.setattr(gate, "emit", lambda type, **f: seen.append((type, f)))
    monkeypatch.setitem(events.STATE, "job_url", "https://example.test/careers/job/1")
    out = gate.ask_user_impl("Right to work", "Do you have the right to work?")
    assert out == {"answer": ""}
    kind, f = seen[0]
    assert kind == "field" and f["field"] == "Right to work" and f["status"] == "blank" and "right to work" in f["question"]
    assert not any(k == "question" for k, _ in seen)


def test_real_instructions_forbid_self_ticked_agreements():
    # live Marshall Wace run: the agent ticked "I agree" (privacy/non-disclosure) with no ask_user
    text = filler.REAL_INSTRUCTIONS.lower()
    assert "agreement" in text and "consent" in text and "call ask_user" in text
