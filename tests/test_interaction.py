import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import sys

from src.interaction import PyAutoGuiInteractionEngine, parse_rect

class TestInteraction(unittest.TestCase):
    def test_parse_rect_valid(self):
        self.assertEqual(parse_rect("0,0,10,10"), (0, 0, 10, 10))

    def test_parse_rect_invalid(self):
        self.assertIsNone(parse_rect("0,0,0,10"))
        self.assertIsNone(parse_rect("bad"))
        self.assertIsNone(parse_rect(None))

    def test_pyautogui_engine_refuses_when_lock_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "safety_mode.lock"
            lock.write_text("", encoding="utf-8")
            with patch("src.interaction.SAFETY_LOCK_PATH", lock):
                engine = PyAutoGuiInteractionEngine()
                result = engine.execute("elem1", None, element=None)
                self.assertFalse(result["executed"])
    def test_pyautogui_engine_refuses_when_lock_is_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "safety_mode.lock"
            lock.mkdir()
            with patch("src.interaction.SAFETY_LOCK_PATH", lock):
                engine = PyAutoGuiInteractionEngine()
                result = engine.execute("elem1", None, element=None)
                self.assertFalse(result["executed"])
                self.assertEqual(result["reason"], "safety_mode.lock exists")

    def test_pyautogui_engine_refuses_when_lock_is_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "safety_mode.lock"
            lock.mkdir()
            with patch("src.interaction.SAFETY_LOCK_PATH", lock):
                engine = PyAutoGuiInteractionEngine()
                result = engine.execute("elem1", None, element=None)
                self.assertFalse(result["executed"])
                self.assertEqual(result["reason"], "safety_mode.lock exists")

    def test_pyautogui_engine_clicks_center_of_element_rect(self):
        fake_pyautogui = MagicMock()
        with patch.dict("sys.modules", {"pyautogui": fake_pyautogui}):
            engine = PyAutoGuiInteractionEngine()
            result = engine.execute(
                "elem1",
                None,
                element={"rect": "0,0,10,10"},
            )
            self.assertTrue(result["executed"])
            self.assertEqual(result["x"], 5)
            self.assertEqual(result["y"], 5)
            fake_pyautogui.click.assert_called_once_with(5, 5)

    @patch("src.interaction.PyAutoGuiInteractionEngine.is_safe", return_value=True)
    @patch("src.interaction.parse_rect", return_value=(0, 0, 10, 10))
    @patch("src.utils.retry_call")
    def test_pyautogui_engine_retries_on_failure(self, mock_retry, mock_parse, mock_is_safe):
        from src.interaction import PyAutoGuiInteractionEngine
        engine = PyAutoGuiInteractionEngine()
        config = {
            "hardening": {
                "retries": {"max_retries": 3, "retry_delay": 2.0},
                "timeouts": {"interaction_seconds": 10}
            }
        }
        
        engine.execute("elem1", None, element={"rect": "0,0,10,10"}, config=config)
        
        mock_retry.assert_called_once()
        args, kwargs = mock_retry.call_args
        self.assertIn('timeout', kwargs)
        self.assertEqual(kwargs['timeout'], 10)

if __name__ == "__main__":
    unittest.main()
