import pytest
import time
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.cleanup import run_cleanup
from src.resource_manager import ResourceManager
from src.anomaly_orchestrator import ActionOrchestrator

@pytest.fixture
def config(tmp_path):
    # Create an old file in logs
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    old_log = log_dir / "old.log"
    old_log.write_text("old log")
    import os
    from datetime import datetime, timedelta
    past_time = datetime.now() - timedelta(days=10)
    os.utime(old_log, (past_time.timestamp(), past_time.timestamp()))

    # Create an old file in temp
    temp_dir = tmp_path / "temp"
    temp_dir.mkdir()
    old_temp = temp_dir / "old.tmp"
    old_temp.write_text("old temp")
    os.utime(old_temp, (past_time.timestamp(), past_time.timestamp()))

    return {
        "hardening": {
            "cleanup": {
                "retention_days": 5,
            }
        },
        "logging": {
            "dir": str(log_dir)
        },
        "cleanup": {
            "temp_dir": str(temp_dir)
        },
        "remediation": {
            "cooldown_seconds": 1,
            "anomaly_score_thresholds": {
                "error_rate": 2.0,
                "disk_usage": 2.0,
                "log_size": 2.0
            }
        }
    }

def test_granular_cleanup_logs(config, tmp_path):
    # Create a new file in temp to ensure it's NOT deleted
    temp_dir = Path(config["cleanup"]["temp_dir"])
    (temp_dir / "new.tmp").write_text("new")
    
    # Only clean logs
    deleted = run_cleanup(config, target_type='logs')
    
    assert deleted >= 1
    # Check that temp file still exists
    assert (temp_dir / "new.tmp").exists()

def test_granular_cleanup_tmp(config, tmp_path):
    # Create a new file in logs to ensure it's NOT deleted
    log_dir = Path(config["logging"]["dir"])
    (log_dir / "new.log").write_text("new")
    
    # Only clean tmp
    deleted = run_cleanup(config, target_type='tmp')
    
    assert deleted >= 1
    # Check that log file still exists
    assert (log_dir / "new.log").exists()

def test_resource_manager_scoring(config):
    orchestrator = MagicMock()
    rm = ResourceManager(orchestrator, config)
    
    # First anomaly, score 1.0 (threshold is 2.0)
    anomalies = [{"metric": "error_rate", "description": "test error", "score": 1.0}]
    actions = rm.handle_predictive_anomalies(anomalies)
    assert len(actions) == 0
    assert rm.anomaly_scores["error_rate"] == 1.0
    
    # Second anomaly, score 1.1 (total 2.1 >= 2.0)
    anomalies = [{"metric": "error_rate", "description": "test error 2", "score": 1.1}]
    actions = rm.handle_predictive_anomalies(anomalies)
    assert len(actions) == 1
    assert "Throttled ScannerEngine" in actions[0]
    assert rm.anomaly_scores["error_rate"] == 0.0

def test_action_orchestrator_cooldown(config):
    orchestrator = ActionOrchestrator(config)
    
    with patch("src.anomaly_orchestrator.run_cleanup") as mock_cleanup:
        mock_cleanup.return_value = 1
        
        # First cleanup
        orchestrator.trigger_cleanup()
        assert mock_cleanup.call_count == 1
        
        # Immediate second cleanup (should be in cooldown)
        orchestrator.trigger_cleanup()
        assert mock_cleanup.call_count == 1
        
        # Wait for cooldown
        time.sleep(1.1)
        
        # Third cleanup
        orchestrator.trigger_cleanup()
        assert mock_cleanup.call_count == 2

def test_orchestrator_granular_cleanup_usage(config):
    with patch("src.anomaly_orchestrator.run_cleanup") as mock_cleanup:
        mock_cleanup.return_value = 1
        
        # 1. Test log size anomaly triggers log cleanup
        audit_data = {
            "cleanup": {
                "log_dir_size_mb": 600 # threshold 500
            }
        }
        orchestrator = ActionOrchestrator(config)
        orchestrator.orchestrate(audit_data)
        mock_cleanup.assert_called_with(config, target_type='logs')

        # 2. Test disk usage anomaly triggers all cleanup
        audit_data = {
            "disk_usage": {
                "root_free_gb": 2 # threshold 5
            }
        }
        orchestrator = ActionOrchestrator(config)
        orchestrator.orchestrate(audit_data)
        mock_cleanup.assert_called_with(config, target_type='all')
