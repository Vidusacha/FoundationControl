import unittest
import tempfile
import shutil
import sqlite3
from pathlib import Path
from src.observability.collector import MetricsCollector, MetricEntry
from src.observability.anomaly_detection import AnomalyDetector

class TestObservability(unittest.TestCase):
    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp())
        self.db_path = self.test_dir / "test_metrics.db"
        self.logs_dir = self.test_dir / "logs"
        self.logs_dir.mkdir()
        self.collector = MetricsCollector(db_path=self.db_path)
        self.detector = AnomalyDetector(threshold_z_score=2.0)

    def tearDown(self):
        # Ensure no connections are left open to the DB before removing directory
        # In a real scenario, the collector might need a close() method.
        # For now, we'll just try to remove it.
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_record_and_query_metric(self):
        entry = MetricEntry(
            metric_name="test_metric",
            value=42.0,
            module="test_mod",
            run_id="test_run"
        )
        self.collector.record_metric(entry)
        
        results = self.collector.get_latest_metrics(metric_name="test_metric")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["value"], 42.0)
        self.assertEqual(results[0]["module"], "test_mod")

    def test_collect_from_logs(self):
        log_file = self.logs_dir / "test.log"
        with open(log_file, "w", encoding="utf-8") as f:
            f.write("INFO: Starting\n")
            f.write("METRIC: cpu_usage=45.2 [module=scanner] [run_id=run_1]\n")
            f.write("METRIC: ocr_confidence=0.95 [module=ocr] [run_id=run_1]\n")
            f.write("ERROR: Something went wrong\n")

        self.collector.collect_from_logs(self.logs_dir)
        
        results = self.collector.get_latest_metrics()
        self.assertEqual(len(results), 2)
        
        cpu_metric = next((r for r in results if r["metric_name"] == "cpu_usage"), None)
        self.assertIsNotNone(cpu_metric)
        self.assertEqual(cpu_metric["value"], 45.2)

    def test_anomaly_detection_zscore(self):
        # With threshold 2.0, 100 should be an anomaly
        values = [10, 10, 11, 10, 12, 10, 10, 100, 10, 10]
        anomalies = self.detector.detect_z_score_anomaly(values)
        self.assertIn(7, anomalies)

    def test_anomaly_detection_drop(self):
        values = [100, 101, 99, 102, 100, 20]
        self.assertTrue(self.detector.detect_drop_anomaly(values))
        
        values_stable = [100, 101, 99, 102, 100, 98]
        self.assertFalse(self.detector.detect_drop_anomaly(values_stable))

if __name__ == "__main__":
    unittest.main()
