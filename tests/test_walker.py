import tempfile
import unittest
from pathlib import Path

from src.graph_manager import GraphManager
from src.interaction import NullInteractionEngine
from src.walker import SafetyStop, Walker


class FakeScanner:
    def __init__(self, screen_ids):
        self.screen_ids = list(screen_ids)
        self.index = 0

    def scan_screen(self, window_info):
        if self.index >= len(self.screen_ids):
            return {"graph": {"screen_id": None}}
        value = {"graph": {"screen_id": self.screen_ids[self.index]}}
        self.index += 1
        return value


class TestWalker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "graph.sqlite")
        self.graph = GraphManager(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_get_next_action_shortest_path(self):
        screen1 = self.graph.add_screen("fp1", "Screen 1", mode="full")
        screen2 = self.graph.add_screen("fp2", "Screen 2", mode="full")
        self.graph.add_transition(
            from_screen_id=screen1,
            to_screen_id=screen2,
            element_id=None,
            action_type="move",
        )
        walker = Walker(self.graph, scanner=None)
        target = walker.get_next_action(screen1, policy="shortest_path")
        self.assertIsNotNone(target)
        self.assertEqual(target.target_screen_id, screen2)
        self.assertIsNone(target.element_id)

    def test_run_exploration_loop_with_mock_scanner(self):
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

        scanner = FakeScanner([screen1, screen2])
        walker = Walker(self.graph, scanner=scanner, interaction=NullInteractionEngine())
        results = walker.run_exploration_loop(
            window_info=None,
            duration_seconds=1.0,
            wait_seconds=0.0,
            max_iterations=2,
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["target"].element_id, element_id)
        self.assertEqual(results[0]["target"].target_screen_id, screen2)
        self.assertFalse(results[0]["execution"]["executed"])
        self.assertIn("interaction disabled", results[0]["execution"]["reason"])

    def test_safety_stop_prevents_loop(self):
        stop = SafetyStop(path=str(Path(self.tmp.name) / "stop"))
        stop.request()
        walker = Walker(self.graph, scanner=None, stop=stop)
        self.assertTrue(stop.check())
        results = walker.run_exploration_loop(window_info=None, duration_seconds=1.0)
        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()
