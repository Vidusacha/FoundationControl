import unittest
from unittest.mock import MagicMock
from pathlib import Path
from src.anomaly_orchestrator import ActionOrchestrator
from src.resource_manager import ResourceManager

class TestResourceManagement(unittest.TestCase):
    def setUp(self):
        self.config = {
            "remediation": {
                "error_threshold": 3,
                "max_log_size_mb": 500,
                "max_active_tasks": 10,
                "min_free_gb": 5
            }
        }
        self.orchestrator = ActionOrchestrator(self.config)
        # Mock a component that can be throttled
        self.mock_scanner = MagicMock()
        self.orchestrator.register_component("scanner", self.mock_scanner)

    def test_predictive_error_rate_throttles_scanner(self):
        anomalies = [
            {
                "metric": "error_rate",
                "description": "Error rate is increasing.",
                "estimated_time": 100,
                "score": 10.0
            }
        ]
        actions = self.orchestrator.resource_manager.handle_predictive_anomalies(anomalies)
        
        self.assertTrue(any("Throttled ScannerEngine" in a for a in actions))
        self.mock_scanner.set_throttle.assert_called_with(2.0)
    
    def test_predictive_disk_usage_triggers_cleanup(self):
        anomalies = [
            {
                "metric": "disk_usage",
                "description": "Disk space is decreasing.",
                "estimated_time": 100,
                "score": 10.0
            }
        ]
        # We need to mock orchestrator.trigger_cleanup
        self.orchestrator.trigger_cleanup = MagicMock()
        actions = self.orchestrator.resource_manager.handle_predictive_anomalies(anomalies)
    
        self.assertTrue(any("Triggered preemptive cleanup" in a for a in actions))
        self.orchestrator.trigger_cleanup.assert_called_once()
    
    def test_predictive_log_size_triggers_cleanup(self):
        anomalies = [
            {
                "metric": "log_size",
                "description": "Log size is growing.",
                "estimated_time": 100,
                "score": 10.0
            }
        ]
        self.orchestrator.trigger_cleanup = MagicMock()
        actions = self.orchestrator.resource_manager.handle_predictive_anomalies(anomalies)
    
        self.assertTrue(any("Triggered preemptive log cleanup" in a for a in actions))
        self.orchestrator.trigger_cleanup.assert_called_once()

if __name__ == "__main__":
    unittest.main()
