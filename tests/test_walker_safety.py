import unittest
from unittest.mock import MagicMock
from src.walker import Walker, WalkerTarget
from src.interaction import InteractionEngine

class MockSafetyInteractionEngine(InteractionEngine):
    def execute(self, element_id, window_info, element=None, manifest=None, config=None):
        if manifest is None or config is None:
            return {"executed": False, "reason": "missing context"}
        
        denied = manifest.get("denied_ids", [])
        if element_id in denied:
            return {"executed": False, "reason": "denied target", "element_id": element_id}
        
        return {"executed": True, "element_id": element_id}

class TestWalkerSafety(unittest.TestCase):
    def setUp(self):
        self.mock_graph = MagicMock()
        self.mock_scanner = MagicMock()
        self.interaction = MockSafetyInteractionEngine()
        self.walker = Walker(self.mock_graph, self.mock_scanner, interaction=self.interaction)
        self.manifest = {"denied_ids": ["bad_el"]}
        self.config = {"some": "config"}

    def test_run_exploration_loop_passes_context(self):
        # Setup scanner to return one screen
        self.mock_scanner.scan_screen.return_value = {"graph": {"screen_id": "s1"}}
        # Setup graph to have one transition to 'bad_el'
        self.mock_graph.get_transitions.return_value = [{"to_screen_id": "s2", "element_id": "bad_el"}]
        self.mock_graph.get_screen.return_value = {"id": "s2"}
        self.mock_graph.get_element.return_value = {"id": "bad_el"}

        # Run loop with manifest and config
        results = self.walker.run_exploration_loop(
            window_info={},
            duration_seconds=0.1,
            max_iterations=1,
            manifest=self.manifest,
            config=self.config
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["execution"]["reason"], "denied target")

    def test_run_exploration_loop_uses_stored_context(self):
        # Setup walker with stored context
        self.walker.manifest = self.manifest
        self.walker.config = self.config

        # Setup scanner
        self.mock_scanner.scan_screen.return_value = {"graph": {"screen_id": "s1"}}
        self.mock_graph.get_transitions.return_value = [{"to_screen_id": "s2", "element_id": "good_el"}]
        self.mock_graph.get_screen.return_value = {"id": "s2"}
        self.mock_graph.get_element.return_value = {"id": "good_el"}

        # Run loop WITHOUT passing manifest/config
        results = self.walker.run_exploration_loop(
            window_info={},
            duration_seconds=0.1,
            max_iterations=1
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["execution"]["executed"], True)

    def test_run_exploration_loop_fails_without_context(self):
        # Setup scanner
        self.mock_scanner.scan_screen.return_value = {"graph": {"screen_id": "s1"}}
        self.mock_graph.get_transitions.return_value = [{"to_screen_id": "s2", "element_id": "good_el"}]
        self.mock_graph.get_screen.return_value = {"id": "s2"}
        self.mock_graph.get_element.return_value = {"id": "good_el"}

        # Run loop WITHOUT manifest/config AND walker doesn't have them
        self.walker.manifest = None
        self.walker.config = None

        results = self.walker.run_exploration_loop(
            window_info={},
            duration_seconds=0.1,
            max_iterations=1
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["execution"]["reason"], "missing context")

if __name__ == "__main__":
    unittest.main()
