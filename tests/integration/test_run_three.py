from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import run_three


@pytest.mark.parametrize("remote_status", ["interrupted", "running"])
def test_cancel_requires_remote_interruption(monkeypatch, remote_status):
    @contextmanager
    def mock_run(client, scenario, timeout):
        yield iter([
            {"type": "status", "state": "running", "session_id": "test-session"},
            {"type": "narration", "step": 0},
            {"type": "status", "state": "cancelled"},
        ])

    sessions = Mock()
    sessions.get_session_status.side_effect = [
        SimpleNamespace(status="running", steps=0),
        SimpleNamespace(status=remote_status, steps=1),
    ]
    post = Mock()
    monkeypatch.setattr(run_three, "run", mock_run)
    monkeypatch.setattr(run_three, "post", post)
    monkeypatch.setattr(run_three, "time", SimpleNamespace(monotonic=Mock(side_effect=[0, 16])))
    if remote_status == "interrupted":
        run_three.cancel_run(None, 15, sessions)
        sessions.cancel_session.assert_not_called()
    else:
        with pytest.raises(AssertionError, match="remained running"):
            run_three.cancel_run(None, 15, sessions)
        sessions.cancel_session.assert_called_once_with("test-session")
    post.assert_called_once_with(None, "cancel")
