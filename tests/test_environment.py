import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from src.utils.environment import validate_environment

def test_validate_environment_creates_dirs(tmp_path, monkeypatch):
    """Test that all required directories are created if they don't exist."""
    def mock_resolve_path(value, base=None):
        return tmp_path / value

    monkeypatch.setattr("src.utils.environment.resolve_path", mock_resolve_path)
    
    with patch("builtins.print"):
        validate_environment({})
        
    required_dirs = [
        "data/logs",
        "data/runs",
        "data/shots",
        "secrets"
    ]
    for dir_name in required_dirs:
        assert (tmp_path / dir_name).is_dir(), f"Directory {dir_name} was not created"

def test_validate_environment_handles_existing_file_error(tmp_path, monkeypatch):
    """Test that an error is raised if a required path exists but is a file."""
    # Create a file where a directory should be
    # We'll use 'secrets' as the target for the file
    file_path = tmp_path / "secrets"
    file_path.write_text("I am a file, not a directory")
    
    def mock_resolve_path(value, base=None):
        return tmp_path / value

    monkeypatch.setattr("src.utils.environment.resolve_path", mock_resolve_path)

    with patch("builtins.print"):
        with pytest.raises(FileNotFoundError, match="Expected directory, found file"):
            validate_environment({})

def test_validate_environment_idempotency(tmp_path, monkeypatch):
    """Test that the function works correctly if directories already exist."""
    # Pre-create directories
    required_dirs = ["data/logs", "data/runs", "data/shots", "secrets"]
    for dir_name in required_dirs:
        (tmp_path / dir_name).mkdir(parents=True, exist_ok=True)
    
    def mock_resolve_path(value, base=None):
        return tmp_path / value

    monkeypatch.setattr("src.utils.environment.resolve_path", mock_resolve_path)

    with patch("builtins.print") as mocked_print:
        validate_environment({})
        
        # Check that it didn't try to re-create them (no "Created missing directory" messages)
        for call in mocked_print.call_args_list:
            msg = call.args[0]
            assert "Created missing directory" not in msg

def test_validate_environment_permission_error(tmp_path, monkeypatch):
    """Test behavior when directory creation fails due to permissions."""
    def mock_resolve_path(value, base=None):
        return tmp_path / value

    monkeypatch.setattr("src.utils.environment.resolve_path", mock_resolve_path)
    
    # We mock Path.mkdir to simulate a PermissionError
    with patch("pathlib.Path.mkdir") as mocked_mkdir:
        mocked_mkdir.side_effect = PermissionError("Permission denied")
        
        with patch("builtins.print"):
            with pytest.raises(PermissionError):
                validate_environment({})
