import pytest
import subprocess
import sys
import os
import json
import shutil
from pathlib import Path

def test_cli_health_command(tmp_path, monkeypatch):
    # Setup: Create a dummy data directory structure
    runs_dir = tmp_path / "data" / "runs"
    logs_dir = tmp_path / "data" / "logs"
    runs_dir.mkdir(parents=True)
    logs_dir.mkdir(parents=True)
    
    # Create a dummy run
    run_id = "test_run_1"
    run_dir = runs_dir / run_id
    run_dir.mkdir()
    
    manifest_file = run_dir / "manifest.json"
    manifest_file.write_text(json.dumps({"status": "ok"}), encoding="utf-8")
    
    log_file = logs_dir / f"run_{run_id}.log"
    log_file.write_text("INFO: All good", encoding="utf-8")

    # Copy config.json to tmp_path
    shutil.copy("config.json", tmp_path / "config.json")
    shutil.copy("config.example.json", tmp_path / "config.example.json")
    
    # Copy src to tmp_path
    shutil.copytree("src", tmp_path / "src")

    # Change working directory to tmp_path
    monkeypatch.chdir(tmp_path)

    # Run the command
    # We need to make sure PYTHONPATH includes tmp_path so that 'import src.xxx' works
    env = os.environ.copy()
    env["PYTHONPATH"] = str(tmp_path)
    
    result = subprocess.run(
        [sys.executable, "src/foundation_ctl.py", "health"],
        capture_output=True,
        text=True,
        env=env
    )
    
    if result.returncode != 0:
        print(f"STDOUT: {result.stdout}")
        print(f"STDERR: {result.stderr}")

    assert result.returncode == 0
    assert "Health Report" in result.stdout
    assert "Success: 1" in result.stdout
    
    # Check health_status.txt
    assert (tmp_path / "health_status.txt").exists()

def test_monitor_run_health_check_directly():
    import os
    from src.monitor import Monitor
    import shutil
    from pathlib import Path

    # Create temporary directories
    original_cwd = os.getcwd()
    test_dir = Path("test_env_monitor").resolve()
    test_dir.mkdir(exist_ok=True)
    
    runs_dir = test_dir / "runs"
    logs_dir = test_dir / "logs"
    runs_dir.mkdir()
    logs_dir.mkdir()
    
    try:
        # Create a mock run
        run_id = "mock_run"
        run_dir = runs_dir / run_id
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text(json.dumps({"status": "ok"}), encoding="utf-8")
        (logs_dir / f"run_{run_id}.log").write_text("INFO: Success", encoding="utf-8")
        
        monitor = Monitor(str(runs_dir), str(logs_dir))
    
        # We need to change directory because Monitor writes health_status.txt to current directory
        os.chdir(test_dir)
        monitor.run_health_check()
    
        assert (test_dir / "health_status.txt").exists()
        with open(test_dir / "health_status.txt", "r") as f:
            content = f.read()
            assert "Health Report" in content
            assert "Success: 1" in content
            
    finally:
        os.chdir(original_cwd)
        if test_dir.exists():
            shutil.rmtree(test_dir)

if __name__ == "__main__":
    pytest.main([__file__])
