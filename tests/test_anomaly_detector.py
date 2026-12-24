import unittest
from unittest.mock import MagicMock
from src.anomaly_detector import AnomalyDetector

class TestAnomalyDetector(unittest.TestCase):
    def setUp(self):
        self.mock_alerting = MagicMock()
        self.mock_recovery = MagicMock()
        self.detector = AnomalyDetector(
            alerting_manager=self.mock_alerting,
            recovery_engine=self.mock_recovery,
            window_size=20,
            error_rate_threshold=0.2,
            confidence_drift_threshold=0.1
        )

    def test_observe_scan_error_rate(self):
        # Fill with 10 ok scans
        for _ in range(10):
            self.detector.observe_scan({"status": "ok", "elements": [{"confidence": 0.9}]})
        
        # Add 5 error scans (5/15 = 33% > 20%)
        for _ in range(5):
            self.detector.observe_scan({"status": "error", "elements": []})
        
        self.mock_alerting.trigger_alert.assert_called()

    def test_observe_scan_confidence_drift(self):
        # Older scans: high confidence (10 scans)
        for _ in range(10):
            self.detector.observe_scan({"status": "ok", "elements": [{"confidence": 0.9}]})
        
        # Recent scans: low confidence (10 scans)
        for _ in range(10):
            self.detector.observe_scan({"status": "ok", "elements": [{"confidence": 0.5}]})
        
        # 0.9 - 0.5 = 0.4 > 0.1
        self.mock_alerting.trigger_alert.assert_called()

    def test_observe_event_error_rate(self):
        # Fill with 10 ok events
        for _ in range(10):
            self.detector.observe_event({"event_type": "info", "data": {}})
        
        # Add 5 error events (5/15 = 33% > 30% which is my implied threshold in code)
        # Actually, in my code: if error_events / len(event_history) > 0.3
        for _ in range(5):
            self.detector.observe_event({"event_type": "error", "data": {}})
        
        self.mock_alerting.trigger_alert.assert_called()

    def test_no_anomaly_with_low_error_rate(self):
        # Fill with 10 ok scans
        for _ in range(10):
            self.detector.observe_scan({"status": "ok", "elements": [{"confidence": 0.9}]})
        
        # Add 1 error scan (1/11 = 9% < 20%)
        self.detector.observe_scan({"status": "error", "elements": []})
        
        self.mock_alerting.trigger_alert.assert_not_called()

if __name__ == '__main__':
    unittest.main()
