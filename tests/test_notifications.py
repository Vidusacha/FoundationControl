import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from src.notifications import NotificationManager

@pytest.fixture
def notif_dir(tmp_path):
    d = tmp_path / "notifications"
    d.mkdir()
    return d

def test_notify_critical(notif_dir):
    manager = NotificationManager(notif_dir)
    run_id = "test_run_123"
    error_msg = "Something went wrong"
    context = {"step": 5, "user": "admin"}
    
    manager.notify_critical(run_id, error_msg, context)
    
    # Check if file exists
    files = list(notif_dir.glob("CRITICAL_*.txt"))
    assert len(files) == 1
    
    content = files[0].read_text(encoding="utf-8")
    assert run_id in content
    assert error_msg in content
    assert '"step": 5' in content

def test_notify_info(notif_dir):
    manager = NotificationManager(notif_dir)
    message = "Informational message"
    
    manager.notify_info(message)
    
    files = list(notif_dir.glob("INFO_*.txt"))
    assert len(files) == 1
    
    content = files[0].read_text(encoding="utf-8")
    assert message in content
