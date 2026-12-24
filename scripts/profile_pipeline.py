import cProfile
import pstats
import io
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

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

class TestProfiling(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "graph.sqlite")
        self.graph = GraphManager(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_profile_pipeline_run(self):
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
            wait_seconds=0.01, # small wait to simulate time passing
            max_iterations=5,
        )

        pr = cProfile.Profile()
        pr.enable()
        pipeline.run(max_iterations=5)
        pr.disable()

        s = io.StringIO()
        ps = pstats.Stats(pr, stream=s).sort_stats('cumulative')
        ps.print_stats()
        print(s.getvalue())
        
        # Save profile results to a file for inspection if needed
        with open("pipeline_profile.txt", "w") as f:
            f.write(s.getvalue())

if __name__ == "__main__":
    unittest.main()
