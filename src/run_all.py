"""Оркестратор полного прогона (шаг 9).

    python -m src.run_all --dry-run --max-steps 4 --no-close

Порядок: запуск/фокус игры → обход снимков → закрытие → OCR/парсинг → Sheets.
При ошибке папка запуска остаётся с manifest.status="error".
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from typing import Any, Sequence

from .capture import create_run, finish_run, make_run_id, save_manifest
from .config import load_config, resolve_path
from .crawler import crawl
from .excel import ExcelPublisher
from .labels import apply_labels
from .parse import process_run
from .sheets import SheetsPublisher
from .window import close_game, ensure_game


def setup_logging(config: dict[str, Any]) -> logging.Logger:
    level_name = str(config.get("logging", {}).get("level", "INFO")).upper()
    level = getattr(logging, level_name, logging.INFO)
    log_dir = resolve_path(config.get("logging", {}).get("dir", "data/logs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"run_{make_run_id()}.log"

    logger = logging.getLogger("foundationcontrol")
    logger.setLevel(level)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    logger.info("Log: %s", log_path)
    return logger


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FoundationControl: сбор прогресса игры")
    parser.add_argument("--config", default=None, help="Путь к config.json")
    parser.add_argument(
        "--dry-run",
        dest="dry_run",
        action="store_true",
        default=None,
        help="Не отправлять реальные клики",
    )
    parser.add_argument(
        "--real-clicks",
        dest="dry_run",
        action="store_false",
        help="Отправить реальные клики (только после согласования deny-list)",
    )
    parser.add_argument("--max-steps", type=int, default=None)
    parser.add_argument("--max-depth", type=int, default=None)
    parser.add_argument("--no-close", action="store_true", help="Не закрывать игру после сбора")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    config = load_config(args.config)
    if args.dry_run is not None:
        config["capture"]["dry_run"] = args.dry_run
    if args.max_steps is not None:
        config["capture"]["max_steps"] = args.max_steps
    if args.max_depth is not None:
        config["capture"]["max_depth"] = args.max_depth
    if args.no_close:
        config["game"]["close_after_capture"] = False

    logger = setup_logging(config)
    ctx: Any = None
    manifest: dict[str, Any] | None = None
    window: Any = None
    process: Any = None
    launched = False
    close_after = bool(config.get("game", {}).get("close_after_capture", True))

    try:
        logger.info("Поиск/запуск игры")
        window, process, launched = ensure_game(config)
        logger.info("Окно: hwnd=%s pid=%s launched=%s", window.hwnd, window.pid, launched)

        ctx, manifest = create_run(config)
        logger.info("Запуск %s", ctx.run_id)
        manifest = crawl(ctx, manifest, window, config)

        logger.info("OCR и парсинг")
        rows = process_run(ctx, manifest, config)
        rows, labels_file, label_stats = apply_labels(ctx, rows)
        manifest["parsed_rows"] = len(rows)
        manifest["labels"] = {"file": str(labels_file), **label_stats}
        logger.info("Отметки: %s", label_stats)

        logger.info("Публикация в локальный Excel")
        excel_result = ExcelPublisher(config).publish(ctx, manifest, rows)
        manifest["excel"] = excel_result

        logger.info("Публикация в Google Sheets")
        sheets_result = SheetsPublisher(config).publish_run(ctx, manifest, rows)
        manifest["sheets"] = sheets_result
        save_manifest(ctx, manifest)

        summary = {
            "status": "ok",
            "run_id": ctx.run_id,
            "steps": len(manifest["steps"]),
            "parsed_rows": len(rows),
            "labels": manifest["labels"],
            "excel": excel_result,
            "sheets": sheets_result,
            "manifest": str(ctx.manifest_path),
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:  # noqa: BLE001 — в оркестраторе важен любой сбой
        logger.exception("Прогон завершился ошибкой: %s", exc)
        if ctx is not None and manifest is not None:
            finish_run(ctx, manifest, "error", str(exc))
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 1
    finally:
        if close_after and window is not None and process is not None:
            logger.info("Закрытие игры")
            close_game(window.hwnd, process)


if __name__ == "__main__":
    raise SystemExit(main())
