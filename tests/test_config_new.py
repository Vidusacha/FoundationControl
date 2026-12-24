
import json
from pathlib import Path
from unittest.mock import patch
import pytest
from src.config import load_config, resolve_path, PROJECT_ROOT

def test_load_config_with_json_dict(tmp_path):
    # Create a dummy config.json
    config_json = tmp_path / "config.json"
    config_json.write_text(json.dumps({"sheets": {"enabled": False}}))

    # Create a dummy .env
    env_path = tmp_path / ".env"
    env_path.write_text('GSheet_ID="test_sheet"\nGAcc_json={"a": 1}', encoding="utf-8")

    # Mock ENV_PATH in src.config
    with patch("src.config.ENV_PATH", env_path):
        # We also need to mock DEFAULT_CONFIG_PATH because load_config uses it
        with patch("src.config.DEFAULT_CONFIG_PATH", PROJECT_ROOT / "config.example.json"):
            # But config.example.json might not exist in the tmp_path. 
            # Actually, load_config uses DEFAULT_CONFIG_PATH.read_text().
            # Let's mock it too.
            dummy_example = tmp_path / "config.example.json"
            dummy_example.write_text(json.dumps({"sheets": {"enabled": False}}))
            
            with patch("src.config.DEFAULT_CONFIG_PATH", dummy_example):
                config = load_config(config_json)
                assert config["sheets"]["spreadsheet_id"] == "test_sheet"
                assert config["sheets"]["enabled"] is True
                assert "secrets/service_account.json" in config["sheets"]["credentials_path"]

def test_load_config_with_json_path(tmp_path):
    # Create a dummy service account file
    creds_file = tmp_path / "creds.json"
    creds_file.write_text(json.dumps({"client_email": "test@example.com"}), encoding="utf-8")

    # Create a dummy config.json
    config_json = tmp_path / "config.json"
    config_json.write_text(json.dumps({"sheets": {"enabled": False}}))

    # Create a dummy .env
    env_path = tmp_path / ".env"
    # Note: resolve_path will use PROJECT_ROOT if it's not absolute.
    # We'll use an absolute path in .env to be safe.
    env_path.write_text(f'GAcc_json="{creds_file.absolute()}"', encoding="utf-8")

    with patch("src.config.ENV_PATH", env_path):
        dummy_example = tmp_path / "config.example.json"
        dummy_example.write_text(json.dumps({"sheets": {"enabled": False}}))
        with patch("src.config.DEFAULT_CONFIG_PATH", dummy_example):
            config = load_config(config_json)
            assert config["sheets"]["enabled"] is True
            assert str(creds_file) in config["sheets"]["credentials_path"]

def test_load_config_with_individual_fields(tmp_path):
    # Create a dummy config.json
    config_json = tmp_path / "config.json"
    config_json.write_text(json.dumps({"sheets": {"enabled": False}}))

    # Create a dummy .env
    env_path = tmp_path / ".env"
    env_path.write_text(
        'G_CLIENT_EMAIL="test@example.com"\n'
        'G_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nABC\n-----END PRIVATE KEY-----"',
        encoding="utf-8"
    )

    with patch("src.config.ENV_PATH", env_path):
        dummy_example = tmp_path / "config.example.json"
        dummy_example.write_text(json.dumps({"sheets": {"enabled": False}}))
        with patch("src.config.DEFAULT_CONFIG_PATH", dummy_example):
            config = load_config(config_json)
            assert config["sheets"]["enabled"] is True
            assert "secrets/service_account.json" in config["sheets"]["credentials_path"]

if __name__ == "__main__":
    pytest.main([__file__])
