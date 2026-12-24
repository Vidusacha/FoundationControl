import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta
import time

from src.monitor_health import HealthMonitor
from src.monitor import Monitor

@pytest.fixture
def mock_config():
    return {
        "logging": {"log_dir": "data/logs"},
        "sheets": {"enabled": True},
        "scheduler": {"log_dir": "logs"}
    }

@pytest.fixture
def mock_sheets():
    with patch("src.monitor_health.SheetsPublisher") as mock:
        yield mock

@pytest.fixture
def mock_monitor():
    with patch("src.monitor_health.Monitor") as mock:
        yield mock

def test_check_google_connectivity_success(mock_config, mock_sheets):
    monitor = HealthMonitor(mock_config)
    # Mocking the service calls to return success
    monitor.sheets.service.return_value = MagicMock()
    monitor.sheets.drive_service.return_value = MagicMock()
    
    results = monitor.check_google_connectivity()
    assert results["sheets"] is True
    assert results["drive"] is True

def test_check_google_connectivity_failure(mock_config, mock_sheets):
    monitor = HealthMonitor(mock_config)
    monitor.sheets.service.side_effect = Exception("Connection failed")
    monitor.sheets.drive_service.side_effect = Exception("Connection failed")
    
    results = monitor.check_google_connectivity()
    assert results["sheets"] is False
    assert results["drive"] is False

def test_audit_logs(mock_config, mock_sheets):
    monitor = HealthMonitor(mock_config)
    log_dir = Path("data/logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / "test_error.log"
    log_file.write_text("ERROR: Something went wrong\nWARNING: Watch out")
    
    # We need to mock Monitor.detect_error_patterns because we don't want to 
    # rely on actual file reading logic which might be complex to setup in test
    with patch.object(Monitor, "detect_error_patterns") as mock_detect:
        mock_detect.return_value = {"error_pattern": 1}
        
        findings = monitor.audit_logs()
        
        assert log_file.name in findings
        assert findings[log_file.name]["error_pattern"] == 1
        mock_detect.assert_called_once()

    # Cleanup
    log_file.unlink()

def test_check_data_influx(mock_config, mock_sheets):
    monitor = HealthMonitor(mock_config)
    
    # Mocking directories
    runs_dir = Path("data/runs")
    runs_dir.mkdir(parents=True, exist_ok=True)
    
    # Create a dummy run directory with recent mtime
    recent_run = runs_dir / "recent_run"
    recent_run.mkdir(exist_ok=True)
    
    # Mocking the modification time to be very recent
    import os
    now = datetime.now()
    os.utime(recent_run, (now.timestamp(), now.timestamp()))
    
    # Create a dummy excel file
    excel_file = Path("data/progress.xlsx")
    excel_file.touch()
    os.utime(excel_file, (now.timestamp(), now.timestamp()))
    
    results = monitor.check_data_influx()
    
    assert results["recent_runs"] is True
    assert results["excel_updated"] is True
    assert results["last_activity"] is not None

    # Cleanup
    import shutil
    shutil.rmtree(runs_dir)
    excel_file.unlink()

def test_check_all_healthy(mock_config, mock_sheets, mock_monitor):
    monitor = HealthMonitor(mock_config)
    
    # Setup mocks for successful checks
    monitor.sheets.service.return_value = MagicMock()
    monitor.sheets.drive_service.return_value = MagicMock()
    
    with patch.object(Monitor, "detect_error_patterns", return_value={}):
        with patch.object(HealthMonitor, "check_google_connectivity", return_value={"sheets": True, "drive": True}):
             # We don't want to actually run the real check_data_influx as it touches filesystem
             with patch.object(HealthMonitor, "check_data_influx", return_value={"recent_runs": True, "excel_updated": True, "last_activity": "now"}):
                results = monitor.check_all()
                assert results["status"] == "healthy"

def test_check_all_unhealthy_connectivity(mock_config, mock_sheets, mock_monitor):
    monitor = HealthMonitor(mock_config)
    
    with patch.object(HealthMonitor, "check_google_connectivity", return_value={"sheets": False, "drive": True}):
        with patch.object(HealthMonitor, "audit_logs", return_value={}):
             with patch.object(HealthMonitor, "check_data_influx", return_value={}):
                results = monitor.check_all()
                assert results["status"] == "unhealthy"

def test_check_all_unhealthy_logs(mock_config, mock_sheets, mock_monitor):
    monitor = HealthMonitor(mock_config)
    
    with patch.object(HealthMonitor, "check_google_connectivity", return_value={"sheets": True, "drive": True}):
        # Simulate many errors
        with patch.object(HealthMonitor, "audit_logs", return_value={"file1.log": {"err": 10}}):
             with patch.object(HealthMonitor, "check_data_influx", return_value={}):
                results = monitor.check_all()
                assert results["status"] == "unhealthy"
