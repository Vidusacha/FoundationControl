import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.capture import RunContext
from src.crawler import ClickTarget, block_reason, crawl, ocr_targets
from src.ocr import OCRResult, Word


class TestCrawlerFiltering(unittest.TestCase):
    def test_ocr_targets_filters_short_noise_and_numeric_units(self):
        words = [
            Word(text="i!", left=100, top=100, width=20, height=20, conf=95),
            Word(text="id", left=150, top=100, width=20, height=20, conf=95),
            Word(text="25.12K", left=200, top=100, width=50, height=20, conf=95),
            Word(text="Fleet", left=300, top=120, width=60, height=24, conf=90),
            Word(text="Research", left=400, top=120, width=80, height=24, conf=88),
        ]
        ocr_result = OCRResult(
            text="",
            words=words,
            image_size=(800, 600),
            preprocess="gray",
            scale=3,
            psm=11,
            lang="eng",
        )
        config = {
            "ocr": {"min_confidence": 65},
            "crawler": {"min_label_length": 3, "min_alpha_chars": 2, "title_bar_height": 45},
        }
        targets = ocr_targets("dummy.png", (0, 0, 800, 600), config, ocr_result=ocr_result)
        labels = [t.label for t in targets]
        self.assertEqual(labels, ["Fleet", "Research"])

    def test_block_reason_uses_safety_deny_words_and_default_exit_words(self):
        config = {"safety": {"deny_words": ["purchas"]}}
        self.assertIsNotNone(block_reason(ClickTarget(10, 10, "Exit Game", "ocr"), config, []))
        self.assertIsNotNone(block_reason(ClickTarget(10, 10, "Purchase", "ocr"), config, []))
        self.assertIsNone(block_reason(ClickTarget(10, 10, "Fleet", "ocr"), config, []))

    @patch("src.crawler.pyautogui.press")
    @patch("src.crawler.time.sleep")
    @patch("src.crawler.capture_window")
    @patch("src.crawler.file_hash")
    @patch("src.crawler.make_step")
    @patch("src.crawler.add_step")
    @patch("src.crawler.is_blank_capture")
    @patch("src.crawler.recognize")
    @patch("src.crawler.perform_click")
    def test_back_key_not_pressed_when_screen_unchanged(
        self,
        mock_click,
        mock_recognize,
        mock_is_blank,
        mock_add_step,
        mock_make_step,
        mock_hash,
        mock_capture,
        _mock_sleep,
        mock_press,
    ):
        ctx = MagicMock(spec=RunContext)
        ctx.run_id = "test_run"
        ctx.root = Path("data")
        ctx.shots_dir = Path("data/shots")
        ctx.manifest_path = Path("data/manifest.json")
        ctx.telemetry = None

        manifest = {"steps": [], "game": {}}
        window = MagicMock()
        window.rect = (0, 0, 800, 600)
        window.hwnd = 123
        window.pid = 456
        window.title = "Foundation Galactic Frontier"

        config = {
            "capture": {
                "max_steps": 2,
                "click_delay_seconds": 0.0,
                "dry_run": False,
                "back_key": "esc",
            }
        }
        mock_capture.return_value = Path("data/test_shot.png")
        mock_hash.return_value = "same_hash"
        mock_is_blank.return_value = False
        mock_click.return_value = True
        mock_make_step.side_effect = lambda seq, sid, p, c, click=None: {"seq": seq, "screen_id": sid, "image": str(p)}
        mock_recognize.return_value = OCRResult(
            text="Fleet",
            words=[Word(text="Fleet", left=100, top=100, width=50, height=20, conf=90)],
            image_size=(800, 600),
            preprocess="gray",
            scale=3,
            psm=11,
            lang="eng",
        )

        crawl(ctx, manifest, window, config)
        mock_press.assert_not_called()


if __name__ == "__main__":
    unittest.main()
