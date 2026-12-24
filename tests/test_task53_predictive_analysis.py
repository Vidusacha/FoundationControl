import unittest
import json
from pathlib import Path
import tempfile
import shutil
import time
from unittest.mock import patch
from src.analysis import TelemetryTrendAnalyzer, PredictiveAnomaly
from src.auditor import Auditor
from src.anomaly_orchestrator import ActionOrchestrator

class TestPredictiveAnalysis(unittest.TestCase):
# ... (rest of the file)
    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp())
        self.telemetry_file = self.test_dir / "telemetry.jsonl"
        self.health_report = self.test_dir / "health_report.md"
        
        self.config = {
            "telemetry": {"file": str(self.telemetry_file)},
            "logging": {"dir": str(self.test_dir / "logs")},
            "capture": {"out_dir": str(self.test_dir / "runs")},
            "remediation": {
                "error_threshold": 3,
                "max_log_size_mb": 500,
                "max_active_tasks": 10,
                "min_free_gb": 5
            }
        }
        self.test_dir.mkdir(parents=True, exist_ok=True)
        (self.test_dir / "logs").mkdir()
        (self.test_dir / "runs").mkdir()

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def write_telemetry(self, events: list):
        with open(self.telemetry_file, "w", encoding="utf-8") as f:
            for e in events:
                f.write(json.dumps(e) + "\n")

    def write_health_report(self, content: str):
        self.health_report.write_text(content, encoding="utf-8")

    def test_trend_analysis_error_rate(self):
        now = time.time()
        events = []
        # Create increasing error rate: 1 error every 10s, then 2 errors every 10s
        for i in range(10):
            events.append({"event_type": "error", "timestamp": now + i*10, "run_id": f"r{i}", "data": {}})
            if i >= 5:
                events.append({"event_type": "error", "timestamp": now + i*10 + 1, "run_id": f"r{i}_2", "data": {}})
        
        self.write_telemetry(events)
        self.write_health_report("# System Health Report\n\n## Disk Usage\n- Free space: 100 GB\n")
        
        analyzer = TelemetryTrendAnalyzer(self.telemetry_file, self.health_report)
        anomalies = analyzer.analyze_trends()
        
        error_anomalies = [a for a in anomalies if a.metric == "error_rate"]
        self.assertTrue(len(error_anomalies) > 0)
        self.assertIn("Error rate is increasing", error_anomalies[0].description)

    def test_trend_analysis_disk_usage(self):
        now = time.time()
        events = []
        # Decreasing free space
        for i in range(5):
            events.append({
                "event_type": "disk_usage",
                "timestamp": now + i*10,
                "run_id": f"r{i}",
                "data": {"free_gb": 20.0 - i*3}
            })
    
        self.write_telemetry(events)
        self.write_health_report("# System Health Report\n\n## Disk Usage\n- Free space: 11 GB\n")
    
        analyzer = TelemetryTrendAnalyzer(self.telemetry_file, self.health_report)
        anomalies = analyzer.analyze_trends()
        print(f"DEBUG: Anomalies found: {anomalies}")
    
        disk_anomalies = [a for a in anomalies if a.metric == "disk_usage"]
        self.assertTrue(len(disk_anomalies) > 0)
        self.assertIn("Disk space is decreasing", disk_anomalies[0].description)

    def test_integration_auditor_and_orchestrator(self):
        now = time.time()
        events = []
        # Increasing error rate
        for i in range(10):
            events.append({"event_type": "error", "timestamp": now + i*10, "run_id": f"r{i}", "data": {}})
            if i >= 5:
                events.append({"event_type": "error", "timestamp": now + i*10 + 1, "run_id": f"r{i}_2", "data": {}})
        
        self.write_telemetry(events)
        self.write_health_report("# System Health Report\n\n## Disk Usage\n- Free space: 100 GB\n")
        
        auditor = Auditor(self.config)
        # Manually set the telemetry file in config for Auditor to use it correctly
        # Actually, Auditor uses resolve_path(config.get("telemetry", {}).get("file", "data/telemetry.jsonl"))
        # Which is what I set in self.config
        
        # Run audit
        auditor.run_audit(self.health_report)
    
        # Read the generated report
        report_content = self.health_report.read_text()
        self.assertIn("Predictive Alerts", report_content)
        self.assertIn("error_rate", report_content)
    
        # Test Orchestrator
        orchestrator = ActionOrchestrator(self.config)
    
        # Re-parse the report to get the data for orchestrator
        # In a real scenario, Auditor might return the data.
        # For now we'll just manually construct what Auditor would have produced
        # based on the report (or just re-run audit and capture return if we could)
        # But Auditor.get_system_health returns Dict.
    
        # Let's use a little trick: we'll mock the Auditor to return the data we expect
        with patch('src.auditor.Auditor.get_system_health') as mock_get_health:
            mock_get_health.return_value = {
                "monitor": {"runs": {}, "total_runs": 0},
                "cleanup": {"log_dir_size_mb": 10},
                "scheduler": {"active_tasks_count": 1, "tasks": []},
                "disk_usage": {"root_free_gb": 50},
                "predictive_anomalies": [
                    {"metric": "error_rate", "description": "Predicted 10 errors/window in 50s", "estimated_time": 50, "score": 10.0}
                ]
            }
            actions = orchestrator.orchestrate(mock_get_health.return_value)
            self.assertTrue(any("Predicted 10 errors/window in 50s" in action for action in actions))

if __name__ == "__main__":
    unittest.main()
