import unittest
from unittest.mock import MagicMock, patch
from src.anomaly_orchestrator import ActionOrchestrator

class TestAnomalyOrchestrator(unittest.TestCase):
    def setUp(self):
        self.config = {
            "remediation": {
                "error_threshold": 3,
                "max_log_size_mb": 500,
                "max_active_tasks": 10,
                "min_free_gb": 5
            }
        }
        # Patch SchedulerManager in the module where it's used
        self.patcher_scheduler = patch('src.anomaly_orchestrator.SchedulerManager')
        self.mock_scheduler_class = self.patcher_scheduler.start()
        self.mock_scheduler = self.mock_scheduler_class.return_value
        
        self.orchestrator = ActionOrchestrator(self.config)

    def tearDown(self):
        self.patcher_scheduler.stop()

    @patch('src.anomaly_orchestrator.run_cleanup')
    def test_orchestrate_high_error_rate(self, mock_run_cleanup):
        mock_run_cleanup.return_value = 5
        audit_data = {
            "monitor": {
                "runs": {"failed": 4, "success": 10},
                "total_runs": 14
            },
            "cleanup": {"log_dir_size_mb": 10},
            "scheduler": {"active_tasks_count": 2, "tasks": []},
            "disk_usage": {"root_free_gb": 50}
        }
        
        actions = self.orchestrator.orchestrate(audit_data)
        
        self.assertTrue(any("run_cleanup() executed" in action for action in actions))
        mock_run_cleanup.assert_called_once()

    @patch('src.anomaly_orchestrator.run_cleanup')
    def test_orchestrate_large_logs(self, mock_run_cleanup):
        mock_run_cleanup.return_value = 2
        audit_data = {
            "monitor": {"runs": {}, "total_runs": 0},
            "cleanup": {"log_dir_size_mb": 600},
            "scheduler": {"active_tasks_count": 1, "tasks": []},
            "disk_usage": {"root_free_gb": 50}
        }
        
        actions = self.orchestrator.orchestrate(audit_data)
        
        self.assertTrue(any("large log size" in action for action in actions))
        mock_run_cleanup.assert_called_once()

    @patch('src.anomaly_orchestrator.run_cleanup')
    def test_orchestrate_low_disk_space(self, mock_run_cleanup):
        mock_run_cleanup.return_value = 0
        audit_data = {
            "monitor": {"runs": {}, "total_runs": 0},
            "cleanup": {"log_dir_size_mb": 10},
            "scheduler": {"active_tasks_count": 1, "tasks": []},
            "disk_usage": {"root_free_gb": 2}
        }
        
        actions = self.orchestrator.orchestrate(audit_data)
        
        self.assertTrue(any("low disk space" in action for action in actions))
        mock_run_cleanup.assert_called_once()

    def test_orchestrate_high_active_tasks(self):
        audit_data = {
            "monitor": {"runs": {}, "total_runs": 0},
            "cleanup": {"log_dir_size_mb": 10},
            "scheduler": {"active_tasks_count": 15, "tasks": []},
            "disk_usage": {"root_free_gb": 50}
        }
        
        actions = self.orchestrator.orchestrate(audit_data)
        
        self.assertTrue(any("High number of active tasks" in action for action in actions))

if __name__ == "__main__":
    unittest.main()
