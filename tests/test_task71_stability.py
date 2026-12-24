import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from src.crawler import crawl
from src.capture import RunContext

class TestTask71Stability(unittest.TestCase):
    def setUp(self):
        self.ctx = MagicMock(spec=RunContext)
        self.ctx.run_id = "test_run"
        self.ctx.root = Path("data")
        self.ctx.shots_dir = Path("data/shots")
        self.ctx.manifest_path = Path("data/manifest.json")
        self.ctx.telemetry = MagicMock()
        
        self.manifest = {"steps": [], "game": {}}
        # Use actual values for window to avoid JSON serialization issues
        self.window = MagicMock()
        self.window.rect = (0, 0, 100, 100)
        self.window.hwnd = 123
        self.window.pid = 456
        self.window.title = "Test Window"
        
        self.config = {
            "capture": {
                "max_steps": 1,
                "click_delay_seconds": 0.1,
                "dry_run": True
            }
        }

        # Ensure data directory exists for tests
        Path("data/shots").mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        # Clean up dummy files
        for f in Path("data").glob("*.png"):
            f.unlink()
        if Path("data/manifest.json").exists():
            Path("data/manifest.json").unlink()

    @patch("src.crawler.capture_window")
    @patch("src.crawler.recognize")
    @patch("src.crawler.find_template_regions")
    @patch("src.crawler.collect_targets")
    @patch("src.crawler.file_hash")
    def test_crawl_continues_on_capture_error(self, mock_hash, mock_collect, mock_find, mock_recognize, mock_capture):
        # Setup: first capture fails, second succeeds
        # We need to create valid images so that is_blank_capture doesn't fail with UnidentifiedImageError
        # if the mock_capture returns them.
        
        mock_capture.side_effect = [
            OSError("screen grab failed"),
            Path("data/shot1.png"),
            Path("data/shot2.png")
        ]
        
        from PIL import Image
        Image.new('RGB', (10, 10)).save("data/shot1.png")
        Image.new('RGB', (10, 10)).save("data/shot2.png")

        mock_hash.return_value = "hash"
        mock_recognize.return_value = MagicMock(words=[], image_size=(100, 100))
        mock_find.return_value = []
        mock_collect.return_value = [] # No targets to avoid infinite loop or complex recursion
    
        # Run crawl
        result = crawl(self.ctx, self.manifest, self.window, self.config)
        self.assertEqual(result["status"], "ok_dry_run")
        # Should not crash and should have recorded the error in warnings
        self.assertTrue(any("capture_failed" in w for w in self.manifest.get("warnings", [])))
        # Telemetry should have been called
        self.ctx.telemetry.emit.assert_any_call("error", run_id="test_run", data={"type": "capture_error", "error": "screen grab failed"})

    @patch("src.crawler.capture_window")
    @patch("src.crawler.recognize")
    @patch("src.crawler.find_template_regions")
    @patch("src.crawler.collect_targets")
    @patch("src.crawler.file_hash")
    @patch("src.crawler.perform_click")
    def test_crawl_continues_on_child_capture_error(self, mock_click, mock_hash, mock_collect, mock_find, mock_recognize, mock_capture):
        # Setup: base capture succeeds, but child capture fails
        from PIL import Image
        base_path = Path("data/base.png")
        Image.new('RGB', (10, 10)).save(base_path)
        
        mock_capture.side_effect = [
            base_path,
            OSError("child grab failed")
        ]
    
        mock_hash.return_value = "hash"
        mock_recognize.return_value = MagicMock(words=[], image_size=(100, 100))
        mock_find.return_value = []
    
        # Mock a target that will trigger a child capture
        target = MagicMock()
        target.x = 10
        target.y = 10
        target.label = "test_button"
        target.source = "ocr"
        target.confidence = 100
        target.key = "test_button_key"
        mock_collect.return_value = [target]

        # Disable dry_run to allow child capture to run
        self.config["capture"]["dry_run"] = False
        # Increase max_steps to ensure the loop doesn't break before child capture
        self.config["capture"]["max_steps"] = 2
    
        # Run crawl
        result = crawl(self.ctx, self.manifest, self.window, self.config)
        self.assertEqual(result["status"], "ok")
        # Should have recorded the child error in warnings
        self.assertTrue(any("child_capture_failed" in w for w in self.manifest.get("warnings", [])))
        # Telemetry should have been called for child error
        self.ctx.telemetry.emit.assert_any_call("error", run_id="test_run", data={"type": "child_capture_error", "error": "child grab failed"})

if __name__ == "__main__":
    unittest.main()
