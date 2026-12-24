import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.walker import Walker, SafetyStop
from src.interaction import PyAutoGuiInteractionEngine
from src.graph_manager import GraphManager
import tempfile
import os

class FakeScanner:
    def __init__(self, screen_id, element_id=None):
        self.screen_id = screen_id
        self.element_id = element_id
        self.called = False

    def scan_screen(self, window_info):
        self.called = True
        element_dict = {"element_id": self.element_id} if self.element_id else {}
        return {
            "graph": {
                "screen_id": self.screen_id,
                "elements": [element_dict] if self.element_id else []
            }
        }

class TestSafetyIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "graph.sqlite")
        self.graph = GraphManager(self.db_path)
        self.manifest = {"blocked_targets": []}
        self.config = {"ocr": {"min_confidence": 40}}
        self.window_info = MagicMock()

    def tearDown(self):
        self.tmp.cleanup()

    @patch("pyautogui.screenshot")
    @patch("src.ocr.recognize")
    @patch("pyautogui.click")
    def test_run_exploration_loop_blocks_denied_word(self, mock_click, mock_recognize, mock_screenshot):
        from src.ocr import OCRResult, Word
        import PIL.Image

        # 1. Setup Graph & Scanner
        screen_id = "screen1"
        element_id = "bad_button"
        screen_fp = "fp1"
        screen_id = self.graph.add_screen(screen_fp, mode="full")
        
        element_rect = "100,100,50,50"
        el_id = self.graph.add_element(
            screen_id=screen_id,
            label="Bad Button",
            rect=element_rect,
            element_type="button",
            confidence=0.9,
        )
        
        # Add transition so Walker has something to do
        self.graph.add_transition(
            from_screen_id=screen_id,
            to_screen_id=screen_id, # loop for testing
            element_id=el_id,
            action_type="click",
        )
        
        # We need to make sure the scanner returns the correct screen
        # but FakeScanner is very simple. Let's refine it or use a mock.
        scanner = MagicMock()
        scanner.scan_screen.return_value = {
            "graph": {"screen_id": screen_id},
            "fingerprint": screen_fp,
            "ocr_text": "some text",
            "elements": [{"element_id": el_id}]
        }
        # We also need to make sure GraphManager.get_element works
        # but it uses the DB. So we must use the real graph.
        
        # Mocking the element retrieval in Walker might be hard if it uses the real graph.
        # Let's ensure the element is actually in the DB.
        # (Already done via self.graph.add_element)

        # 2. Setup OCR to return a denied word
        mock_word = Word(text="exit", conf=100, left=0, top=0, width=10, height=10)
        mock_recognize.return_value = OCRResult(
            text="exit",
            words=(mock_word,),
            image_size=(80, 40),
            preprocess="gray",
            scale=1,
            psm=11,
            lang="eng"
        )
        
        mock_img = PIL.Image.new("RGB", (80, 40))
        mock_screenshot.return_value = mock_img

        # 3. Run Walker
        interaction = PyAutoGuiInteractionEngine()
        walker = Walker(self.graph, scanner=scanner, interaction=interaction)
        
        # We use max_iterations=1 to prevent infinite loop
        results = walker.run_exploration_loop(
            window_info=self.window_info,
            max_iterations=1,
            manifest=self.manifest,
            config=self.config
        )

        # 4. Verify
        self.assertEqual(len(results), 1)
        execution = results[0]["execution"]
        self.assertEqual(execution["executed"], False)
        self.assertTrue(execution["reason"].startswith("denied:"))
        
        # Check manifest
        self.assertEqual(len(self.manifest["blocked_targets"]), 1)
        self.assertEqual(self.manifest["blocked_targets"][0]["element_id"], el_id)
        
        mock_click.assert_not_called()

if __name__ == "__main__":
    unittest.main()
