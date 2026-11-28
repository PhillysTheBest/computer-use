"""One retry of the verifier session on a transient H failure (never after a cancel or a setup error).

Ported from closed PR #42 (superseded by #43 for the provenance part). Kept in its own file so it
does not collide with tests appended to test_verifier.py.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import verifier  # noqa: E402
from test_verifier import _run_verifier  # noqa: E402


def test_one_retry_after_a_transient_verifier_failure(monkeypatch):
    observed = verifier.VerifierResult(reference="VA-DEMO08", fields=[{"field": "Full name", "value": "Demo"}])
    calls = []

    def flaky(should_stop=None):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("Verifier session did not finish successfully")
        return observed, "verifier-2", "https://share/verifier-2"
    fake = _run_verifier(monkeypatch, flaky, submission_ref="VA-DEMO08")
    assert len(calls) == 2
    assert [t for t, _ in fake.events] == ["status", "receipt", "status"]
    assert fake.events[1][1]["receipt"]["verifier_session"] == "verifier-2"


def test_two_failures_report_an_error_not_a_receipt(monkeypatch):
    calls = []

    def always(should_stop=None):
        calls.append(1)
        raise RuntimeError("Verifier session did not finish successfully")
    fake = _run_verifier(monkeypatch, always)
    assert len(calls) == 1 + verifier.RETRIES
    assert [t for t, _ in fake.events] == ["status", "error", "status"]
    assert fake.events[-1][1]["state"] == "failed"


@pytest.mark.parametrize("exc", [RuntimeError("x"), KeyError("PUBLIC_BASE_URL")])
def test_no_retry_after_cancel_or_on_a_setup_error(monkeypatch, exc):
    calls = []

    def observe(should_stop=None):
        calls.append(1)
        raise exc
    monkeypatch.setattr(verifier, "observe", observe)
    cancelled = isinstance(exc, RuntimeError)  # transient, but the run was already cancelled
    with pytest.raises(type(exc)):
        verifier.observe_with_retry(lambda: cancelled)
    assert len(calls) == 1


def test_rate_limit_and_server_errors_are_retried_but_bad_key_is_not():
    from hai_agents.core.api_error import ApiError
    assert verifier._transient(ApiError(status_code=429))
    assert verifier._transient(ApiError(status_code=503))
    assert not verifier._transient(ApiError(status_code=401))
    assert not verifier._transient(KeyError("PUBLIC_BASE_URL"))
