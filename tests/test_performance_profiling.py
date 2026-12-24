import unittest
import time
import tempfile
import cProfile
import pstats
import io
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.graph_manager import GraphManager
from src.pipeline import Pipeline
from src.scanner import ScannerEngine
from src.ocr import preprocess_image
from src.sheets import SheetsPublisher
from src.interaction import NullInteractionEngine
from src.walker import Walker

class TestPerformanceProfiling(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "perf_graph.sqlite")
        self.graph = GraphManager(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_baseline_single_scan(self):
        """
        Requirement: Establish performance baselines for a single scan (OCR + Graph Update).
        """
        print("\n--- Baseline Single Scan ---")
        # We'll mock the expensive parts to get a clean baseline of the logic flow
        # or actually run it if we want real numbers. Real numbers are better.
        # However, running real OCR might be slow and depend on environment.
        # Let's try to mock OCR for the baseline of the 'pipeline' flow, 
        # and then have a separate test for real OCR.
        
        scanner = MagicMock()
        scanner.scan_screen.return_value = {"graph": {"screen_id": "s1"}}
        
        # Setup graph
        screen_id = self.graph.add_screen("s1", "Test Screen", mode="full")
        
        # Mocking scanner to return a result that looks like it came from OCR
        # In a real scan, scanner.scan_screen would return OCR results.
        
        pipeline = Pipeline(
            window_info=None,
            scanner=scanner,
            graph=self.graph,
            walker=Walker(self.graph, scanner=scanner, interaction=NullInteractionEngine()),
            interaction=NullInteractionEngine(),
            wait_seconds=0.0,
            max_iterations=1
        )

        start_time = time.perf_counter()
        pipeline.run(max_iterations=1)
        end_time = time.perf_counter()
        
        duration = end_time - start_time
        print(f"Single scan pipeline loop took: {duration:.4f}s")
        self.assertLess(duration, 1.0) # Should be very fast if mocked

    def test_graph_manager_sqlite_performance(self):
        """
        Requirement: Profile `GraphManager` SQLite performance with large element/screen counts.
        """
        print("\n--- GraphManager SQLite Performance ---")
        num_screens = 50
        elements_per_screen = 100
        
        start_time = time.perf_counter()
        
        screen_ids = []
        for i in range(num_screens):
            sid = self.graph.add_screen(f"s{i}", f"Screen {i}", mode="full")
            screen_ids.append(sid)
            
            for j in range(elements_per_screen):
                self.graph.add_element(
                    screen_id=sid,
                    label=f"Elem {j}",
                    rect=f"{j},0,10,10",
                    element_type="test",
                    confidence=0.9
                )
        
        end_time = time.perf_counter()
        duration = end_time - start_time
        print(f"Inserted {num_screens} screens and {num_screens * elements_per_screen} elements in: {duration:.4f}s")
        print(f"Avg per element: {duration / (num_screens * elements_per_screen):.6f}s")
        
        # Perform some queries
        start_time = time.perf_counter()
        for sid in screen_ids:
            elements = self.graph.get_elements_for_screen(sid)
            self.assertEqual(len(elements), elements_per_screen)
        end_time = time.perf_counter()
        print(f"Queried {num_screens} screens in: {end_time - start_time:.4f}s")

    def test_pipeline_overhead(self):
        """
        Requirement: Measure `Pipeline` overhead during high-frequency scan/interaction loops.
        """
        print("\n--- Pipeline Overhead ---")
        num_iterations = 100
        
        # Mock scanner to be very fast
        scanner = MagicMock()
        scanner.scan_screen.return_value = {"graph": {"screen_id": "s1"}}
        self.graph.add_screen("s1", "Test", mode="full")
        
        pipeline = Pipeline(
            window_info=None,
            scanner=scanner,
            graph=self.graph,
            walker=Walker(self.graph, scanner=scanner, interaction=NullInteractionEngine()),
            interaction=NullInteractionEngine(),
            wait_seconds=0.0,
            max_iterations=0 # We will control it via run
        )

        start_time = time.perf_counter()
        pipeline.run(max_iterations=num_iterations)
        end_time = time.perf_counter()
        
        duration = end_time - start_time
        print(f"Pipeline ran {num_iterations} iterations in: {duration:.4f}s")
        print(f"Avg per iteration: {duration / num_iterations:.6f}s")

    def test_ocr_and_sheets_bottlenecks(self):
        """
        Requirement: Identify bottlenecks in `OCR` processing and `SheetsPublisher` (network/IO).
        """
        print("\n--- OCR and SheetsPublisher Profiling ---")
        
        # Since we can't easily do real OCR here without Tesseract installed and configured properly
        # and it might be slow, we will profile the preprocessing part which is usually a bottleneck.
        # For SheetsPublisher, we'll use a mock or a local file-based one if available.
        
        from PIL import Image
        import numpy as np
        
        # Create a dummy image
        img = Image.fromarray(np.uint8(np.random.rand(1080, 1920, 3) * 255))
        
        print("Profiling Image Preprocessing...")
        start_time = time.perf_counter()
        for _ in range(10):
            preprocess_image(img, mode="gray", scale=3)
        end_time = time.perf_counter()
        print(f"Preprocessing 10 images (1080p) took: {end_time - start_time:.4f}s")

        print("Profiling SheetsPublisher (Mocked IO)...")
        publisher = SheetsPublisher({}) # Assuming it takes some config
        # We'll mock the actual network call if it exists
        with patch.object(SheetsPublisher, 'publish_system_metrics', return_value={}) as mocked_publish:
            start_time = time.perf_counter()
            for i in range(50):
                publisher.publish_system_metrics([{"metric": i}])
            end_time = time.perf_counter()
            print(f"Published 50 items (mocked) in: {end_time - start_time:.4f}s")

    def test_profiler_integration(self):
        """
        Requirement: Verify that the profiler correctly collects metrics during a run.
        """
        print("\n--- Profiler Integration Test ---")
        from src.profiler import PerformanceProfiler
        from src.capture import create_run
        from src.pipeline import Pipeline
        
        import tempfile
        import shutil
        
        test_dir = Path(tempfile.mkdtemp())
        try:
            config = {
                "capture": {"out_dir": str(test_dir)},
                "ocr": {"preprocess": "gray", "scale": 1}
            }
            
            # We need to mock scanner and walker for a quick test
            scanner = MagicMock()
            scanner.scan_screen.return_value = {"status": "ok", "graph": {"screen_id": "s1"}}
            
            graph = GraphManager(str(test_dir / "test.sqlite"))
            
            # Create a dummy RunContext with profiler
            profiler = PerformanceProfiler(test_dir, interval=0.1)
            ctx, manifest = create_run(config, telemetry=None, profiler=profiler)
            
            pipeline = Pipeline(
                window_info=MagicMock(),
                scanner=scanner,
                graph=graph,
                walker=MagicMock(),
                interaction=MagicMock(),
                manifest=manifest,
                config=config,
                profiler=profiler
            )
            
            pipeline.run(max_iterations=3)
            
            self.assertTrue(profiler.get_report_path().exists())
            summary = profiler.summary()
            print(summary)
            self.assertIn("Performance Profiling Summary", summary)
            self.assertIn("Samples: 3", summary) # because run calls it once per iteration
            
        finally:
            shutil.rmtree(test_dir)

