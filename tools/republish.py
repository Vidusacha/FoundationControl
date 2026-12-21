"""Перепубликация существующего запуска после правки labels.json.

    python tools/republish.py --run-id 20261220_153150

Снимки и OCR не повторяются: читается parsed.csv, применяются отметки,
записываются data/progress.xlsx и (если включены) Google Sheets.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.capture import RunContext, save_manifest  # noqa: E402
from src.config import load_config, resolve_path  # noqa: E402
from src.excel import ExcelPublisher  # noqa: E402
from src.labels import apply_labels, read_csv_rows  # noqa: E402
from src.sheets import SheetsPublisher  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Переопубликовать запуск с новыми отметками")
    parser.add_argument("--run-id", default=None, help="По умолчанию — последний запуск")
    parser.add_argument("--config", default=None)
    args = parser.parse_args()

    config = load_config(args.config)
    runs_dir = resolve_path(config.get("capture", {}).get("out_dir", "data/runs"))
    if args.run_id:
        run_root = runs_dir / args.run_id
    else:
        candidates = sorted(path for path in runs_dir.iterdir() if path.is_dir())
        if not candidates:
            raise SystemExit("Нет запусков в data/runs")
        run_root = candidates[-1]
    if not run_root.exists():
        raise SystemExit(f"Запуск не найден: {run_root}")

    manifest = json.loads((run_root / "manifest.json").read_text(encoding="utf-8"))
    ctx = RunContext(manifest["run_id"], run_root, run_root / "shots", run_root / "manifest.json")
    rows, labels_file, stats = apply_labels(ctx, read_csv_rows(run_root / "parsed.csv"))
    manifest["labels"] = {"file": str(labels_file), **stats}

    excel_result = ExcelPublisher(config).publish(ctx, manifest, rows, replace_run_id=ctx.run_id)
    sheets_result = SheetsPublisher(config).publish_run(
        ctx, manifest, rows, replace_run_id=ctx.run_id
    )
    manifest["excel"] = excel_result
    manifest["sheets"] = sheets_result
    save_manifest(ctx, manifest)

    print(
        json.dumps(
            {
                "status": "ok",
                "run_id": ctx.run_id,
                "labels": manifest["labels"],
                "excel": excel_result,
                "sheets": sheets_result,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
