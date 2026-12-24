import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.automated_anomaly_responder import AutomatedAnomalyResponder, ActionProfile
from src.recovery import RecoveryEngine

class TestAutomatedAnomalyResponder(unittest.TestCase):
    def setUp(self):
        self.config = {
            "anomaly_response": {
                "enabled": True,
                "dry_run": False,
                "rules": [
                    {
                        "metric": "cpu",
                        "trend": "increasing",
                        "max_threshold": 80.0,
                        "action": "process_restart"
                    },
                    {
                        "metric": "ocr_confidence",
                        "trend": "decreasing",
                        "avg_threshold": 0.7,
                        "action": "ocr_adaptive"
                    },
                    {
                        "metric": "memory_rss",
                        "trend": "increasing",
                        "max_threshold": 1000.0,
                        "action": "notify_user"
                    }
                ]
            }
        }
        self.mock_recovery_engine = MagicMock()
        self.mock_action_registry = MagicMock()
        self.mock_recovery_engine.action_registry = self.mock_action_registry
        self.mock_action_registry.get.side_effect = lambda name: {
            "process_restart": MagicMock(return_value=True),
            "ocr_adaptive": MagicMock(return_value=True),
        }.get(name)
        
        self.mock_recovery_engine.safety_lock_path = None
        
        self.mock_notification_manager = MagicMock()
        self.manifest = {"log": []}
        self.run_id = "test_run"
        
        self.responder = AutomatedAnomalyResponder(
            self.config,
            self.mock_recovery_engine,
            self.mock_notification_manager,
            self.manifest,
            self.run_id
        )

    def test_evaluate_trends_no_enabled(self):
        self.responder.enabled = False
        trends = {"cpu": {"trend": "increasing", "max": 90.0}}
        actions = self.responder.evaluate_trends(trends, {})
        self.assertEqual(actions, [])

    def test_evaluate_trends_dry_run(self):
        self.responder.dry_run = True
        trends = {"cpu": {"trend": "increasing", "max": 90.0}}
        actions = self.responder.evaluate_trends(trends, {})
        self.assertTrue(any("Automated action: process_restart" in a for a in actions))

    def test_evaluate_trends_success(self):
        self.responder.dry_run = False
        trends = {
            "cpu": {"trend": "increasing", "max": 90.0},
            "ocr_confidence": {"trend": "decreasing", "avg": 0.5},
            "memory_rss": {"trend": "increasing", "max": 1200.0}
        }
        actions = self.responder.evaluate_trends(trends, {})
        
        self.assertEqual(len(actions), 3)
        self.assertTrue(any("process_restart" in a for a in actions))
        self.assertTrue(any("ocr_adaptive" in a for a in actions))
        self.assertTrue(any("notify_user" in a for a in actions))
        self.mock_notification_manager.notify_critical.assert_called_once()

    def test_evaluate_trends_failed_action(self):
        self.responder.dry_run = False
        self.mock_action_registry.get.side_effect = lambda name: {
            "process_restart": MagicMock(return_value=False),
        }.get(name)
        
        trends = {"cpu": {"trend": "increasing", "max": 90.0}}
        actions = self.responder.evaluate_trends(trends, {})
        
        self.assertTrue(any("FAILED" in a for a in actions))

    def test_safety_lock_blocks_action(self):
        self.responder.dry_run = False
        lock_path = Path("test_safety.lock")
        lock_path.touch()
        self.mock_recovery_engine.safety_lock_path = lock_path
        
        try:
            trends = {"cpu": {"trend": "increasing", "max": 90.0}}
            actions = self.responder.evaluate_trends(trends, {})
            
            self.assertTrue(any("FAILED" in a for a in actions))
            self.assertTrue(any("BLOCKED due to safety lock" in log["message"] for log in self.manifest["log"] if log["level"] == "warning"))
        finally:
            if lock_path.exists():
                lock_path.unlink()

if __name__ == "__main__":
    unittest.main()
