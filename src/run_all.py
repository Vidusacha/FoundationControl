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

from .logging_setup import setup_run_logger
from .profiler import PerformanceProfiler
from .capture import create_run, finish_run, make_run_id, save_manifest, RunContext
from .cleanup import run_cleanup as cleanup_old_runs
from .config import load_config, resolve_path
from .crawler import crawl
from .excel import ExcelPublisher
from .labels import apply_labels
from .parse import process_run
from .sheets import SheetsPublisher
from .window import close_game, ensure_game
from .exceptions import RecoverableError
from .auditor import Auditor
from .anomaly_orchestrator import ActionOrchestrator
from .utils.environment import validate_environment
from .telemetry import TelemetryClient, AlertingManager, LogNotificationDriver, WebhookNotificationDriver, CSVNotificationDriver


def setup_logging(config: dict[str, Any]) -> logging.Logger:
    log_dir = resolve_path(config.get("logging", {}).get("dir", "data/logs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"run_{make_run_id()}.log"
    return setup_run_logger(config, log_path)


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
    parser.add_argument("--resume", action="store_true", help="Возобновить последний прерванный запуск")
    parser.add_argument("--audit", action="store_true", help="Запустить системный аудит вместо сбора данных")
    parser.add_argument("--remediate", action="store_true", help="Выполнить автоматическое исправление аномалий после аудита")
    parser.add_argument("--anomaly-response", action="store_true", help="Запустить автоматический отклик на аномалии на основе трендов")
    return parser.parse_args(argv)


def find_last_run(config: dict[str, Any], telemetry: Optional['TelemetryClient'] = None) -> tuple[RunContext, dict[str, Any]] | None:
    root = resolve_path(config.get("capture", {}).get("out_dir", "data/runs"))
    if not root.exists():
        return None
    
    runs = sorted([d for d in root.iterdir() if d.is_dir()], reverse=True)
    if not runs:
        return None
    
    for run_dir in runs:
        manifest_path = run_dir / "manifest.json"
        if manifest_path.exists():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                # A run is resumable if it was interrupted (status is 'running' or 'error')
                # or if it's just the last one. 
                if manifest.get("status") in ("running", "error"):
                    run_id = run_dir.name
                    ctx = RunContext(run_id, run_dir, run_dir / "shots", manifest_path, telemetry=telemetry)
                    return ctx, manifest
            except Exception:
                continue
    return None


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    config = load_config(args.config)
    validate_environment(config)
    if args.dry_run is not None:
        config["capture"]["dry_run"] = args.dry_run
    if args.max_steps is not None:
        config["capture"]["max_steps"] = args.max_steps
    if args.max_depth is not None:
        config["capture"]["max_depth"] = args.max_depth
    if args.no_close:
        config["game"]["close_after_capture"] = False

    logger = setup_logging(config)
    cleanup_old_runs(config)
    logger.info("Cleanup of old runs and logs completed")

    if args.audit:
        logger.info("Starting system audit...")
        auditor = Auditor(config)
        report_path = resolve_path("data/reports/health_report.md")
        auditor.run_audit(report_path)
        
        if args.remediate:
            logger.info("Starting automated remediation...")
            orchestrator = ActionOrchestrator(config)
            health_data = auditor.get_system_health()
            actions = orchestrator.orchestrate(health_data)
            if actions:
                logger.info("Remediation actions taken: %s", actions)
            else:
                logger.info("No remediation actions were necessary.")
        return 0
    
    # Telemetry setup
    telemetry_cfg = config.get("telemetry", {})
    telemetry_client = None
    if telemetry_cfg.get("enabled", True):
        telemetry_file = resolve_path(telemetry_cfg.get("file", "data/telemetry.jsonl"))
        alerting_manager = None
        alerting_cfg = telemetry_cfg.get("alerting", {})
        if alerting_cfg.get("enabled", True):
            drivers = []
            for d_cfg in alerting_cfg.get("drivers", []):
                d_type = d_cfg.get("type")
                if d_type == "log":
                    drivers.append(LogNotificationDriver())
                elif d_type == "webhook":
                    drivers.append(WebhookNotificationDriver(d_cfg["url"]))
                elif d_type == "csv":
                    drivers.append(CSVNotificationDriver(resolve_path(d_cfg["path"])))
            alerting_manager = AlertingManager(drivers)
        telemetry_client = TelemetryClient(telemetry_file, alerting_manager)

    ctx: Any = None
    manifest: dict[str, Any] | None = None
    window: Any = None
    process: Any = None
    launched = False
    close_after = bool(config.get("game", {}).get("close_after_capture", True))
    profiler: Any = None

    try:
        logger.info("Поиск/запуск игры")
        window, process, launched = ensure_game(config)
        logger.info("Окно: hwnd=%s pid=%s launched=%s", window.hwnd, window.pid, launched)

        if args.resume:
            last_run = find_last_run(config, telemetry=telemetry_client)
            if last_run:
                ctx, manifest = last_run
                logger.info("Возобновление запуска %s", ctx.run_id)
            else:
                logger.info("Не найдено прерванных запусков для возобновления. Начинаем новый.")
                ctx, manifest = create_run(config, telemetry=telemetry_client)
                logger.info("Запуск %s", ctx.run_id)
        else:
            ctx, manifest = create_run(config, telemetry=telemetry_client)
            logger.info("Запуск %s", ctx.run_id)

        if ctx:
            profiler = PerformanceProfiler(ctx.root / "metrics")
            ctx.profiler = profiler
            profiler.start()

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

        if args.anomaly_response:
            from .analysis_utils import AnalysisUtils
            from .automated_anomaly_responder import AutomatedAnomalyResponder
            from .recovery import RecoveryEngine
            from .notifications import NotificationManager
            
            logger.info("Starting automated anomaly response...")
            
            # Setup components
            notification_dir = resolve_path(config.get("notifications", {}).get("dir", "data/notifications"))
            notification_manager = NotificationManager(notification_dir)
            
            recovery_engine = RecoveryEngine(
                telemetry_client=telemetry_client,
                manifest=manifest,
                safety_lock_path=resolve_path("safety_mode.lock")
            )
            recovery_engine.setup_default_actions()
            
            responder = AutomatedAnomalyResponder(
                config=config,
                recovery_engine=recovery_engine,
                notification_manager=notification_manager,
                manifest=manifest,
                run_id=ctx.run_id
            )
            
            # Analyze trends
            metrics = AnalysisUtils.aggregate_metrics(ctx.profiler.metrics_dir)
            trends = AnalysisUtils.analyze_trends(metrics)
            
            if trends:
                logger.info("Trends detected: %s", trends)
                actions = responder.evaluate_trends(trends, context={"run_id": ctx.run_id})
                if actions:
                    logger.info("Automated actions taken: %s", actions)
                else:
                    logger.info("No automated actions taken based on trends.")
            else:
                logger.info("No significant trends detected for anomaly response.")

        summary = {
            "status": manifest.get("status", "ok"),
            "run_id": ctx.run_id,
            "steps": len(manifest.get("steps", [])),
            "parsed_rows": len(rows),
            "labels": manifest.get("labels", {}),
            "excel": excel_result,
            "sheets": sheets_result,
            "manifest": str(ctx.manifest_path),
        }
        if "errors" in manifest:
            summary["errors"] = manifest["errors"]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except BaseException as exc:  # noqa: BLE001 — в оркестраторе важен любой сбой

        logger.exception("Прогон завершился ошибкой: %s", exc)
        if isinstance(exc, RecoverableError):
            return 2
        if ctx is not None and manifest is not None:
            finish_run(ctx, manifest, "error", str(exc))
            if telemetry_client and telemetry_client.alerting_manager:
                telemetry_client.alerting_manager.notify_critical(ctx.run_id, str(exc), {"error": str(exc)})
        error_report = {"status": "error", "error": str(exc)}
        if ctx is not None and manifest is not None and "errors" in manifest:
            error_report["errors"] = manifest["errors"]
        print(json.dumps(error_report, ensure_ascii=False))
        return 1
    finally:
        if profiler:
            profiler.stop()
        if close_after and window is not None and process is not None:
            logger.info("Закрытие игры")
            close_game(window.hwnd, process)


if __name__ == "__main__":
    raise SystemExit(main())
