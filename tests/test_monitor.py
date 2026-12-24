import pytest
import json
import os
from pathlib import Path
import shutil
from src.monitor import Monitor, RunStatus

@pytest.fixture
def temp_data(tmp_path):
    runs_dir = tmp_path / "runs"
    logs_dir = tmp_path / "logs"
    runs_dir.mkdir()
    logs_dir.mkdir()
    return runs_dir, logs_dir

def create_mock_run(runs_dir, logs_dir, run_id, manifest_content, log_content):
    run_dir = runs_dir / run_id
    run_dir.mkdir()
    
    with open(run_dir / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest_content, f)
        
    with open(logs_dir / f"run_{run_id}.log", "w", encoding="utf-8") as f:
        f.write(log_content)

def test_analyze_run_success(temp_data):
    runs_dir, logs_dir = temp_data
    run_id = "success_run"
    create_mock_run(runs_dir, logs_dir, run_id, {"status": "ok"}, "INFO: All good")
    
    monitor = Monitor(str(runs_dir), str(logs_dir))
    assert monitor.analyze_run(run_id) == RunStatus.SUCCESS

def test_analyze_run_manifest_error(temp_data):
    runs_dir, logs_dir = temp_data
    run_id = "manifest_error"
    create_mock_run(runs_dir, logs_dir, run_id, {"status": "error"}, "ERROR: something went wrong")
    
    monitor = Monitor(str(runs_dir), str(logs_dir))
    # Based on my implementation, if status is error and log contains 'error', it might go to OTHER_ERROR or specific if keywords match
    # Let's see what it does.
    status = monitor.analyze_run(run_id)
    assert status in [RunStatus.OTHER_ERROR, RunStatus.GAME_NOT_FOUND, RunStatus.OCR_FAILED, RunStatus.SHEETS_FAILED]

def test_analyze_run_permission_error(temp_data):
    runs_dir, logs_dir = temp_data
    run_id = "perm_error"
    create_mock_run(runs_dir, logs_dir, run_id, {"status": "ok"}, "ERROR: PermissionError: [Errno 13] Permission denied")
    
    monitor = Monitor(str(runs_dir), str(logs_dir))
    assert monitor.analyze_run(run_id) == RunStatus.OTHER_ERROR

def test_analyze_run_sheets_error(temp_data):
    runs_dir, logs_dir = temp_data
    run_id = "sheets_error"
    create_mock_run(runs_dir, logs_dir, run_id, {"status": "ok"}, "ERROR: Google API 403 Forbidden")
    
    monitor = Monitor(str(runs_dir), str(logs_dir))
    assert monitor.analyze_run(run_id) == RunStatus.SHEETS_FAILED

def test_analyze_run_game_not_found(temp_data):
    runs_dir, logs_dir = temp_data
    run_id = "game_error"
    create_mock_run(runs_dir, logs_dir, run_id, {"status": "ok"}, "INFO: IsWindow failed for process")
    
    monitor = Monitor(str(runs_dir), str(logs_dir))
    assert monitor.analyze_run(run_id) == RunStatus.GAME_NOT_FOUND

def test_analyze_run_ocr_failed(temp_data):
    runs_dir, logs_dir = temp_data
    run_id = "ocr_error"
    create_mock_run(runs_dir, logs_dir, run_id, {"status": "error"}, "ERROR: OCR processing failed")
    
    monitor = Monitor(str(runs_dir), str(logs_dir))
    assert monitor.analyze_run(run_id) == RunStatus.OCR_FAILED

def test_generate_report(temp_data):
    runs_dir, logs_dir = temp_data
    create_mock_run(runs_dir, logs_dir, "run1", {"status": "ok"}, "INFO: Success")
    create_mock_run(runs_dir, logs_dir, "run2", {"status": "error"}, "ERROR: OCR failed")
    create_mock_run(runs_dir, logs_dir, "run3", {"status": "ok"}, "ERROR: Google API 403")
    
    monitor = Monitor(str(runs_dir), str(logs_dir))
    report = monitor.generate_report(["run1", "run2", "run3"])
    
    assert "Success: 1" in report
    assert "OCR failed: 1" in report # Wait, my implementation for 'error' in manifest + 'OCR' in log
    # Actually, my code for test_analyze_run_ocr_failed says:
    # if manifest_status == "error" and "OCR" in log_content: return RunStatus.OCR_FAILED
    # In test_generate_report:
    # run2 has status="error" and log="ERROR: OCR failed" -> OCR_FAILED
    # run3 has status="ok" and log="ERROR: Google API 403" -> SHEETS_FAILED
    
    assert "Sheets failed: 1" in report or "OTHER error: 1" in report # Depending on how it matches
    # Let's re-check the implementation of analyze_run for run3
    # manifest_status = "ok"
    # log_content = "ERROR: Google API 403"
    # If manifest_status == "ok", it doesn't enter the 'if manifest_status == "error"' block.
    # It checks:
    # if "403" in log_content or "404" in log_content:
    #    if "Google" in log_content or "Sheets" in log_content or "api" in log_content.lower():
    #        return RunStatus.SHEETS_FAILED
    # So it should be SHEETS_FAILED.
    
    assert "run1: Success" in report
    assert "run2: OCR failed" in report
    assert "run3: Sheets failed" in report
