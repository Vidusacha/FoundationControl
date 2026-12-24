import pytest
import logging
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.monitor import Monitor, RunStatus
from src.monitor_health import HealthMonitor
from src.config import load_config
from src.pipeline import Pipeline
from src.exceptions import RecoverableError

# Configure logging for tests
logging.basicConfig(level=logging.INFO)

@pytest.fixture
def mock_config():
    return {
        "sheets": {
            "enabled": True,
            "spreadsheet_id": "test_id",
            "credentials_path": "secrets/test_account.json"
        },
        "hardening": {
            "retries": {"max_retries": 1, "retry_delay": 0.1},
            "timeouts": {"ocr_seconds": 0.1, "step_seconds": 0.1}
        }
    }

@pytest.fixture
def mock_data_dir(tmp_path):
    runs_dir = tmp_path / "runs"
    logs_dir = tmp_path / "logs"
    runs_dir.mkdir()
    logs_dir.mkdir()
    return runs_dir, logs_dir

class TestStability:

    def test_health_monitor_connectivity(self, mock_config):
        """Test the HealthMonitor's connectivity checks using mocks."""
        with patch("src.monitor_health.SheetsPublisher") as MockSheets:
            mock_sheets_inst = MockSheets.return_value
            # Simulate sheets success, drive fail
            mock_sheets_inst.service.return_value = MagicMock()
            mock_sheets_inst.drive_service.side_effect = Exception("Drive connection failed")
            
            monitor = HealthMonitor(mock_config)
            results = monitor.check_all()
            
            assert results["connectivity"]["sheets"] is True
            assert results["connectivity"]["drive"] is False
            assert results["status"] == "unhealthy"

    def test_monitor_pattern_detection(self, mock_data_dir):
        """Test pattern detection in logs."""
        runs_dir, logs_dir = mock_data_dir
        run_id = "test_run_1"
        run_dir = runs_dir / run_id
        run_dir.mkdir()
        
        log_file = logs_dir / f"run_{run_id}.log"
        log_file.write_text("Error: 403 Forbidden from google api", encoding="utf-8")
        
        # Create a dummy manifest
        (run_dir / "manifest.json").write_text('{"status": "error"}', encoding="utf-8")
        
        monitor = Monitor(str(runs_dir), str(logs_dir))
        status = monitor.analyze_run(run_id)
        
        assert status == RunStatus.SHEETS_FAILED
        
        # Test pattern detection
        patterns = monitor.detect_error_patterns(log_file)
        assert "403_forbidden" in patterns
        assert patterns["403_forbidden"] == 1

    def test_pipeline_recovery_from_error(self, mock_config):
        """Test if the pipeline attempts recovery when a RecoverableError occurs."""
        # Mock components
        window_info = MagicMock()
        scanner = MagicMock()
        graph = MagicMock()
        walker = MagicMock()
        interaction = MagicMock()
        interaction.is_safe.return_value = True
        
        # Configure scanner to fail once with RecoverableError, then succeed
        scanner.scan_screen.side_effect = [RecoverableError("Transient failure"), {"status": "ok", "graph": {"screen_id": "base"}}]
        walker.get_next_action.return_value = None # Stop after one iteration
        
        pipeline = Pipeline(
            window_info=window_info,
            scanner=scanner,
            graph=graph,
            walker=walker,
            interaction=interaction,
            config=mock_config
        )
        
        results = pipeline.run(max_iterations=2)
        
        # Check that scanner was called at least twice (one fail, one success)
        assert scanner.scan_screen.call_count >= 2
        assert len(results) >= 0 # even if empty, it shouldn't crash

    def test_pipeline_fatal_error(self, mock_config):
        """Test that FatalError stops the pipeline."""
        from src.exceptions import FatalError
        
        window_info = MagicMock()
        scanner = MagicMock()
        graph = MagicMock()
        walker = MagicMock()
        interaction = MagicMock()
        interaction.is_safe.return_value = True
        
        scanner.scan_screen.side_effect = FatalError("Something went terribly wrong")
        
        pipeline = Pipeline(
            window_info=window_info,
            scanner=scanner,
            graph=graph,
            walker=walker,
            interaction=interaction,
            config=mock_config
        )
        
        with pytest.raises(FatalError):
            pipeline.run()

if __name__ == "__main__":
    pytest.main([__file__])
