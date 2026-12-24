import unittest
import shutil
import time
from pathlib import Path
import subprocess
import sys
import os

from src.analysis_utils import AnalysisUtils
from src.profiler import PerformanceProfiler

class TestTask62Implementation(unittest.TestCase):
    def setUp(self):
        # Create a clean test environment
        self.test_dir = Path("tests/temp_task62_run")
        self.test_dir.mkdir(parents=True, exist_ok=True)
        self.runs_dir = self.test_dir / "runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        
        # Mock config for run_all
        self.config_path = self.test_dir / "config.json"
        import json
        config = {
            "capture": {
                "out_dir": str(self.runs_dir)
            },
            "game": {
                "close_after_capture": False
            },
            "logging": {
                "dir": str(self.test_dir / "logs")
            }
        }
        with open(self.config_path, 'w') as f:
            json.dump(config, f)

    def tearDown(self):
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_full_pipeline_and_analysis(self):
        """
        Verifies the entire requirement:
        1. Running the pipeline (mocked or dry-run)
        2. Profiler writing metrics
        3. Aggregation and analysis working
        """
        # 1. Run the pipeline using dry-run to avoid actual game window issues
        # We use --dry-run so it doesn't try to open a window
        print("Running dry-run pipeline...")
        cmd = [sys.executable, "-m", "src.run_all", "--config", str(self.config_path), "--dry-run"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        # We expect it to work even if dry_run is enabled.
        # Note: if it fails because of missing dependencies, we might need to adjust.
        self.assertEqual(result.returncode, 0, f"Dry run failed: {result.stderr}")

        # 2. Check if metrics were created
        metric_files = list(self.runs_dir.glob("*/metrics/metrics_*.csv"))
        self.assertGreater(len(metric_files), 0, "No metrics files were created.")
        
        # 3. Run aggregation
        print("Running aggregation...")
        metrics = AnalysisUtils.aggregate_metrics(self.runs_dir)
        self.assertGreater(len(metrics), 0, "No metrics aggregated.")
        
        # 4. Run analysis
        print("Running analysis...")
        analysis = AnalysisUtils.analyze_trends(metrics)
        self.assertIn("cpu", analysis)
        self.assertIn("memory_rss", analysis)
        self.assertIn("trend", analysis["cpu"])
        
        print(f"Analysis result: {analysis}")

if __name__ == "__main__":
    unittest.main()
