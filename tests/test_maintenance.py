import pytest
from pathlib import Path
import shutil
import zipfile
import time
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from src.maintenance.log_rotator import rotate_logs, archive_runs
from src.maintenance.audit_tool import run_dependency_check, run_health_audit

@pytest.fixture
def temp_dirs(tmp_path):
    log_dir = tmp_path / "logs"
    run_dir = tmp_path / "runs"
    archive_log_dir = tmp_path / "archive_logs"
    archive_run_dir = tmp_path / "archive_runs"
    
    log_dir.mkdir()
    run_dir.mkdir()
    archive_log_dir.mkdir()
    archive_run_dir.mkdir()
    
    return log_dir, run_dir, archive_log_dir, archive_run_dir

def test_rotate_logs(temp_dirs):
    log_dir, run_dir, archive_log_dir, archive_run_dir = temp_dirs
    
    # Create an old log file
    old_log = log_dir / "old.log"
    old_log.write_text("old content")
    # Set mtime to 10 days ago
    old_time = datetime.now() - timedelta(days=10)
    import os
    os.utime(old_log, (old_time.timestamp(), old_time.timestamp()))
    
    # Create a new log file
    new_log = log_dir / "new.log"
    new_log.write_text("new content")
    
    count = rotate_logs(log_dir, archive_log_dir, 7)
    
    assert count == 1
    assert not old_log.exists()
    assert new_log.exists()
    assert len(list(archive_log_dir.glob("*.zip"))) == 1

def test_archive_runs(temp_dirs):
    log_dir, run_dir, archive_log_dir, archive_run_dir = temp_dirs
    
    # Create an old run directory
    old_run = run_dir / "old_run"
    old_run.mkdir()
    (old_run / "data.txt").write_text("run data")
    
    old_time = datetime.now() - timedelta(days=10)
    import os
    os.utime(old_run, (old_time.timestamp(), old_time.timestamp()))
    
    # Create a new run directory
    new_run = run_dir / "new_run"
    new_run.mkdir()
    
    count = archive_runs(run_dir, archive_run_dir, 7)
    
    assert count == 1
    assert not old_run.exists()
    assert new_run.exists()
    assert len(list(archive_run_dir.glob("*.zip"))) == 1

@patch("src.maintenance.audit_tool.subprocess.run")
def test_run_dependency_check_success(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stderr="")
    assert run_dependency_check() is True

@patch("src.maintenance.audit_tool.subprocess.run")
def test_run_dependency_check_failure(mock_run):
    mock_run.return_value = MagicMock(returncode=1, stderr="error")
    assert run_dependency_check() is False

@patch("src.maintenance.audit_tool.HealthMonitor")
@patch("src.maintenance.audit_tool.load_config")
def test_run_health_audit(mock_load_config, mock_health_monitor):
    mock_monitor_instance = mock_health_monitor.return_value
    mock_monitor_instance.check_all.return_value = {
        "status": "healthy",
        "timestamp": "2026-12-24 12:00:00",
        "connectivity": {"sheets": True, "drive": True},
        "log_audit": {},
        "data_influx": {"recent_runs": True, "excel_updated": True, "last_activity": "now"}
    }
    
    result = run_health_audit()
    
    assert result["status"] == "healthy"
    assert result["timestamp"] == "2026-12-24 12:00:00"
    mock_monitor_instance.check_all.assert_called_once()
