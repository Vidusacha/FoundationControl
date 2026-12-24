import tempfile
import unittest
import time
from pathlib import Path
from unittest.mock import patch

from src.graph_manager import GraphManager
from src.interaction import NullInteractionEngine
from src.pipeline import Pipeline
from src.walker import Walker


class FakePipelineScanner:
    def __init__(self, screen_ids):
        self.screen_ids = list(screen_ids)
        self.index = 0

    def scan_screen(self, window_info):
        if self.index >= len(self.screen_ids):
            return {"graph": {"screen_id": None}}
        value = {"graph": {"screen_id": self.screen_ids[self.index]}}
        self.index += 1
        return value


class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "graph.sqlite")
        self.graph = GraphManager(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pipeline_first_live_loop_step(self):
        screen1 = self.graph.add_screen("fp1", "Screen 1", mode="full")
        element_id = self.graph.add_element(
            screen_id=screen1,
            label="Button",
            rect="0,0,10,10",
            element_type="button",
            confidence=0.9,
        )
        screen2 = self.graph.add_screen("fp2", "Screen 2", mode="full")
        self.graph.add_transition(
            from_screen_id=screen1,
            to_screen_id=screen2,
            element_id=element_id,
            action_type="click",
        )

        scanner = FakePipelineScanner([screen1, screen2])
        walker = Walker(self.graph, scanner=scanner, interaction=NullInteractionEngine())
        pipeline = Pipeline(
            window_info=None,
            scanner=scanner,
            graph=self.graph,
            walker=walker,
            interaction=NullInteractionEngine(),
            wait_seconds=0.0,
            max_iterations=2,
        )
        results = pipeline.run(max_iterations=2)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["target"].element_id, element_id)
        self.assertEqual(results[0]["target"].target_screen_id, screen2)
        self.assertFalse(results[0]["execution"]["executed"])
        self.assertIn("interaction disabled", results[0]["execution"]["reason"])

        transitions = self.graph.get_transitions(from_screen_id=screen1)
        self.assertEqual(len(transitions), 1)
        self.assertEqual(transitions[0]["to_screen_id"], screen2)
        self.assertEqual(transitions[0]["element_id"], element_id)

        element = self.graph.get_element(element_id)
        self.assertIsNotNone(element)
        self.assertEqual(element["rect"], "0,0,10,10")

    def test_pipeline_respects_safety_lock(self):
        lock = Path(self.tmp.name) / "safety_mode.lock"
        lock.write_text("", encoding="utf-8")
        with patch("src.interaction.SAFETY_LOCK_PATH", lock):
            from src.interaction import NullInteractionEngine as NullIE

            pipeline = Pipeline(
                window_info=None,
                scanner=None,
                graph=self.graph,
                walker=Walker(self.graph, scanner=None, interaction=NullIE()),
                interaction=NullIE(),
                wait_seconds=0.0,
            )
            self.assertFalse(pipeline.interaction.is_safe())
            results = pipeline.run()
            self.assertEqual(results, [])

    def test_pipeline_retry_exhaustion(self):
        from src.exceptions import TransientOCRFailureError
        class ErrorScanner:
            def __init__(self):
                self.count = 0
            def scan_screen(self, window_info):
                self.count += 1
                return {"status": "error", "warnings": ["ocr error"]}

        scanner = ErrorScanner()
        screen1 = self.graph.add_screen("fp1", "Screen 1", mode="full")
        walker = Walker(self.graph, scanner=scanner, interaction=NullInteractionEngine())
        pipeline = Pipeline(
            window_info=None,
            scanner=scanner,
            graph=self.graph,
            walker=walker,
            interaction=NullInteractionEngine(),
            wait_seconds=0.0,
            config={
                "hardening": {
                    "retries": {"max_retries": 2, "retry_delay": 0.01, "max_retries_per_error": 2},
                    "timeouts": {"ocr_seconds": 5, "step_seconds": 5}
                }
            }
        )
        
        with self.assertRaises(TransientOCRFailureError):
            pipeline.run(max_iterations=1)
        
        # 1 initial + 2 retries = 3 attempts
        self.assertEqual(scanner.count, 3)

    def test_pipeline_timeout(self):
        class SlowScanner:
            def scan_screen(self, window_info):
                time.sleep(1)
                return {"status": "ok", "graph": {"screen_id": "screen1"}, "fingerprint": "fp1", "ocr_text": "text", "elements": []}

        scanner = SlowScanner()
        screen1 = self.graph.add_screen("fp1", "Screen 1", mode="full")
        
        walker = Walker(self.graph, scanner=scanner, interaction=NullInteractionEngine())
        pipeline = Pipeline(
            window_info=None,
            scanner=scanner,
            graph=self.graph,
            walker=walker,
            interaction=NullInteractionEngine(),
            wait_seconds=0.0,
            config={
                "hardening": {
                    "retries": {"max_retries": 0, "retry_delay": 0.1},
                    "timeouts": {"ocr_seconds": 0.1, "step_seconds": 0.1}
                }
            }
        )
        
        with self.assertRaises(TimeoutError):
            pipeline.run(max_iterations=1)


if __name__ == "__main__":
    unittest.main()
