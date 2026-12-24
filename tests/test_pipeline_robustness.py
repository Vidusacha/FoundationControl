import unittest
from unittest.mock import MagicMock, patch
from datetime import datetime
from src.pipeline import Pipeline
from src.window import WindowInfo

class TestPipelineRobustness(unittest.TestCase):
    def setUp(self):
        self.mock_window = WindowInfo(hwnd=123, title="Test Window", rect=(0,0,100,100), pid=456)
        self.mock_scanner = MagicMock()
        self.mock_graph = MagicMock()
        self.mock_walker = MagicMock()
        self.mock_interaction = MagicMock()
        
        self.config = {
            "hardening": {
                "retries": {
                    "max_retries": 2,
                    "retry_delay": 2.0
                }
            }
        }
        self.manifest = {"status": "running", "log": []}

    @patch("time.sleep")
    def test_retry_on_blank_capture_success_on_second_attempt(self, mock_sleep):
        # 1st attempt: blank
        # 2nd attempt: ok
        self.mock_scanner.scan_screen.side_effect = [
            {"status": "blank", "graph": None},
            {"status": "ok", "graph": {"screen_id": "s1"}, "fingerprint": "fp1", "ocr_text": "text", "elements": []}
        ]
        
        # Mocking the rest of the pipeline steps
        self.mock_walker.get_next_action.return_value = MagicMock(element_id="el1", target_screen_id="s2")
        self.mock_interaction.is_safe.return_value = True
        self.mock_interaction.execute.return_value = {"executed": True}
        self.mock_graph.apply_scan.return_value = {"screen_id": "s1"}

        pipeline = Pipeline(
            window_info=self.mock_window,
            scanner=self.mock_scanner,
            graph=self.mock_graph,
            walker=self.mock_walker,
            interaction=self.mock_interaction,
            config=self.config,
            manifest=self.manifest,
            wait_seconds=0.5
        )

        results = pipeline.run(max_iterations=1)

        self.assertEqual(len(results), 1)
        self.assertEqual(self.mock_scanner.scan_screen.call_count, 2)
        # Check manifest log for retry
        retry_events = [e for e in self.manifest["log"] if e["event"] == "retry"]
        self.assertEqual(len(retry_events), 1)
        self.assertEqual(retry_events[0]["attempt"], 1)
        
        # Check sleep calls: 1 for retry (2.0) and 1 for pipeline wait (0.5)
        self.assertEqual(mock_sleep.call_count, 2)
        mock_sleep.assert_any_call(2.0)
        mock_sleep.assert_any_call(0.5)

    @patch("time.sleep")
    def test_retry_exhaustion(self, mock_sleep):
        from src.exceptions import TransientOCRFailureError
        # Always returns blank
        self.mock_scanner.scan_screen.return_value = {"status": "blank", "graph": None}
        self.mock_interaction.is_safe.return_value = True

        pipeline = Pipeline(
            window_info=self.mock_window,
            scanner=self.mock_scanner,
            graph=self.mock_graph,
            walker=self.mock_walker,
            interaction=self.mock_interaction,
            config=self.config,
            manifest=self.manifest,
            wait_seconds=0.5
        )

        with self.assertRaises(TransientOCRFailureError):
            pipeline.run(max_iterations=1)

        # max_retries is 2, so total attempts = 1 (initial) + 2 (retries) = 3
        self.assertEqual(self.mock_scanner.scan_screen.call_count, 3)
        self.assertEqual(self.manifest["status"], "error")

    @patch("time.sleep")
    def test_retry_on_error_and_delay(self, mock_sleep):
        # 1st attempt: error
        # 2nd attempt: ok
        self.mock_scanner.scan_screen.side_effect = [
            {"status": "error", "warnings": ["ocr_timeout"], "graph": None},
            {"status": "ok", "graph": {"screen_id": "s1"}, "fingerprint": "fp1", "ocr_text": "text", "elements": []}
        ]
        
        self.mock_walker.get_next_action.return_value = MagicMock(element_id="el1", target_screen_id="s2")
        self.mock_interaction.is_safe.return_value = True
        self.mock_interaction.execute.return_value = {"executed": True}
        self.mock_graph.apply_scan.return_value = {"screen_id": "s1"}

        pipeline = Pipeline(
            window_info=self.mock_window,
            scanner=self.mock_scanner,
            graph=self.mock_graph,
            walker=self.mock_walker,
            interaction=self.mock_interaction,
            config=self.config,
            manifest=self.manifest,
            wait_seconds=0.5
        )

        results = pipeline.run(max_iterations=1)

        self.assertEqual(len(results), 1)
        self.assertEqual(self.mock_scanner.scan_screen.call_count, 2)
        
        # Check sleep calls: 1 for retry (2.0) and 1 for pipeline wait (0.5)
        self.assertEqual(mock_sleep.call_count, 2)
        mock_sleep.assert_any_call(2.0)
        mock_sleep.assert_any_call(0.5)

if __name__ == "__main__":
    unittest.main()
