import pytest
import sqlite3
import json
from pathlib import Path
from datetime import datetime
from src.graph_manager import GraphManager
from src.excel import ExcelPublisher
from src.capture import RunContext

def test_graph_manager_idempotency(tmp_path):
    db_path = tmp_path / "test_graph.db"
    gm = GraphManager(str(db_path))

    fingerprint = "test_fingerprint"
    ocr_text = "test ocr text"
    elements = [
        {"label": "btn1", "rect": "0,0,10,10", "type": "button", "confidence": 0.9},
        {"label": "btn2", "rect": "20,20,30,30", "type": "text", "confidence": 0.8},
    ]

    # First run
    res1 = gm.apply_scan(fingerprint, ocr_text, elements)
    assert res1["screen_created"] is True
    assert res1["elements_added"] == 2
    assert res1["screen_id"] is not None

    # Second run with identical data
    res2 = gm.apply_scan(fingerprint, ocr_text, elements)
    assert res2["screen_created"] is False
    assert res2["elements_added"] == 0
    assert res2["screen_id"] == res1["screen_id"]

    # Verify database
    with gm._db() as conn:
        conn.row_factory = sqlite3.Row
        screen_count = conn.execute("SELECT count(*) FROM screens WHERE fingerprint = ?", (fingerprint,)).fetchone()[0]
        element_count = conn.execute("SELECT count(*) FROM elements WHERE screen_id = ?", (res1["screen_id"],)).fetchone()[0]
        
        assert screen_count == 1
        assert element_count == 2

def test_graph_manager_partial_duplicate_elements(tmp_path):
    db_path = tmp_path / "test_graph_partial.db"
    gm = GraphManager(str(db_path))

    fingerprint = "test_fingerprint_partial"
    ocr_text = "test ocr text"
    elements = [
        {"label": "btn1", "rect": "0,0,10,10", "type": "button", "confidence": 0.9},
        {"label": "btn2", "rect": "20,20,30,30", "type": "text", "confidence": 0.8},
    ]

    # First run
    gm.apply_scan(fingerprint, ocr_text, elements)

    # Second run with one element changed and one same
    elements_new = [
        {"label": "btn1", "rect": "0,0,10,10", "type": "button", "confidence": 0.9}, # Same
        {"label": "btn2", "rect": "25,25,35,35", "type": "text", "confidence": 0.8}, # Different rect
    ]

    res2 = gm.apply_scan(fingerprint, ocr_text, elements_new)
    assert res2["elements_added"] == 1
    assert res2["screen_created"] is False

    with gm._db() as conn:
        conn.row_factory = sqlite3.Row
        element_count = conn.execute("SELECT count(*) FROM elements WHERE screen_id = ?", (gm.get_screen_by_fingerprint(fingerprint)["id"],)).fetchone()[0]
        assert element_count == 3 # 2 from first, 1 from second

def test_excel_idempotency(tmp_path):
    # Setup mock config
    config = {
        "excel": {
            "enabled": True,
            "path": str(tmp_path / "progress.xlsx"),
            "images": {
                "embed": False,
                "path": str(tmp_path / "images.xlsx")
            }
        }
    }
    
    publisher = ExcelPublisher(config)
    
    # Mock RunContext
    ctx = RunContext(
        run_id="test_run",
        root=tmp_path,
        shots_dir=tmp_path / "shots",
        manifest_path=tmp_path / "manifest.json"
    )
    ctx.shots_dir.mkdir()
    
    manifest = {
        "run_id": "test_run",
        "started_at": datetime.now().isoformat(),
        "finished_at": "",
        "status": "running",
        "steps": [
            {"seq": 1, "screen_id": "s1", "image": "shot1.png", "image_hash": "h1", "image_url": "", "image_formula": ""},
            {"seq": 2, "screen_id": "s2", "image": "shot2.png", "image_hash": "h2", "image_url": "", "image_formula": ""}
        ],
        "game": {"dry_run": False},
        "title": "Test Game"
    }

    from src.parse import FIELDS
    rows = []
    for i in range(3):
        row = {field: f"val_{i}_{field}" for field in FIELDS}
        row["needed"] = True
        row["run_id"] = "test_run"
        rows.append(row)

    # First publication
    res1 = publisher.publish(ctx, manifest, rows)
    assert res1["status"] == "ok"
    
    # Second publication (with same run_id)
    res2 = publisher.publish(ctx, manifest, rows)
    
    # Check the counts in the excel file.
    from openpyxl import load_workbook
    wb = load_workbook(config["excel"]["path"])
    
    # Check runs sheet
    runs_sheet = wb["runs"]
    run_count = 0
    for row in runs_sheet.iter_rows(min_row=2, values_only=True):
        if row and row[0] == "test_run":
            run_count += 1
    assert run_count == 1

    # Check screens sheet
    screens_sheet = wb["screens"]
    screen_count = 0
    for row in screens_sheet.iter_rows(min_row=2, values_only=True):
        if row and row[0] == "test_run":
            screen_count += 1
    assert screen_count == 2 # 2 steps in manifest

    # Check metrics sheet
    metrics_sheet = wb["metrics"]
    metric_count = 0
    for row in metrics_sheet.iter_rows(min_row=2, values_only=True):
        if row and row[0] == "test_run":
            metric_count += 1
    assert metric_count == 3
