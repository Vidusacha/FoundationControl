import subprocess
import os
import sys
import pytest
from pathlib import Path

def test_cold_start_deployment():
    """
    Verifies that the system can be deployed from scratch.
    """
    # Ensure we are in the project root
    project_root = Path(__file__).parent.parent.resolve()
    os.chdir(project_root)

    # 1. Run deploy.py to set up the environment
    # Using sys.executable to ensure we use the same venv as pytest
    try:
        result = subprocess.run(
            [sys.executable, "deploy.py", "--skip-venv", "--skip-deps"],
            capture_output=True,
            text=True,
            check=True
        )
    except subprocess.CalledProcessError as e:
        pytest.fail(f"deploy.py failed with error: {e.stderr}")

    # 2. Verify directories and config were created
    assert (project_root / "config.json").exists()
    assert (project_root / "data/runs").is_dir()
    assert (project_root / "data/logs").is_dir()
    assert (project_root / "data/probe").is_dir()
    assert (project_root / "data/locks").is_dir()

    # 3. Verify system can run a command (health check)
    # We'll use the python from the current environment to run the cli
    try:
        result = subprocess.run(
            [sys.executable, "-m", "src.foundation_ctl", "health"],
            capture_output=True,
            text=True,
            check=True
        )
    except subprocess.CalledProcessError as e:
        pytest.fail(f"foundation_ctl health command failed: {e.stderr}")

    # If it reaches here, the 'cold start' (deployment + first run) succeeded.
    assert True

def test_system_initialization_after_cleanup():
    """
    Verifies that the system can re-initialize after some data is cleared.
    """
    project_root = Path(__file__).parent.parent.resolve()
    os.chdir(project_root)

    # 1. Clear some transient data
    # (Be careful not to delete essential config)
    import shutil
    if (project_root / "data/logs").exists():
        shutil.rmtree(project_root / "data/logs")

    # 2. Run deploy.py again to ensure it can recreate things
    try:
        subprocess.run([sys.executable, "deploy.py", "--skip-venv", "--skip-deps"], check=True)
    except subprocess.CalledProcessError as e:
        pytest.fail(f"deploy.py failed with error: {e.stderr}")

    # 3. Verify logs directory is back
    assert (project_root / "data/logs").exists()
    assert (project_root / "data/logs").is_dir()

    # 4. Run a command to ensure it's operational
    result = subprocess.run(
        [sys.executable, "-m", "src.foundation_ctl", "list"],
        capture_output=True,
        text=True,
        check=True
    )
    # Should not crash
    assert result.returncode == 0
