import json
import unittest
import os
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.crawler import crawl, ClickTarget
from src.capture import RunContext
from src.window import WindowInfo
from src.ocr import OCRResult

class TestCrawlerResumption(unittest.TestCase):
    def setUp(self):
        self.base_dir = Path(os.getcwd())
        self.run_dir = self.base_dir / "data" / "runs" / "test_run"
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.shots_dir = self.run_dir / "shots"
        self.shots_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.run_dir / "manifest.json"
        self.ctx = RunContext("test_run", self.run_dir, self.shots_dir, self.manifest_path)
        self.window = WindowInfo(hwnd=123, pid=456, title="Test Window", rect=(0, 0, 800, 600))
        self.config = {
            "capture": {
                "max_steps": 10,
                "max_depth": 2,
                "click_delay_seconds": 0.0,
                "dry_run": False
            },
            "ocr": {"min_confidence": 10},
            "crawler": {"max_label_length": 20}
        }
        self.manifest = {
            "run_id": "test_run",
            "status": "running",
            "steps": []
        }

    def tearDown(self):
        import shutil
        if self.run_dir.exists():
            shutil.rmtree(self.run_dir)

    @patch("src.crawler.make_step")
    @patch("src.crawler.capture_window")
    @patch("src.crawler.recognize")
    @patch("src.crawler.file_hash")
    @patch("src.crawler.is_blank_capture")
    @patch("src.crawler.perform_click")
    @patch("src.crawler.add_step")
    @patch("src.crawler.finish_run")
    @patch("src.crawler.collect_targets")
    @patch("src.crawler.find_template_regions")
    @patch("src.crawler.load_deny_templates")
    @patch("src.crawler.pyautogui.press")
    def test_resumption_flow(
        self,
        mock_press,
        mock_load_deny,
        mock_find_regions,
        mock_collect,
        mock_finish,
        mock_add_step,
        mock_click,
        mock_is_blank,
        mock_hash,
        mock_recognize,
        mock_capture,
        mock_make_step
    ):
        # Setup mocks
        dummy_path = self.shots_dir / "step_0.png"
        dummy_path.touch()
        mock_capture.return_value = dummy_path
        mock_hash.side_effect = ["hash_0", "hash_1"]
        mock_is_blank.return_value = False
        mock_recognize.return_value = OCRResult("", (), (800, 600), "gray", 3, 11, "en")
        mock_load_deny.return_value = []
        mock_find_regions.return_value = []
        
        mock_make_step.side_effect = lambda seq, sid, path, ctx, **kwargs: {
            "seq": seq,
            "screen_id": sid,
            "image": str(path),
            "image_hash": "hash",
            "click": None,
            "ocr_preview": None,
            "captured_at": "now"
        }
        mock_add_step.side_effect = lambda ctx, manifest, step: manifest["steps"].append(step)

        # 1. First Run (Simulated Crash)
        # We crash when pyautogui.press is called (after child added to queue)
        mock_press.side_effect = RuntimeError("Simulated Crash")

        # Create a target to click
        target_1 = ClickTarget(x=100, y=100, label="Button 1", source="ocr", confidence=100)
        mock_collect.side_effect = [
            [target_1],  # For base screen
        ]
        mock_click.return_value = True

        self.config["capture"]["max_steps"] = 5

        with self.assertRaises(RuntimeError) as cm:
            crawl(self.ctx, self.manifest, self.window, self.config)
        
        self.assertEqual(str(cm.exception), "Simulated Crash")

        # Verify checkpoint created due to crash
        checkpoint_path = self.run_dir / "crawler_checkpoint.json"
        self.assertTrue(checkpoint_path.exists(), "Checkpoint should exist after crash")
        
        with open(checkpoint_path, "r", encoding="utf-8") as f:
            checkpoint = json.load(f)
            print(f"DEBUG: checkpoint queue: {checkpoint['queue']}")
    
        # The queue should contain the child target.
        self.assertTrue(any("button_1" in q[0] for q in checkpoint["queue"]), "Queue should contain the child target")

        # 2. Second Run (Resumed)
        self.manifest["resumed"] = True
        
        # Clear mocks and re-setup
        mock_collect.reset_mock()
        mock_capture.reset_mock()
        mock_hash.reset_mock()
        mock_hash.side_effect = None
        mock_is_blank.reset_mock()
        mock_recognize.reset_mock()
        mock_click.reset_mock()
        mock_add_step.reset_mock()
        mock_finish.reset_mock()
        mock_make_step.reset_mock()
        mock_press.reset_mock()
        mock_press.side_effect = None

        mock_add_step.side_effect = lambda ctx, manifest, step: manifest["steps"].append(step)
        mock_make_step.side_effect = lambda seq, sid, path, ctx, **kwargs: {
            "seq": seq,
            "screen_id": sid,
            "image": str(path),
            "image_hash": "hash",
            "click": None,
            "ocr_preview": None,
            "captured_at": "now"
        }

        def capture_side_effect_2(ctx, window, filename, config):
            p = self.shots_dir / filename
            p.touch()
            return p
            
        mock_capture.side_effect = capture_side_effect_2
        mock_hash.return_value = "hash_resumed"
        mock_is_blank.return_value = False
        mock_recognize.return_value = OCRResult("", (), (800, 600), "gray", 3, 11, "en")

        # We expect the first thing in queue to be the child from before.
        # So mock_collect should be called for that child.
        mock_collect.side_effect = [
            [ClickTarget(x=200, y=200, label="Button 2", source="ocr", confidence=100)], # For the resumed child
            [], # For the next child
        ]
        mock_click.return_value = True

        self.config["capture"]["max_steps"] = 10
        crawl(self.ctx, self.manifest, self.window, self.config)

        # Check if it used the checkpointed queue.
        capture_calls = mock_capture.call_args_list
        found_resumed = False
        for call in capture_calls:
            if "base_button_1" in call.args[2]:
                found_resumed = True
                break
        
        self.assertTrue(found_resumed, f"Expected to see resumed child_id in capture calls, but got {[c.args[2] for c in capture_calls]}")

if __name__ == "__main__":
    unittest.main()
