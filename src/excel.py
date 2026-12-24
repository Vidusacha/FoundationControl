"""Локальный Excel-файл прогресса (шаг 8b, картинки — шаг 11e).

Основной файл (по умолчанию data/progress.xlsx) содержит runs/screens/metrics.
Дополнительная копия в D:/temp встраивает скриншоты прямо в лист screens —
Google Sheets не смог отрисовать =IMAGE() даже для публичных URL.
Повторный запуск добавляет строки только для новых run_id.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as ExcelImage
from PIL import Image as PILImage

from .capture import RunContext
from .config import PROJECT_ROOT, resolve_path
from .parse import FIELDS
from .sheets import RUN_HEADERS, SCREEN_HEADERS, SYSTEM_METRIC_HEADERS

def _column_letter(index: int) -> str:
    letters = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters or "A"


class ExcelPublisher:
    def __init__(self, config: dict[str, Any]):
        excel_cfg = config.get("excel", {})
        self.enabled = bool(excel_cfg.get("enabled", True))
        self.path = resolve_path(excel_cfg.get("path", "data/progress.xlsx"))
        images_cfg = excel_cfg.get("images", {})
        self.images_enabled = bool(images_cfg.get("embed", True))
        self.images_path = resolve_path(
            images_cfg.get("path", "D:/temp/FoundationControl_images.xlsx")
        )
        self.thumb_dir = resolve_path(
            images_cfg.get("thumb_dir", "D:/temp/FoundationControlScreens")
        )
        self.thumb_width = max(120, int(images_cfg.get("thumb_width", 400)))

    @staticmethod
    def _ensure_sheet(workbook: Workbook, name: str, headers: list[str]) -> Any:
        if name in workbook.sheetnames:
            sheet = workbook[name]
        else:
            sheet = workbook.create_sheet(name)
        if sheet.max_row == 1 and all(cell.value is None for cell in sheet[1]):
            sheet.append(headers)
            return sheet
        current = [cell.value for cell in sheet[1]]
        if current[: len(headers)] != headers:
            for index, header in enumerate(headers, start=1):
                if index > len(current) or current[index - 1] != header:
                    sheet.cell(row=1, column=index, value=header)
        # Исторический баг:old-версии писали заголовок ещё и во вторую строку.
        if sheet.max_row >= 2:
            second = [cell.value for cell in sheet[2]]
            if second and second[0] == headers[0] and second[1] == headers[1]:
                sheet.delete_rows(2)
        return sheet

    @staticmethod
    def _append_fresh(
        sheet: Any,
        headers: list[str],
        rows: list[list[Any]],
        replace_run_id: str | None = None,
    ) -> int:
        if replace_run_id:
            for row_index in range(sheet.max_row, 1, -1):
                if str(sheet.cell(row_index, 1).value) == replace_run_id:
                    sheet.delete_rows(row_index)
            fresh = rows
        else:
            existing = {
                str(row[0].value)
                for row in sheet.iter_rows(min_row=2, max_col=1)
                if row and row[0].value is not None
            }
            fresh = [row for row in rows if not row or str(row[0]) not in existing]
        for row in fresh:
            sheet.append(row)
        return len(fresh)

    def _embed_images(self, ctx: RunContext, manifest: dict[str, Any], replace_run_id: str | None = None) -> dict[str, Any]:
        """Собрать D:/temp/FoundationControl_images.xlsx из основного progress.xlsx.

        В лист screens встраиваются миниатюры всех снимков всех запусков.
        Файл пересобирается заново — так не остается дублей и старых картинок.
        """
        if not self.images_enabled:
            return {"status": "disabled"}

        self.thumb_dir.mkdir(parents=True, exist_ok=True)

        # Основной файл уже сохранен publish(); берем его как источник данных.
        if not self.path.exists():
            return {"status": "error", "error": f"нет основного файла: {self.path}"}
        workbook = load_workbook(self.path)
        sheet = self._ensure_sheet(workbook, "screens", SCREEN_HEADERS)
        if sheet.cell(row=1, column=1).value != SCREEN_HEADERS[0]:
            for offset, header in enumerate(SCREEN_HEADERS, start=1):
                sheet.cell(row=1, column=offset, value=header)

        # Чистим прежние встроенные картинки — они будут добавлены заново.
        sheet._images = []

        # Индекс строк: (run_id, seq) -> номер строки.
        row_index: dict[tuple[str, str], int] = {}
        for row_number in range(2, sheet.max_row + 1):
            run_value = sheet.cell(row=row_number, column=1).value
            seq_value = sheet.cell(row=row_number, column=2).value
            if run_value is not None and seq_value is not None:
                row_index[(str(run_value), str(seq_value))] = row_number

        added_count = 0
        runs_root = ctx.root.parent
        for manifest_path in sorted(runs_root.glob("*/manifest.json")):
            try:
                run_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001 — битый манифест не ломает Excel
                continue
            run_id = str(run_manifest.get("run_id", manifest_path.parent.name))
            run_root = manifest_path.parent
            for step in run_manifest.get("steps", []):
                image_path = run_root / str(step.get("image", ""))
                if not image_path.exists():
                    continue
                key = (run_id, str(step.get("seq", "")))
                target_row = row_index.get(key)
                if target_row is None:
                    continue
                try:
                    thumb_name = f"{run_id}_{step.get('seq')}_{image_path.name}"
                    thumb_path = self.thumb_dir / thumb_name
                    with PILImage.open(image_path) as image:
                        width, height = image.size
                        scaled_height = max(1, int(height * self.thumb_width / width))
                        image.thumbnail((self.thumb_width, scaled_height))
                        image.save(thumb_path, "PNG")

                    embedded = ExcelImage(str(thumb_path))
                    sheet.row_dimensions[target_row].height = 120
                    sheet.add_image(embedded, f"{_column_letter(7)}{target_row}")
                    added_count += 1
                except Exception as exc:  # noqa: BLE001 — одна картинка не ломает файл
                    print(f"Ошибка встраивания {run_id}/{step.get('seq')}: {exc}")

        self.images_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            workbook.save(self.images_path)
            return {"status": "ok", "path": str(self.images_path), "added": added_count}
        except (PermissionError, OSError) as exc:
            # Файл может быть открыт в Excel. Данные уже сохранены в self.path,
            # поэтому картинки не должны ронять весь прогон.
            fallback = self.images_path.with_name(
                f"{self.images_path.stem}_{ctx.run_id}{self.images_path.suffix}"
            )
            try:
                workbook.save(fallback)
                return {
                    "status": "partial",
                    "path": str(fallback),
                    "added": added_count,
                    "warning": (
                        f"основной файл занят ({type(exc).__name__}); "
                        f"записано в {fallback.name}"
                    ),
                }
            except Exception as fallback_exc:  # noqa: BLE001
                return {
                    "status": "error",
                    "added": 0,
                    "error": (
                        f"{type(exc).__name__}: {exc} | fallback "
                        f"{type(fallback_exc).__name__}: {fallback_exc}"
                    ),
                }

    def publish(
        self,
        ctx: RunContext,
        manifest: dict[str, Any],
        rows: list[dict[str, Any]],
        replace_run_id: str | None = None,
    ) -> dict[str, Any]:
        if not self.enabled:
            return {"status": "disabled"}

        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            workbook = load_workbook(self.path)
        else:
            workbook = Workbook()
            default = workbook.active
            if default.max_row == 1 and all(cell.value is None for cell in default[1]):
                workbook.remove(default)

        run_id = manifest["run_id"]
        run_rows = [
            [
                run_id,
                manifest.get("started_at", ""),
                manifest.get("finished_at", ""),
                manifest.get("status", ""),
                len(manifest.get("steps", [])),
                manifest.get("game", {}).get("dry_run", False),
                manifest.get("game", {}).get("title", ""),
            ]
        ]
        screen_rows = [
            [
                run_id,
                step["seq"],
                step["screen_id"],
                step["image"],
                step["image_hash"],
                step.get("ocr_preview", ""),
                str(ctx.root / step["image"]),
                step.get("image_url", ""),
            ]
            for step in manifest.get("steps", [])
        ]
        metric_rows = [
            [row.get(field, "") for field in FIELDS]
            for row in rows
            if row.get("needed", True)
        ]

        added = {
            "runs": self._append_fresh(
                self._ensure_sheet(workbook, "runs", RUN_HEADERS),
                RUN_HEADERS,
                run_rows,
                replace_run_id,
            ),
            "screens": self._append_fresh(
                self._ensure_sheet(workbook, "screens", SCREEN_HEADERS),
                SCREEN_HEADERS,
                screen_rows,
                replace_run_id,
            ),
            "metrics": self._append_fresh(
                self._ensure_sheet(workbook, "metrics", FIELDS),
                FIELDS,
                metric_rows,
                replace_run_id,
            ),
        }
        workbook.save(self.path)
        
        img_status = {"status": "disabled"}
        if self.images_enabled:
            try:
                img_status = self._embed_images(ctx, manifest, replace_run_id)
            except Exception as exc:  # noqa: BLE001 — картинки не роняют публикацию
                img_status = {
                    "status": "error",
                    "error": f"{type(exc).__name__}: {str(exc)[:200]}",
                }

        return {
            "status": "ok", 
            "path": str(self.path), 
            "added": added,
            "images": img_status
        }

    def publish_system_metrics(self, metrics: list[MetricEntry], replace_run_id: str | None = None) -> dict[str, Any]:
        """Publishes system-wide metrics to a separate sheet in Excel."""
        if not self.enabled:
            return {"status": "disabled"}

        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            workbook = Workbook()
        else:
            workbook = load_workbook(self.path)

        metric_rows = [
            [
                m.timestamp,
                m.metric_name,
                m.value,
                m.module,
                m.run_id,
                json.dumps(m.tags)
            ]
            for m in metrics
        ]

        added = self._append_fresh(
            self._ensure_sheet(workbook, "system_metrics", SYSTEM_METRIC_HEADERS),
            SYSTEM_METRIC_HEADERS,
            metric_rows,
            replace_run_id,
        )
        workbook.save(self.path)
        return {"status": "ok", "added": added}

