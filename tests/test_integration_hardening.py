import pytest
import sqlite3
import time
from pathlib import Path
from unittest.mock import MagicMock, patch
from src.pipeline import Pipeline
from src.scanner import ScannerEngine
from src.graph_manager import GraphManager
from src.window import WindowInfo
from src.capture import RunContext
import numpy as np
from PIL import Image

def test_pipeline_interact_timeout(tmp_path):
    """Verify that Pipeline respects step_timeout during interaction."""
    from src.interaction import NullInteractionEngine
    
    window_info = WindowInfo(hwnd=123, title="Test", rect=(0,0,100,100), pid=456)
    mock_scanner = MagicMock()
    mock_graph = MagicMock()
    mock_walker = MagicMock()
    mock_interaction = MagicMock()
    
    # Mock scanner to return a valid scan
    mock_scanner.scan_screen.return_value = {
        "status": "ok",
        "fingerprint": "fp1",
        "ocr_text": "test",
        "elements": [{"label": "btn", "rect": "0,0,10,10", "type": "text", "confidence": 1.0}],
        "graph": {"screen_id": "s1"}
    }
    
    # Mock walker to return a target
    mock_walker.get_next_action.return_value = MagicMock(element_id="el1", target_screen_id="s2")
    
    # Mock interaction to be slow - Pipeline.interact calls walker.execute_action
    def slow_execute_action(*args, **kwargs):
        time.sleep(2.0)
        return {"executed": True}
    
    mock_walker.execute_action.side_effect = slow_execute_action
    mock_interaction.is_safe.return_value = True
    
    config = {
        "hardening": {
            "retries": {"max_retries": 0, "retry_delay": 0.1},
            "timeouts": {"ocr_seconds": 5.0, "step_seconds": 0.5}
        }
    }
    
    pipeline = Pipeline(
        window_info=window_info,
        scanner=mock_scanner,
        graph=mock_graph,
        walker=mock_walker,
        interaction=mock_interaction,
        config=config,
        wait_seconds=0.0
    )
    
    with pytest.raises(TimeoutError):
        pipeline.run(max_iterations=1)

def test_integrated_idempotency_scan_loop(tmp_path):
    """Verify that ScannerEngine + GraphManager integrated loop is idempotent."""
    db_path = tmp_path / "test_integrated.sqlite"
    shots_dir = tmp_path / "shots"
    shots_dir.mkdir()
    
    config = {
        "scanner": {
            "db_path": str(db_path),
            "shots_dir": str(shots_dir),
            "min_confidence": 0.5,
            "dry_run": False
        }
    }
    
    gm = GraphManager(str(db_path))
    scanner = ScannerEngine(config=config, graph=gm)
    
    window_info = WindowInfo(hwnd=123, title="Test", rect=(0,0,100,100), pid=456)
    
    # Create a dummy image to be captured
    dummy_img_path = tmp_path / "dummy.png"
    img = Image.new('RGB', (100, 100), color = 'red')
    img.save(dummy_img_path)
    
    # Mock capture_window to return the same image path every time
    with patch("src.scanner.capture_window", return_value=str(dummy_img_path)):
        with patch("src.scanner.is_blank_capture", return_value=False):
            # We need to make sure recognize returns something consistent
            with patch("src.scanner.recognize") as mock_recognize:
                mock_ocr = MagicMock()
                mock_ocr.text = "test ocr text"
                # Mocking words to be consistent
                class MockWord:
                    def __init__(self, text, conf, left, top, width, height, block, line):
                        self.text = text
                        self.conf = conf
                        self.left = left
                        self.top = top
                        self.width = width
                        self.height = height
                        self.block = block
                        self.line = line
                
                mock_ocr.words = [
                    MockWord("btn1", 100, 10, 10, 20, 20, 0, 0),
                    MockWord("btn2", 100, 40, 40, 20, 20, 0, 1)
                ]
                mock_recognize.return_value = mock_ocr
                
                # First scan
                res1 = scanner.scan_screen(window_info)
                assert res1["status"] == "ok"
                assert res1["graph"]["screen_created"] is True
                assert res1["graph"]["elements_added"] == 2
                
                screen_id = res1["graph"]["screen_id"]
                
                # Second scan (identical)
                res2 = scanner.scan_screen(window_info)
                assert res2["status"] == "ok"
                assert res2["graph"]["screen_created"] is False
                assert res2["graph"]["elements_added"] == 0
                assert res2["graph"]["screen_id"] == screen_id
                
                # Third scan (different text, should create new screen if fingerprint changes)
                # But let's just check that for the SAME text it doesn't duplicate.
                res3 = scanner.scan_screen(window_info)
                assert res3["graph"]["elements_added"] == 0

    # Verify database integrity
    with gm._db() as conn:
        conn.row_factory = sqlite3.Row
        screen_count = conn.execute("SELECT count(*) FROM screens").fetchone()[0]
        element_count = conn.execute("SELECT count(*) FROM elements").fetchone()[0]
        
        assert screen_count == 1
        assert element_count == 2

if __name__ == "__main__":
    pytest.main()
