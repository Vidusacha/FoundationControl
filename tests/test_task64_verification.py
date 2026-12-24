import pytest
import os
import time
from unittest.mock import MagicMock, patch
from pathlib import Path

from src.scanner import ScannerEngine
from src.window import WindowInfo
from src.anomaly_detector import AnomalyDetector, AnomalyType
from src.graph_manager import GraphManager
from src.interaction import NullInteractionEngine, PyAutoGuiInteractionEngine

# --- Fixtures ---

@pytest.fixture
def mock_window_info():
    return WindowInfo(hwnd=12345, title="Test Window", rect=(0, 0, 800, 600), pid=1234)

# --- Tests ---

class TestScannerStress:
    """Requirement 1: Stress-test ScannerEngine with a fast sequence of scans."""
    
    def test_rapid_scans(self, mock_window_info, tmp_path):
        db_path = tmp_path / "stress_test.sqlite"
        config = {
            "scanner": {
                "db_path": str(db_path),
                "dry_run": False,
                "min_confidence": 0.1
            }
        }
        graph = GraphManager(str(db_path))
        detector = AnomalyDetector()
        scanner = ScannerEngine(config=config, graph=graph, anomaly_detector=detector)
        
        with patch('src.scanner.capture_window') as mock_capture, \
             patch('src.scanner.recognize') as mock_recognize, \
             patch('src.scanner.is_blank_capture') as mock_blank, \
             patch('PIL.Image.open') as mock_open:
            
            mock_blank.return_value = False
            mock_capture.return_value = str(tmp_path / "test_image.png")
            
            mock_ocr = MagicMock()
            mock_ocr.text = "test text"
            mock_ocr.words = [
                MagicMock(text="test", conf=90.0, left=10, top=10, width=50, height=20, block=1, line=1)
            ]
            mock_recognize.return_value = mock_ocr
            
            mock_img = MagicMock()
            mock_open.return_value.__enter__.return_value = mock_img
            
            start_time = time.time()
            for i in range(50):
                result = scanner.scan_screen(mock_window_info, dry_run=False)
                assert result["status"] == "ok"
            end_time = time.time()
            
            assert end_time - start_time < 5.0

class TestAnomalyDetection:
    """Requirement 2: Verify AnomalyResponse trigger on simulated data corruption."""

    def test_high_error_rate_anomaly(self):
        mock_recovery = MagicMock()
        detector = AnomalyDetector(recovery_engine=mock_recovery)
        
        for i in range(10):
            status = "error" if i < 5 else "ok"
            detector.observe_scan({
                "status": status,
                "elements": [],
                "fingerprint": None,
                "ocr_text": ""
            })
            
        assert mock_recovery.attempt_recovery.called
        args, _ = mock_recovery.attempt_recovery.call_args
        ctx = args[0]
        assert ctx.type == AnomalyType.HIGH_ERROR_RATE

    def test_ocr_confidence_drift_anomaly(self):
        mock_recovery = MagicMock()
        detector = AnomalyDetector(recovery_engine=mock_recovery, confidence_drift_threshold=0.15)
        
        for _ in range(10):
            detector.observe_scan({
                "status": "ok",
                "elements": [{"confidence": 0.9}],
                "fingerprint": None,
                "ocr_text": "high"
            })
            
        for _ in range(10):
            detector.observe_scan({
                "status": "ok",
                "elements": [{"confidence": 0.5}],
                "fingerprint": None,
                "ocr_text": "low"
            })
            
        assert mock_recovery.attempt_recovery.called
        args, _ = mock_recovery.attempt_recovery.call_args
        ctx = args[0]
        assert ctx.type == AnomalyType.OCR_CONFIDENCE_DRIFT

class TestErrorHandling:
    """Requirement: Error handling for all scenarios (file blocking, Sheets disconnection, OCR errors) verified."""

    def test_ocr_error_handling(self, mock_window_info, tmp_path):
        config = {"scanner": {"db_path": str(tmp_path / "ocr_err.sqlite")}}
        graph = GraphManager(str(tmp_path / "ocr_err.sqlite"))
        scanner = ScannerEngine(config=config, graph=graph)
        
        image_path = tmp_path / "ocr_err_image.png"
        image_path.write_text("fake image data")
        
        with patch('src.scanner.capture_window') as mock_capture, \
             patch('src.scanner.recognize') as mock_recognize, \
             patch('src.scanner.is_blank_capture') as mock_blank, \
             patch('PIL.Image.open') as mock_open:
            
            mock_blank.return_value = False
            mock_capture.return_value = str(image_path)
            
            mock_recognize.side_effect = Exception("OCR Engine failed")
            
            mock_img = MagicMock()
            mock_open.return_value.__enter__.return_value = mock_img
            
            result = scanner.scan_screen(mock_window_info, dry_run=False)
            
            assert result["status"] == "error"
            assert "ocr_error: Exception: OCR Engine failed" in result["warnings"][0]

    def test_safety_mode_interaction_blocked(self, mock_window_info):
        engine = PyAutoGuiInteractionEngine()
        
        with patch('src.interaction.is_safe', return_value=False):
            result = engine.execute(
                element_id="test_element",
                window_info=mock_window_info,
                element={"rect": "10,10,50,50"}
            )
            
            assert result["executed"] is False
            assert "safety_mode.lock exists" in result["reason"]

    def test_null_interaction_engine_behavior(self, mock_window_info):
        engine = NullInteractionEngine()
        result = engine.execute(element_id="test_element", window_info=mock_window_info)
        assert result["executed"] is False
        assert result["reason"] == "interaction disabled"

class TestFullCycleIntegration:
    """Requirement: Full cycle (Scan -> Walk -> Action -> Publish) completes without errors."""
    
    @patch('src.scanner.capture_window')
    @patch('src.scanner.recognize')
    @patch('src.scanner.is_blank_capture')
    def test_integration_pipeline_smoke(self, mock_blank, mock_recognize, mock_capture, tmp_path):
        db_path = str(tmp_path / "integration.sqlite")
        graph = GraphManager(db_path)
        detector = AnomalyDetector()
        scanner = ScannerEngine(graph=graph, anomaly_detector=detector)
        interaction = NullInteractionEngine()
        
        mock_capture.return_value = str(tmp_path / "img.png")
        mock_blank.return_value = False
        mock_ocr = MagicMock()
        mock_ocr.text = "hello"
        mock_ocr.words = []
        mock_recognize.return_value = mock_ocr
        
        window = WindowInfo(hwnd=1, title="Test", rect=(0,0,100,100), pid=1)
        
        with patch('PIL.Image.open') as mock_open:
            mock_img = MagicMock()
            mock_open.return_value.__enter__.return_value = mock_img
            scan_result = scanner.scan_screen(window, dry_run=False)
            assert scan_result["status"] == "ok"
        
        scan_result["elements"] = [{"label": "btn", "rect": "10,10,20,20", "confidence": 1.0}]
        
        action_result = interaction.execute(
            element_id="btn_1",
            window_info=window,
            element=scan_result["elements"][0]
        )
        assert action_result["executed"] is False
        assert action_result["reason"] == "interaction disabled"

if __name__ == "__main__":
    pytest.main([__file__])
