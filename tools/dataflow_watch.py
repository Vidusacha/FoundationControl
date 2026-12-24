"""Наблюдатель за изменениями проекта для авто-перестройки схемы потока данных.

Использование:
    python tools/dataflow_watch.py            # проверить изменения (exit 0 = нет, exit 2 = есть)
    python tools/dataflow_watch.py --update   # обновить базовую линию (снимок хешей)
    python tools/dataflow_watch.py --reset    # то же, что --update

Состояние хранится в docs/.dataflow_watch.json.
Исключения: .git, data/, secrets/, config.json, .env, сам .drawio и файл состояния,
а также бинарные/временные артефакты (pyc, log, xlsx).
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "docs" / ".dataflow_watch.json"
STATE_REL = "docs/.dataflow_watch.json"

SKIP_DIRS = {".git", "__pycache__", "data", "secrets", "node_modules", ".venv", "venv", ".idea", ".vscode", ".pytest_cache"}
SKIP_FILES = {"config.json", ".env"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".log", ".xlsx", ".drawio", ".tmp", ".bak", ".db", ".sqlite", ".sqlite3"}


def scan() -> dict[str, str]:
    files: dict[str, str] = {}
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if set(rel.parts[:-1]) & SKIP_DIRS:
            continue
        if rel.name in SKIP_FILES or rel.as_posix() == STATE_REL:
            continue
        if p.suffix.lower() in SKIP_SUFFIXES:
            continue
        try:
            files[rel.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError:
            continue
    return files


def load_state() -> dict[str, str]:
    if STATE.exists():
        try:
            return dict(json.loads(STATE.read_text(encoding="utf-8")).get("files", {}))
        except Exception:
            return {}
    return {}


def save_state(files: dict[str, str]) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "files": files,
    }
    STATE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv: list[str]) -> int:
    files = scan()
    if "--update" in argv or "--reset" in argv:
        save_state(files)
        print(json.dumps({"status": "updated", "files": len(files)}, ensure_ascii=True))
        return 0

    old = load_state()
    if not old:
        save_state(files)
        print(json.dumps({"status": "baseline_created", "files": len(files)}, ensure_ascii=True))
        return 0

    added = sorted(k for k in files if k not in old)
    removed = sorted(k for k in old if k not in files)
    changed = sorted(k for k in files if k in old and files[k] != old[k])

    result = {
        "status": "changed" if (added or removed or changed) else "unchanged",
        "added": added,
        "removed": removed,
        "changed": changed,
    }
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 2 if result["status"] == "changed" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
