import os
import shutil
import tempfile
import pytest
from pathlib import Path
import sys

# Add current directory to sys.path to import the script
sys.path.append(os.getcwd())
from scripts.package import create_package

def test_create_package_structure():
    """Verify that the package is created and contains the expected files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        
        # Create a dummy project structure inside tmpdir
        (tmp_path / "src").mkdir()
        (tmp_path / "tests").mkdir()
        (tmp_path / "docs").mkdir()
        (tmp_path / "config").mkdir()
        (tmp_path / "data").mkdir()
        (tmp_path / "scripts").mkdir()
        (tmp_path / "tools").mkdir()
        (tmp_path / "assets").mkdir()
        
        (tmp_path / "requirements.txt").write_text("pytest")
        (tmp_path / "deploy.py").write_text("# dummy")
        (tmp_path / "setup.bat").write_text("@echo off")
        (tmp_path / "README.md").write_text("# README")
        (tmp_path / "design.md").write_text("# design")
        (tmp_path / "AUTONOMOUS_WORKER_PROTOCOL.md").write_text("# protocol")
        (tmp_path / "DEPLOYMENT_CHECKLIST.md").write_text("# checklist")
        (tmp_path / "src/main.py").write_text("print('hello')")
        
        # Mock the working directory by changing CWD
        original_cwd = os.getcwd()
        os.chdir(tmp_path)
        
        try:
            package_path = create_package(output_dir="dist")
            
            assert os.path.exists(package_path)
            assert package_path.endswith(".zip")
            
            import zipfile
            with zipfile.ZipFile(package_path, 'r') as zipf:
                namelist = zipf.namelist()
                
                # Check if essential files are present
                assert "requirements.txt" in namelist
                assert "deploy.py" in namelist
                assert "src/main.py" in namelist
                assert "README.md" in namelist
                
                # Check if excluded files/dirs are NOT present
                # (We didn't create .git or .venv, so nothing to check there, 
                # but let's check if we accidentally included something we shouldn't if we had it)
                assert not any(".git" in name for name in namelist)
                
        finally:
            os.chdir(original_cwd)

def test_create_package_empty_dir():
    """Verify that it handles empty directories gracefully."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        (tmp_path / "src").mkdir()
        (tmp_path / "requirements.txt").write_text("pytest")
        (tmp_path / "deploy.py").write_text("# dummy")
        (tmp_path / "setup.bat").write_text("@echo off")
        (tmp_path / "README.md").write_text("# README")
        (tmp_path / "design.md").write_text("# design")
        (tmp_path / "AUTONOMOUS_WORKER_PROTOCOL.md").write_text("# protocol")
        (tmp_path / "DEPLOYMENT_CHECKLIST.md").write_text("# checklist")

        original_cwd = os.getcwd()
        os.chdir(tmp_path)
        
        try:
            create_package(output_dir="dist")
            # If no exception, it passed
        except Exception as e:
            pytest.fail(f"create_package failed on empty dir: {e}")
        finally:
            os.chdir(original_cwd)

def test_create_package_excludes():
    """Verify that excluded files and directories are not included in the package."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        (tmp_path / "src").mkdir()
        (tmp_path / "requirements.txt").write_text("pytest")
        (tmp_path / "deploy.py").write_text("# dummy")
        (tmp_path / "setup.bat").write_text("@echo off")
        (tmp_path / "README.md").write_text("# README")
        (tmp_path / "design.md").write_text("# design")
        (tmp_path / "AUTONOMOUS_WORKER_PROTOCOL.md").write_text("# protocol")
        (tmp_path / "DEPLOYMENT_CHECKLIST.md").write_text("# checklist")
        
        # Create an excluded directory
        excluded_dir = tmp_path / ".git"
        excluded_dir.mkdir()
        (excluded_dir / "config").write_text("secret")
        
        # Create an excluded file
        excluded_file = tmp_path / ".env"
        excluded_file.write_text("KEY=VALUE")
        
        # Create a file with an excluded pattern in its path
        excluded_pattern_file = tmp_path / "src" / "__pycache__" / "module.pyc"
        excluded_pattern_file.parent.mkdir()
        excluded_pattern_file.write_text("binary data")

        original_cwd = os.getcwd()
        os.chdir(tmp_path)
        
        try:
            package_path = create_package(output_dir="dist")
            
            import zipfile
            with zipfile.ZipFile(package_path, 'r') as zipf:
                namelist = zipf.namelist()
                
                # Check that excluded items are NOT in the package
                assert not any(".git" in name for name in namelist)
                assert not any(".env" in name for name in namelist)
                assert not any("__pycache__" in name for name in namelist)
                
        finally:
            os.chdir(original_cwd)
