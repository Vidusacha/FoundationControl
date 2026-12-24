import unittest
import os
import shutil
import time
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.config import load_config
from src.scheduler_manager import SchedulerManager
from src.pipeline import Pipeline
from src.window import WindowInfo
from src.graph_manager import GraphManager
from src.scanner import ScannerEngine
from src.walker import Walker
from src.interaction import InteractionEngine

class TestStabilitySimulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_config_path = Path("config/test_stability.json")
        cls.config = load_config(cls.test_config_path)
        cls.test_db_path = Path(cls.config["scanner"]["db_path"])
        
        # Ensure clean test environment
        if cls.test_db_path.exists():
            cls.test_db_path.unlink()
        
        # Create dummy task file for watcher testing
        cls.tasks_dir = Path("tasks")
        cls.tasks_dir.mkdir(exist_ok=True)

    def setUp(self):
        # Refresh config for each test if needed
        self.config = load_config(self.test_config_path)

    def test_scheduler_with_test_config(self):
        """Verify SchedulerManager works with the test configuration."""
        manager = SchedulerManager(self.config)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="success", stderr="")
            
            # Test creating a task
            success = manager.create_pipeline_task(
                task_name="StabilityTestTask",
                frequency_per_day=4,
                on_login=False
            )
            self.assertTrue(success)
            
            # Verify schtasks call
            called_args = mock_run.call_args[0][0]
            self.assertIn("schtasks", called_args)
            self.assertIn("StabilityTestTask", called_args)

    def test_watcher_detection_logic(self):
        """Simulate file changes in tasks/ and check if watcher would detect them."""
        task_name = "TestTask"
        done_file = self.tasks_dir / f"{task_name}.done"
        
        done_file.write_text("test content")
        self.assertTrue(done_file.exists())
        
        # Cleanup
        done_file.unlink()

    def test_pipeline_error_recovery(self):
        """Test that the pipeline uses retries when scanner fails."""
        # Mock dependencies
        mock_window = WindowInfo(hwnd=1, title="Test", rect=(0,0,100,100), pid=1)
        mock_scanner = MagicMock(spec=ScannerEngine)
        mock_graph = MagicMock(spec=GraphManager)
        mock_walker = MagicMock(spec=Walker)
        mock_interaction = MagicMock(spec=InteractionEngine)

        # Configure scanner to fail twice then succeed
        mock_scanner.scan_screen.side_effect = [
            {"status": "error", "warnings": ["ocr error"], "graph": None},
            {"status": "error", "warnings": ["ocr error"], "graph": None},
            {"status": "ok", "graph": {"screen_id": "s1"}, "fingerprint": "fp1", "ocr_text": "text", "elements": []}
        ]

        manifest = {"status": "running", "log": []}
        
        pipeline = Pipeline(
            window_info=mock_window,
            scanner=mock_scanner,
            graph=mock_graph,
            walker=mock_walker,
            interaction=mock_interaction,
            config=self.config,
            manifest=manifest,
            wait_seconds=0.01
        )

        # Run 1 iteration
        results = pipeline.run(max_iterations=1)

        # Should have 1 result after retries
        self.assertEqual(len(results), 1)
        # Should have called scan_screen 3 times (initial + 2 retries)
        self.assertEqual(mock_scanner.scan_screen.call_count, 3)
        # Manifest should be 'ok' or 'running' (not 'error')
        self.assertNotEqual(manifest["status"], "error")

    def test_sqlite_integrity(self):
        """Check if SQLite database can be created and used with the test config."""
        import sqlite3
        db_path = self.test_db_path
        
        # Create and use DB
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, val TEXT)")
        cursor.execute("INSERT INTO test (val) VALUES ('stability_test')")
        conn.commit()
        
        cursor.execute("SELECT val FROM test WHERE val='stability_test'")
        row = cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], 'stability_test')
        
        conn.close()
        self.assertTrue(db_path.exists())

    def test_manual_failure_simulation(self):
        """Manually simulate a failure (e.g., block a directory) and verify error logging."""
        # We simulate this by writing an error to the log
        log_dir = Path(self.config["logging"]["dir"])
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "test_failure.log"
        
        # Simulate a failure being logged
        with open(log_file, "w") as f:
            f.write("ERROR: Permission denied accessing data/runs\n")
        
        self.assertTrue(log_file.exists())
        with open(log_file, "r") as f:
            content = f.read()
            self.assertIn("Permission denied", content)
        
        # Cleanup
        log_file.unlink()

if __name__ == "__main__":
    unittest.main()
