import pytest
import shutil
import json
from pathlib import Path
from datetime import datetime, timedelta
from src.cleanup import prune_by_age, prune_by_count, prune_logs, run_cleanup

@pytest.fixture
def temp_dir(tmp_path):
    yield tmp_path
    if tmp_path.exists():
        shutil.rmtree(tmp_path)

def test_prune_by_age(temp_dir):
    # Create an old file
    old_file = temp_dir / "old.txt"
    old_file.write_text("old content")
    
    # Set mtime to 10 days ago
    past_time = datetime.now() - timedelta(days=10)
    import os
    os.utime(old_file, (past_time.timestamp(), past_time.timestamp()))
    
    # Create a new file
    new_file = temp_dir / "new.txt"
    new_file.write_text("new content")
    
    # Prune files older than 5 days
    deleted = prune_by_age(temp_dir, 5)
    
    assert deleted == 1
    assert not old_file.exists()
    assert new_file.exists()

def test_prune_by_count(temp_dir):
    # Create 5 files
    for i in range(5):
        f = temp_dir / f"file_{i}.txt"
        f.write_text(f"content {i}")
        # Ensure different mtimes for predictable sort
        import os, time
        import time as tm
        os.utime(f, (tm.time() + i, tm.time() + i))

    # Keep only the 2 most recent
    deleted = prune_by_count(temp_dir, 2)
    
    assert deleted == 3
    remaining = list(temp_dir.iterdir())
    assert len(remaining) == 2

def test_prune_logs(temp_dir):
    # Create old log file
    old_log = temp_dir / "old.log"
    old_log.write_text("old log")
    past_time = datetime.now() - timedelta(days=10)
    import os
    os.utime(old_log, (past_time.timestamp(), past_time.timestamp()))
    
    # Create old rotated log file
    old_rotated = temp_dir / "old.log.1"
    old_rotated.write_text("old rotated log")
    os.utime(old_rotated, (past_time.timestamp(), past_time.timestamp()))
    
    # Create new log file
    new_log = temp_dir / "new.log"
    new_log.write_text("new log")
    
    # Prune logs older than 5 days
    deleted = prune_logs(temp_dir, 5)
    
    assert deleted == 2
    assert not old_log.exists()
    assert not old_rotated.exists()
    assert new_log.exists()

def test_run_cleanup(tmp_path, monkeypatch):
    # Setup config
    config = {
        "hardening": {
            "cleanup": {
                "retention_days": 5,
                "max_runs_count": 2,
                "max_notifications_count": 2
            }
        },
        "capture": {
            "out_dir": str(tmp_path / "runs")
        },
        "excel": {
            "images": {
                "thumb_dir": str(tmp_path / "thumbs")
            }
        },
        "notifications": {
            "enabled": True,
            "dir": str(tmp_path / "notifs")
        },
        "logging": {
            "dir": str(tmp_path / "logs")
        }
    }

    # Create dummy runs
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir()
    for i in range(4):
        run_dir = runs_dir / f"run_{i}"
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text(json.dumps({"status": "completed"}))
        # Make some old
        if i < 2:
            import os
            past_time = datetime.now() - timedelta(days=10)
            os.utime(run_dir, (past_time.timestamp(), past_time.timestamp()))

    # Create dummy thumbnails
    thumbs_dir = tmp_path / "thumbs"
    thumbs_dir.mkdir()
    old_thumb = thumbs_dir / "old.png"
    old_thumb.write_text("old thumb")
    import os
    past_time = datetime.now() - timedelta(days=10)
    os.utime(old_thumb, (past_time.timestamp(), past_time.timestamp()))

    # Create dummy notifications
    notif_dir = tmp_path / "notifs"
    notif_dir.mkdir()
    old_notif = notif_dir / "old.txt"
    old_notif.write_text("old notif")
    import os
    past_time = datetime.now() - timedelta(days=10)
    os.utime(old_notif, (past_time.timestamp(), past_time.timestamp()))

    # Create dummy logs
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir()
    old_log = logs_dir / "old.log"
    old_log.write_text("old log")
    import os
    past_time = datetime.now() - timedelta(days=10)
    os.utime(old_log, (past_time.timestamp(), past_time.timestamp()))

    # Run cleanup
    # We need to mock resolve_path to work with our tmp_path based config if needed, 
    # but since we are using absolute paths in config, it should be fine.
    
    deleted = run_cleanup(config)
    
    # Expected deletions:
    # 1. Runs: 2 old runs (by age) + 2 remaining runs (to keep max_runs=2) = 4 runs? 
    #    Wait, if I have 4 runs, and 2 are old. 
    #    The code:
    #    Prune by age: 2 old runs deleted. (total_deleted = 2)
    #    Remaining runs: 2 runs. max_runs = 2. 
    #    So no more deletions by count.
    #    Total deleted from runs so far = 2.
    # 2. Thumbs: 1 old thumb deleted. (total_deleted = 2+1 = 3)
    # 3. Notifs: 1 old notif deleted. (total_deleted = 3+1 = 4)
    # 4. Logs: 1 old log deleted. (total_deleted = 4+1 = 5)
    
    # Let's re-verify the run pruning logic in src/cleanup.py
    # It first prunes by age.
    # Then it prunes by count from remaining_dirs.
    
    # Total should be at least 5.
    assert deleted >= 5
    assert not old_log.exists()
    assert not old_thumb.exists()
    assert not old_notif.exists()
    for i in range(2):
        assert not (runs_dir / f"run_{i}").exists()
    for i in range(2, 4):
        assert (runs_dir / f"run_{i}").exists()
        # for i in range(4):
        #     ...
        #     if i < 2:
        #         os.utime(run_dir, ...)
        # So run_0 and run_1 are old. They should be deleted.
        # run_2 and run_3 are new. They should remain.
    
    assert (runs_dir / "run_2").exists()
    assert (runs_dir / "run_3").exists()
    
    assert not (runs_dir / "run_0").exists()
    assert not (runs_dir / "run_1").exists()
    assert (runs_dir / "run_2").exists()
    assert (runs_dir / "run_3").exists()

def test_run_cleanup_rotation(tmp_path, monkeypatch):
    # Setup config
    config = {
        "hardening": {
            "cleanup": {
                "retention_days": 5,
                "max_runs_count": 2,
                "max_notifications_count": 2
            }
        },
        "capture": {
            "out_dir": str(tmp_path / "runs")
        },
        "logging": {
            "dir": str(tmp_path / "logs")
        }
    }

    # Create dummy runs
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir()
    for i in range(4):
        run_dir = runs_dir / f"run_{i}"
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text(json.dumps({"status": "completed"}))
        # Make some old
        if i < 2:
            import os
            past_time = datetime.now() - timedelta(days=10)
            os.utime(run_dir, (past_time.timestamp(), past_time.timestamp()))

    # Create dummy logs
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir()
    old_log = logs_dir / "old.log"
    old_log.write_text("old log")
    import os
    past_time = datetime.now() - timedelta(days=10)
    os.utime(old_log, (past_time.timestamp(), past_time.timestamp()))

    # Run cleanup
    deleted = run_cleanup(config)

    # Expected deletions:
    # 1. Runs: 2 old runs (by age) deleted.
    # 2. Logs: 1 old log deleted.
    assert deleted >= 3
    assert not old_log.exists()
    assert not (runs_dir / "run_0").exists()
    assert not (runs_dir / "run_1").exists()
    assert (runs_dir / "run_2").exists()
    assert (runs_dir / "run_3").exists()

