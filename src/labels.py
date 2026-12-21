"""Отметки «нужно / не нужно для трекинга» (шаг 8d).

Файл labels.json лежит рядом со снимками конкретного запуска:
    data/runs/<run_id>/labels.json

Пользователь меняет только поле needed у конкретных row_id с true на false.
Строки с needed=false остаются в parsed.csv, но не попадают в Excel/Google Sheets.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .capture import RunContext
from .parse import FIELDS

LABELS_FILE = "labels.json"


def labels_path(ctx: RunContext) -> Path:
    return ctx.root / LABELS_FILE


def ensure_labels(ctx: RunContext, rows: list[dict[str, Any]]) -> Path:
    """Создать шаблон отметок, если его ещё нет."""
    path = labels_path(ctx)
    if not path.exists():
        payload = {
            "_comment": "Поставьте needed=false у строк, которые не нужны для трекинга. Потом: python tools/republish.py --run-id <run_id>",
            "defaults": {"needed": True},
            "rows": {
                row["row_id"]: {
                    "needed": True,
                    "screen": row.get("screen", ""),
                    "source": row.get("source", ""),
                    "value": row.get("value", ""),
                }
                for row in rows
            },
        }
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def apply_labels(
    ctx: RunContext, rows: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], Path, dict[str, int]]:
    path = ensure_labels(ctx, rows)
    data = json.loads(path.read_text(encoding="utf-8"))
    default = bool(data.get("defaults", {}).get("needed", True))
    overrides = data.get("rows", {})

    stats = {"total": len(rows), "needed": 0, "skipped": 0}
    for row in rows:
        override = overrides.get(row["row_id"])
        needed = bool(override.get("needed", default)) if isinstance(override, dict) else default
        row["needed"] = needed
        stats["needed" if needed else "skipped"] += 1
    return rows, path, stats


def read_csv_rows(path: str | Path) -> list[dict[str, Any]]:
    """Прочитать parsed.csv, приведя needed/confidence к нужным типам."""
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["needed"] = str(row.get("needed", "True")).casefold() in ("true", "1", "yes")
        try:
            row["confidence"] = int(row.get("confidence", 0))
        except (TypeError, ValueError):
            row["confidence"] = 0
    return [{field: row.get(field, "") for field in FIELDS} for row in rows]
