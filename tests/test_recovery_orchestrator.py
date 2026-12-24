import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path
import pandas as pd
import shutil
import os

from src.monitor import Monitor, RunStatus
from src.recovery import RecoveryEngine, AnomalyType, RecoveryAction
from src.monitor_health import HealthMonitor
from src.recovery_orchestrator import RecoveryOrchestrator
from src.exceptions import (
    RecoverableError, 
    WindowLostError, 
    TransientOCRFailureError, 
    ConnectionError, 
    SheetsError
)

class TestRecoveryOrchestrator(unittest.TestCase):
    def setUp(self):
        self.test_dir = Path("test_data")
        self.runs_dir = self.test_dir / "runs"
        self.logs_dir = self.test_dir / "logs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        self.log_path = self.test_dir / "recovery_actions.log"
        self.progress_path = self.test_dir / "progress.xlsx"
        
        if self.log_path.exists():
            self.log_path.unlink()
        if self.progress_path.exists():
            self.progress_path.unlink()

        # Real Monitor and Engine to test integration
        self.monitor = Monitor(runs_dir=str(self.runs_dir), logs_dir=str(self.logs_dir))
        self.engine = RecoveryEngine()
        self.engine.setup_default_actions()
        
        self.mock_health_monitor = MagicMock(spec=HealthMonitor)
        self.mock_health_monitor.check_all.return_value = {"status": "healthy"}

        self.orchestrator = RecoveryOrchestrator(
            monitor=self.monitor,
            engine=self.engine,
            health_monitor=self.mock_health_monitor,
            log_path=self.log_path,
            progress_path=self.progress_path
        )
        
        # Register the error type mappings as required by Task 49
        self.orchestrator.register_error_type("sheets_failed", SheetsError)
        self.orchestrator.register_error_type("connection_error", ConnectionError)

    def tearDown(self):
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_handle_run_success(self):
        # Create a successful run
        run_id = "success_run"
        run_dir = self.runs_dir / run_id
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text('{"status": "ok"}')
        (self.logs_dir / f"run_{run_id}.log").write_text("Everything is fine")
        
        result = self.orchestrator.handle_run_error(run_id)
        self.assertTrue(result)

    def test_mapping_sheets_error(self):
        # Create a run with Sheets error
        run_id = "sheets_run"
        run_dir = self.runs_dir / run_id
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text('{"status": "error"}')
        (self.logs_dir / f"run_{run_id}.log").write_text("403 Forbidden: Google Sheets API error")
    
        result = self.orchestrator.handle_run_error(run_id)
    
        self.assertTrue(result)
        # Check if logged
        df = pd.read_excel(self.progress_path)
        self.assertEqual(df.iloc[0]["error_type"], "sheets_failed")
        self.assertEqual(df.iloc[0]["status"], "success")

    def test_mapping_connection_error(self):
        # Create a run with Connection error
        run_id = "conn_run"
        run_dir = self.runs_dir / run_id
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text('{"status": "error"}')
        (self.logs_dir / f"run_{run_id}.log").write_text("ConnectionError: timeout")
    
        result = self.orchestrator.handle_run_error(run_id)
    
        self.assertTrue(result)
        df = pd.read_excel(self.progress_path)
        self.assertEqual(df.iloc[0]["error_type"], "connection_error")
        self.assertEqual(df.iloc[0]["status"], "success")

    def test_max_attempts_limit(self):
        # Set max attempts to 1
        self.engine.max_attempts_per_error = 1
        
        run_id = "fail_run"
        run_dir = self.runs_dir / run_id
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text('{"status": "error"}')
        (self.logs_dir / f"run_{run_id}.log").write_text("403 Forbidden: Google Sheets API error")
        
        # First attempt
        self.orchestrator.handle_run_error(run_id)
        # Second attempt (exceeds 1)
        result = self.orchestrator.handle_run_error(run_id)
        
        self.assertFalse(result)
        df = pd.read_excel(self.progress_path)
        # The last entry should be the failure due to max attempts
        self.assertEqual(df.iloc[-1]["status"], "failed")

if __name__ == "__main__":
    unittest.main()
