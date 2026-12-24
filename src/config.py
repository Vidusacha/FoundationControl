"""Загрузка конфигурации проекта.

Публичный API:
    load_config(path=None) -> dict
    resolve_path(value, base=None) -> pathlib.Path
    PROJECT_ROOT
"""
from __future__ import annotations

import json
import os
from copy import deepcopy
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.example.json"
ENV_PATH = PROJECT_ROOT / ".env"


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result


def _brace_depth(text: str) -> int:
    return (
        text.count("{") + text.count("[") - text.count("}") - text.count("]")
    )


def parse_env_file(path: str | Path | None = None) -> dict[str, Any]:
    """Мини-парсер .env, понимающий многострочный JSON (GAcc_json={...})."""
    env_path = ENV_PATH if path is None else Path(path)
    if not env_path.exists():
        return {}
    values: dict[str, Any] = {}
    lines = env_path.read_text(encoding="utf-8-sig").splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            index += 1
            continue
        if "=" in line:
            key, raw_value = line.split("=", 1)
            key = key.strip()
            raw_value = raw_value.strip()
            candidate = raw_value.lstrip("\"'")
            if candidate.startswith(("{", "[")):
                buffer = [candidate]
                depth = _brace_depth(candidate)
                index += 1
                while depth > 0 and index < len(lines):
                    buffer.append(lines[index])
                    depth += _brace_depth(lines[index])
                    index += 1
                joined = "\n".join(buffer).strip()
                if joined.endswith(('"', "'")):
                    joined = joined[:-1].rstrip()
                try:
                    values[key] = json.loads(joined)
                except json.JSONDecodeError:
                    values[key] = joined
                continue
            values[key] = raw_value.strip("\"'")
        index += 1
    return values


def _apply_env(config: dict[str, Any]) -> None:
    """Подложить GSheet_ID/GAcc_json из .env поверх конфига."""
    env = parse_env_file()
    sheet_id = env.get("GSheet_ID")
    if sheet_id:
        config["sheets"]["spreadsheet_id"] = str(sheet_id)

    credentials = env.get("GAcc_json")
    if credentials:
        if isinstance(credentials, dict):
            creds_dict = credentials
            relative = "secrets/service_account.json"
            target = resolve_path(relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(creds_dict, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            config["sheets"]["credentials_path"] = relative
            config["sheets"]["enabled"] = True
        elif isinstance(credentials, str):
            path_to_json = resolve_path(credentials)
            if path_to_json.exists() and path_to_json.suffix == ".json":
                config["sheets"]["credentials_path"] = str(path_to_json)
                config["sheets"]["enabled"] = True
            else:
                try:
                    creds_dict = json.loads(credentials)
                    relative = "secrets/service_account.json"
                    target = resolve_path(relative)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(
                        json.dumps(creds_dict, ensure_ascii=False, indent=2), encoding="utf-8"
                    )
                    config["sheets"]["credentials_path"] = relative
                    config["sheets"]["enabled"] = True
                except json.JSONDecodeError:
                    pass

    if not config["sheets"].get("enabled"):
        field_mapping = {
            "G_CLIENT_EMAIL": "client_email",
            "G_PRIVATE_KEY": "private_key",
            "G_PROJECT_ID": "project_id",
            "G_AUTH_URI": "auth_uri",
            "G_TOKEN_URI": "token_uri",
            "G_AUTH_PROVIDER_X509_CERT_URL": "auth_provider_x509_cert_url",
            "G_CLIENT_X509_CERT_URL": "client_x509_cert_url",
            "G_UNIVERSE_DOMAIN": "universe_domain",
        }
        creds_dict = {}
        for env_key, json_key in field_mapping.items():
            val = env.get(env_key)
            if val:
                creds_dict[json_key] = str(val)
        if creds_dict:
            relative = "secrets/service_account.json"
            target = resolve_path(relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(creds_dict, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            config["sheets"]["credentials_path"] = relative
            config["sheets"]["enabled"] = True


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Слить пользовательский config.json с config.example.json.

    Если пользовательский файл отсутствует — вернуть пример (безопасно для сухого прогона).
    Относительные пути в конфиге оставляются как есть; превращать в абсолютные
    следует через resolve_path().
    """
    defaults = json.loads(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))

    user_path = PROJECT_ROOT / "config.json" if path is None else Path(path)
    if not user_path.is_absolute():
        user_path = PROJECT_ROOT / user_path
    if not user_path.exists():
        _apply_env(defaults)
        return defaults

    user_config = json.loads(user_path.read_text(encoding="utf-8"))
    merged = _deep_merge(defaults, user_config)
    _apply_env(merged)
    return merged


def resolve_path(value: str | Path, base: Path | None = None) -> Path:
    """Развернуть переменные окружения и сделать относительный путь абсолютным."""
    path = Path(os.path.expandvars(str(value)))
    if not path.is_absolute():
        path = (base or PROJECT_ROOT) / path
    return path
