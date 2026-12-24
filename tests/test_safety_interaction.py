import unittest
from unittest.mock import MagicMock, patch
from src.interaction import PyAutoGuiInteractionEngine, parse_rect
from src.walker import WalkerTarget

class TestSafetyInteraction(unittest.TestCase):
    def setUp(self):
        self.engine = PyAutoGuiInteractionEngine()
        self.manifest = {"blocked_targets": []}
        self.config = {"ocr": {"min_confidence": 40}}
        self.window_info = MagicMock()
        self.element = {
            "rect": "100,100,50,50"
        }
        self.element_id = "test_element"

    @patch("pyautogui.screenshot")
    @patch("src.ocr.recognize")
    @patch("pyautogui.click")
    def test_deny_list_blocks_click(self, mock_click, mock_recognize, mock_screenshot):
        from src.ocr import OCRResult, Word
        import PIL.Image
        
        # Mock OCR to find a denied word: "exit"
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
        
        # Mock screenshot to return a dummy image
        mock_img = PIL.Image.new("RGB", (80, 40))
        mock_screenshot.return_value = mock_img

        result = self.engine.execute(
            self.element_id,
            self.window_info,
            element=self.element,
            manifest=self.manifest,
            config=self.config
        )

        self.assertEqual(result["executed"], False)
        self.assertTrue(result["reason"].startswith("denied:"))
        self.assertEqual(len(self.manifest["blocked_targets"]), 1)
        self.assertEqual(self.manifest["blocked_targets"][0]["element_id"], self.element_id)
        mock_click.assert_not_called()

    @patch("pyautogui.screenshot")
    @patch("src.ocr.recognize")
    @patch("pyautogui.click")
    def test_safe_click_allowed(self, mock_click, mock_recognize, mock_screenshot):
        from src.ocr import OCRResult, Word
        import PIL.Image
        
        # Mock OCR to find no denied words
        mock_word = Word(text="ok", conf=100, left=0, top=0, width=10, height=10)
        mock_recognize.return_value = OCRResult(
            text="ok",
            words=(mock_word,),
            image_size=(80, 40),
            preprocess="gray",
            scale=1,
            psm=11,
            lang="eng"
        )
        
        mock_img = PIL.Image.new("RGB", (80, 40))
        mock_screenshot.return_value = mock_img

        result = self.engine.execute(
            self.element_id,
            self.window_info,
            element=self.element,
            manifest=self.manifest,
            config=self.config
        )

        self.assertEqual(result["executed"], True)
        self.assertEqual(result["element_id"], self.element_id)
        mock_click.assert_called_once()

if __name__ == "__main__":
    unittest.main()
