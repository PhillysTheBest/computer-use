"""Keep tests independent of the developer's own saved CV and facts (both live outside git)."""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["FACTS_FILE"] = ""  # before any test module loads facts at import time


@pytest.fixture(autouse=True)
def _no_user_data(tmp_path, monkeypatch):
    import cvstore

    monkeypatch.setattr(cvstore, "CV_DIR", tmp_path / "user-cv")
    monkeypatch.setenv("FACTS_FILE", "")
