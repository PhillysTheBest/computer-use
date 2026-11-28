import pytest


@pytest.fixture(autouse=True)
def _fake_cv_in_tests(monkeypatch):
    """Tests always use the fake CV, even when a local .env points FACTS_PATH at a real one."""
    monkeypatch.setenv("FACTS_PATH", "")
