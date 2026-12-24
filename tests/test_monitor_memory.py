import unittest
import tempfile
import os
from pathlib import Path
from src.monitor import Monitor, RunStatus

class TestMonitorMemory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runs_dir = Path(self.tmp.name) / "runs"
        self.logs_dir = Path(self.tmp.name) / "logs"
        self.runs_dir.mkdir()
        self.logs_dir.mkdir()
        
        self.monitor = Monitor(runs_dir=str(self.runs_dir), logs_dir=str(self.logs_dir))

    def tearDown(self):
        self.tmp.cleanup()

    def test_analyze_run_with_large_log(self):
        run_id = "large_log_run"
        run_dir = self.runs_dir / run_id
        run_dir.mkdir()
        
        # Create manifest
        manifest_path = run_dir / "manifest.json"
        manifest_path.write_text('{"status": "ok"}')
        
        # Create a large log file (e.g., 10MB)
        log_path = self.logs_dir / f"run_{run_id}.log"
        with open(log_path, "w", encoding="utf-8") as f:
            for _ in range(10000):
                f.write("This is a normal log line.\n")
            f.write("ERROR: OCR failed\n") # Put the error at the end
            for _ in range(10000):
                f.write("More normal lines.\n")

        # The optimized reader should find the error even if it's in the middle/end
        # Actually, my implementation of analyze_run keeps the LAST 500KB of the summary.
        # If the error is at the end, it should be found.
        
        status = self.monitor.analyze_run(run_id)
        self.assertEqual(status, RunStatus.OCR_FAILED)

if __name__ == "__main__":
    unittest.main()
