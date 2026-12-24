import pytest
import unittest.mock as mock
from pathlib import Path
import time
import pandas as pd
import shutil

from src.anomaly_orchestrator import ActionOrchestrator
from src.recovery_orchestrator import RecoveryOrchestrator
from src.monitor import RunStatus
from src.recovery import RecoveryEngine, AnomalyType, RecoverableError
from src.monitor_health import HealthMonitor
from src.resource_manager import ResourceManager

class TestStressScenarios:

    @pytest.fixture
    def config(self):
        return {
            "remediation": {
                "error_threshold": 3,
                "max_log_size_mb": 500,
                "max_active_tasks": 10,
                "min_free_gb": 5,
                "cooldown_seconds": 1
            }
        }

    @pytest.fixture
    def mock_scheduler_manager(self):
        with mock.patch("src.anomaly_orchestrator.SchedulerManager") as m:
            yield m

    @pytest.fixture
    def mock_resource_manager(self):
        with mock.patch("src.anomaly_orchestrator.ResourceManager") as m:
            yield m

    @pytest.fixture
    def orchestrator(self, config, mock_scheduler_manager, mock_resource_manager):
        patcher = mock.patch("src.anomaly_orchestrator.run_cleanup", return_value=5)
        m_cleanup = patcher.start()
        orch = ActionOrchestrator(config)
        orch._cleanup_mock = m_cleanup
        yield orch
        patcher.stop()

    @pytest.fixture
    def recovery_orchestrator(self, config):
        mock_monitor = mock.Mock()
        mock_monitor.logs_dir = Path("tests/dummy_logs")
        mock_monitor.logs_dir.mkdir(parents=True, exist_ok=True)
        mock_monitor.detect_error_patterns.return_value = {}
        
        mock_engine = mock.Mock(spec=RecoveryEngine)
        mock_engine.exception_registry = {}
        mock_engine.last_action_name = "none"
        
        mock_health = mock.Mock(spec=HealthMonitor)
        
        # Use a temp directory for logs and progress
        log_path = Path("tests/temp_recovery_log.txt")
        progress_path = Path("tests/temp_recovery_progress.xlsx")
        
        # Cleanup any existing temp files
        if log_path.exists(): log_path.unlink()
        if progress_path.exists(): progress_path.unlink()

        orch = RecoveryOrchestrator(
            monitor=mock_monitor,
            engine=mock_engine,
            health_monitor=mock_health,
            log_path=log_path,
            progress_path=progress_path
        )
        yield orch, mock_monitor, mock_engine, mock_health, log_path, progress_path

        # Cleanup
        if log_path.exists(): log_path.unlink()
        if progress_path.exists(): progress_path.unlink()
        if mock_monitor.logs_dir.exists():
            shutil.rmtree(mock_monitor.logs_dir)

    # --- Scenario 1: Rapid-fire anomalies ---

    def test_rapid_fire_anomalies_trigger_cleanup_and_cooldown(self, orchestrator):
        """Tests that rapid-fire errors trigger cleanup but respect cooldown."""
        # First anomaly
        audit_data = {
            "monitor": {
                "runs": {"failed": 5}
            }
        }
        actions = orchestrator.orchestrate(audit_data)
        assert any("run_cleanup() executed" in a for a in actions)
        assert orchestrator._cleanup_mock.call_count == 1

        # Second anomaly immediately after (should be blocked by cooldown)
        # cooldown_seconds is 1 in config
        actions_immediate = orchestrator.orchestrate(audit_data)
        assert len(actions_immediate) == 0
        assert orchestrator._cleanup_mock.call_count == 1 # Still 1

        # Third anomaly after cooldown
        time.sleep(1.1)
        actions_after_cooldown = orchestrator.orchestrate(audit_data)
        assert any("run_cleanup() executed" in a for a in actions_after_cooldown)
        assert orchestrator._cleanup_mock.call_count == 2

    def test_rapid_fire_recovery_requests(self, recovery_orchestrator):
        """Tests that multiple recovery requests are handled (even if they happen fast)."""
        orch, monitor, engine, health, log_p, prog_p = recovery_orchestrator
    
        # Mock monitor to return different statuses
        monitor.analyze_run.side_effect = [RunStatus.OTHER_ERROR, RunStatus.OTHER_ERROR, RunStatus.SUCCESS]
        engine.attempt_recovery.return_value = True
        health.check_all.return_value = {"status": "healthy"}
        engine.last_action_name = "test_action"

        # First error
        res1 = orch.handle_run_error("run_1")
        assert res1 is True
        
        # Second error
        res2 = orch.handle_run_error("run_2")
        assert res2 is True
        
        # Third run (Success)
        res3 = orch.handle_run_error("run_3")
        assert res3 is True

        assert engine.attempt_recovery.call_count == 2

    # --- Scenario 2: Resource exhaustion ---

    def test_resource_exhaustion_triggers_remediation(self, orchestrator):
        """Tests that low disk space triggers cleanup."""
        audit_data = {
            "disk_usage": {
                "root_free_gb": 2  # Below threshold of 5
            }
        }
        actions = orchestrator.orchestrate(audit_data)
        assert any("low disk space" in a for a in actions)
        assert orchestrator._cleanup_mock.call_count == 1

    def test_predictive_anomaly_resource_management(self, orchestrator):
        """Tests that predictive anomalies trigger resource manager actions."""
        # Mock resource manager to return some actions
        orchestrator.resource_manager.handle_predictive_anomalies = mock.Mock(
            return_value=["Resource action: scale up"]
        )
        
        audit_data = {
            "predictive_anomalies": [{"type": "high_cpu", "probability": 0.9}]
        }
        actions = orchestrator.orchestrate(audit_data)
        assert "Resource action: scale up" in actions
        orchestrator.resource_manager.handle_predictive_anomalies.assert_called_once()

    # --- Scenario 3: Interrupted runs (Idempotency) ---

    def test_recovery_idempotency(self, recovery_orchestrator):
        """Tests that the recovery process can be called repeatedly for the same run."""
        orch, monitor, engine, health, log_p, prog_p = recovery_orchestrator
        
        monitor.analyze_run.return_value = RunStatus.OTHER_ERROR
        engine.attempt_recovery.return_value = True
        health.check_all.return_value = {"status": "healthy"}
        engine.last_action_name = "recovery_action"

        # First attempt
        success1 = orch.handle_run_error("run_idempotent")
        assert success1 is True
        
        # Second attempt (simulating a retry/re-run)
        success2 = orch.handle_run_error("run_idempotent")
        assert success2 is True

        # Verify engine was called twice (it should be safe to call again)
        assert engine.attempt_recovery.call_count == 2

    # --- Scenario 4: Edge cases ---

    def test_unknown_error_type_fallback(self, recovery_orchestrator):
        """Tests that an unmapped error type uses the fallback mechanism."""
        orch, monitor, engine, health, log_p, prog_p = recovery_orchestrator
    
        monitor.analyze_run.return_value = "completely_unknown_error"
        engine.attempt_recovery.return_value = True
        health.check_all.return_value = {"status": "healthy"}
        engine.last_action_name = "fallback_action"
    
        success = orch.handle_run_error("run_unknown")
        assert success is True

    def test_rapid_fire_cooldown_throttle(self, orchestrator):
        """Tests that applying throttle respects cooldown."""
        mock_component = mock.Mock()
        orchestrator.register_component("test_comp", mock_component)
        
        # First throttle
        orchestrator.apply_throttle("test_comp", 0.5)
        mock_component.set_throttle.assert_called_with(0.5)
        
        # Immediate second throttle (should be skipped)
        orchestrator.apply_throttle("test_comp", 0.8)
        assert mock_component.set_throttle.call_count == 1

if __name__ == "__main__":
    pytest.main([__file__])
