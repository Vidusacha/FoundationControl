import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from src.crawler import crawl
from src.capture import RunContext

class TestCrawlerThrottle(unittest.TestCase):
    @patch("src.crawler.capture_window")
    @patch("src.crawler.file_hash")
    @patch("src.crawler.make_step")
    @patch("src.crawler.add_step")
    @patch("src.crawler.is_blank_capture")
    @patch("src.crawler.recognize")
    @patch("src.crawler.perform_click")
    def test_crawl_smoke_with_throttle(self, mock_click, mock_recognize, mock_is_blank, mock_add_step, mock_make_step, mock_hash, mock_capture):
        # Mocking everything needed for a single step crawl
        ctx = MagicMock(spec=RunContext)
        ctx.run_id = "test_run"
        ctx.root = Path("data")
        ctx.shots_dir = Path("data/shots")
        ctx.manifest_path = Path("data/manifest.json")
        ctx.telemetry = None
        
        manifest = {"steps": [], "game": {}}
        window = MagicMock()
        window.rect = (0, 0, 100, 100)
        window.hwnd = 123
        window.pid = 456
        window.title = "Test Window"
        
        config = {
            "capture": {
                "max_steps": 1,
                "click_delay_seconds": 0.1,
                "dry_run": True
            }
        }
        
        mock_capture.return_value = Path("data/test_shot.png")
        mock_hash.return_value = "hash123"
        mock_is_blank.return_value = False
        mock_recognize.return_value = MagicMock(text="", words=[], image_size=(100, 100))
        
        # Should not crash when calling with throttle_factor
        result = crawl(ctx, manifest, window, config, throttle_factor=2.0)
        self.assertEqual(result["status"], "ok_dry_run")

if __name__ == "__main__":
    unittest.main()
