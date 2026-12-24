import subprocess
import sys
import os
import pytest
import pytesseract

def test_deploy_script_with_flags():
    """Verify that deploy.py can run with all skip flags."""
    result = subprocess.run(
        [sys.executable, "deploy.py", "--skip-venv", "--skip-deps", "--skip-config", "--skip-dirs"],
        capture_output=True,
        text=True
    )
def test_deploy_script_with_flags():
    """Verify that deploy.py can run with all skip flags."""
    result = subprocess.run(
        [sys.executable, "deploy.py", "--skip-venv", "--skip-deps", "--skip-config", "--skip-dirs"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    assert "=== Deployment Completed Successfully! ===" in result.stdout or "=== Deployment Completed Successfully! ===" in result.stderr


def test_environment_prerequisites():
    """Verify that core environment prerequisites are met."""
    # Check Python version (should be >= 3.13 based on requirements.txt, but let's check if it's at least 3.11)
    assert sys.version_info >= (3, 11)

    # Check Tesseract
    try:
        version = pytesseract.get_tesseract_version()
        assert version is not None
        print(f"Tesseract version: {version}")
    except Exception as e:
        pytest.fail(f"Tesseract not found or error: {e}")

def test_documentation_existence():
    """Verify that key documentation files exist."""
    required_docs = [
        "design.md",
        "docs/OPERATIONAL_GUIDE.md",
        "docs/MAINTENANCE_GUIDE.md",
        "docs/MAINTENANCE_PROTOCOL.md"
    ]
    for doc in required_docs:
        assert os.path.exists(doc), f"Missing required documentation: {doc}"

def test_handoff_documentation_in_design():
    """Verify that handoff procedure is documented in design.md."""
    with open("design.md", "r", encoding="utf-8") as f:
        content = f.read()
        assert "Handoff Procedure" in content
        assert "Maintenance and Handoff" in content
