import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from src.sheets import SheetsPublisher
from src.ocr import recognize
from src.capture import capture_window, RunContext

@pytest.fixture
def mock_config():
    return {
        "hardening": {
            "retries": {
                "max_retries": 1,
                "retry_delay": 0.1
            }
        },
        "ocr": {
            "preprocess": "gray",
            "scale": 1,
            "psm": 11,
            "lang": "eng"
        },
        "sheets": {
            "enabled": True,
            "spreadsheet_id": "test_id",
            "worksheets": {
                "runs": "runs",
                "screens": "screens",
                "metrics": "metrics"
            }
        },
        "capture": {
            "out_dir": "data/test_runs"
        }
    }

def test_sheets_append_rows_retry_logic(mock_config):
    # We want to test that append_rows uses retry_call
    # Since we can't easily test the retry itself without a real API, 
    # we'll mock the service and see if it's called multiple times upon failure.
    
    with patch("src.sheets.build") as mock_build:
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # Mock the service to fail once then succeed
        # The correct chain is: service().spreadsheets().values().append(...)
        mock_service.spreadsheets.return_value.values.return_value.append.side_effect = [
            Exception("Temporary API error"),
            MagicMock()
        ]
        
        # Mock other necessary methods
        with patch.object(SheetsPublisher, 'ensure_sheet'), \
             patch.object(SheetsPublisher, '_run_id_rows', return_value=[]):
            
                publisher = SheetsPublisher(mock_config)
                res = publisher.append_rows("runs", ["id"], [["1", "test"]])
                
                assert mock_service.spreadsheets.return_value.values.return_value.append.call_count == 2

def test_ocr_recognize_retry_logic(mock_config):
    with patch("src.ocr.pytesseract.image_to_string") as mock_text, \
         patch("src.ocr.pytesseract.image_to_data") as mock_data, \
         patch("src.ocr.Image.open") as mock_open, \
         patch("src.ocr.preprocess_image") as mock_preprocess:
        
        mock_text.side_effect = [Exception("OCR Error"), "some text"]
        mock_data.return_value = {"text": ["some text"], "conf": [100], "left": [0], "top": [0], "width": [10], "height": [10], "block_num": [0], "line_num": [0]}
        from PIL import Image
        mock_open.return_value.__enter__.return_value = MagicMock(spec=Image)
        mock_preprocess.return_value = MagicMock(spec=Image)
        
        result = recognize("dummy.png", mock_config)
        
        assert result.text == "some text"
        assert mock_text.call_count == 2

def test_capture_window_retry_logic(mock_config):
    from PIL import Image
    ctx = RunContext("test_run", Path("."), Path("."), Path("."))
    window = MagicMock()
    window.hwnd = 123
    
    with patch("src.capture.ImageGrab.grab") as mock_grab, \
         patch("src.capture.get_window_rect", return_value=(0, 0, 100, 100)), \
         patch("src.capture.is_blank_capture", return_value=True), \
         patch("src.capture.focus_window"), \
         patch("src.capture.time.sleep"):
        
        # Mock grab to fail once
        mock_grab.side_effect = [Exception("Grab failed"), MagicMock()]
        
        # We need to mock the return value of grab.save because it's called
        mock_grab.return_value.save.return_value = None
        
        path = capture_window(ctx, window, "test_shot", mock_config)
        
        assert mock_grab.call_count == 2
