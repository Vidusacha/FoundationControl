"""Публикация результатов в Google Sheets (шаг 8, картинки — шаг 11b).

При Sheets.disabled=true модуль ничего не отправляет, но сохраняет payload
в папке запуска — удобно для проверки и ручной вставки.

Скриншоты загружаются в отдельную папку Google Drive и вставляются в лист
`screens` формулой =IMAGE(...). Для этого нужен включённый Drive API.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseUpload

from .capture import RunContext
from .config import resolve_path
from .parse import FIELDS
from .utils import retry_call

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

RUN_HEADERS = ["run_id", "started_at", "finished_at", "status", "steps", "dry_run", "title"]
SCREEN_HEADERS = [
    "run_id",
    "seq",
    "screen_id",
    "image",
    "image_hash",
    "ocr_preview",
    "picture",
    "picture_url",
]

SYSTEM_METRIC_HEADERS = [
    "timestamp",
    "metric_name",
    "value",
    "module",
    "run_id",
    "tags",
]


def _column_letter(index: int) -> str:
    letters = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters or "A"


def _escape_drive_query(value: str) -> str:
    return str(value).replace("\\", "\\\\").replace("'", "\\'")


class SheetsPublisher:
    def __init__(self, config: dict[str, Any]):
        self.config = config
        sheet_cfg = config.get("sheets", {})
        self.enabled = bool(sheet_cfg.get("enabled", False))
        self.spreadsheet_id = str(sheet_cfg.get("spreadsheet_id", ""))
        self.credentials_path = resolve_path(
            sheet_cfg.get("credentials_path", "secrets/service_account.json")
        )
        worksheets = sheet_cfg.get("worksheets", {})
        self.names = {
            "runs": worksheets.get("runs", "runs"),
            "screens": worksheets.get("screens", "screens"),
            "metrics": worksheets.get("metrics", "metrics"),
            "system_metrics": worksheets.get("system_metrics", "system_metrics"),
        }

        image_cfg = sheet_cfg.get("images", {})
        self.image_upload = bool(image_cfg.get("upload", True))
        self.image_folder_name = str(image_cfg.get("folder_name", "FoundationControlScreens"))
        self.image_folder_id = str(image_cfg.get("folder_id", "")).strip()
        self.shared_drive_id = str(image_cfg.get("shared_drive_id", "")).strip()
        self.image_public = bool(image_cfg.get("public", True))
        self.image_height = int(image_cfg.get("row_height", 160))
        self.image_local_note = str(
            image_cfg.get("local_note", "см. D:/temp/FoundationControl_images.xlsx")
        )

        self._service: Any | None = None
        self._drive: Any | None = None
        self._uploaded_files: dict[str, str] = {}

        # Retries
        h_cfg = config.get("hardening", {})
        r_cfg = h_cfg.get("retries", {})
        t_cfg = h_cfg.get("timeouts", {})
        self.max_retries = int(r_cfg.get("max_retries", 3))
        self.retry_delay = float(r_cfg.get("retry_delay", 2.0))
        self.timeout = float(t_cfg.get("sheets_seconds", 60.0))

    def _credentials(self) -> Credentials:
        if not self.credentials_path.exists():
            raise FileNotFoundError(f"Нет service account JSON: {self.credentials_path}")
        return Credentials.from_service_account_file(
            str(self.credentials_path), scopes=SCOPES
        )

    def service(self) -> Any:
        if self._service is not None:
            return self._service
        if not self.enabled:
            raise RuntimeError("Google Sheets отключён в конфиге (sheets.enabled=false)")
        if not self.spreadsheet_id:
            raise RuntimeError("Не задан sheets.spreadsheet_id")

        def _build_service():
            return build("sheets", "v4", credentials=self._credentials(), cache_discovery=False)

        self._service = retry_call(_build_service, self.max_retries, self.retry_delay, timeout=self.timeout)
        return self._service

    def drive_service(self) -> Any:
        if self._drive is not None:
            return self._drive
        if not self.image_upload:
            raise RuntimeError("Загрузка картинок отключена (sheets.images.upload=false)")

        def _build_drive():
            return build("drive", "v3", credentials=self._credentials(), cache_discovery=False)

        self._drive = retry_call(_build_drive, self.max_retries, self.retry_delay, timeout=self.timeout)
        return self._drive

    def _run_id_rows(self, name: str) -> list[tuple[int, str]]:
        response = (
            self.service()
            .spreadsheets()
            .values()
            .get(spreadsheetId=self.spreadsheet_id, range=f"{name}!A:A")
            .execute()
        )
        return [
            (index + 1, str(row[0]))
            for index, row in enumerate(response.get("values", []))
            if row
        ]

    def _sheet_id(self, name: str) -> int:
        spreadsheet = (
            self.service().spreadsheets().get(spreadsheetId=self.spreadsheet_id).execute()
        )
        for sheet in spreadsheet.get("sheets", []):
            if sheet["properties"]["title"] == name:
                return int(sheet["properties"]["sheetId"])
        raise KeyError(f"Лист не найден: {name}")

    def ensure_sheet(self, name: str, headers: list[str]) -> None:
        service = self.service()
        spreadsheet = service.spreadsheets().get(spreadsheetId=self.spreadsheet_id).execute()
        existing = {sheet["properties"]["title"] for sheet in spreadsheet.get("sheets", [])}
        if name not in existing:
            service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body={"requests": [{"addSheet": {"properties": {"title": name}}}]},
            ).execute()

        header_check = (
            service.spreadsheets()
            .values()
            .get(spreadsheetId=self.spreadsheet_id, range=f"{name}!1:1")
            .execute()
        )
        current = header_check.get("values", [[]])[0] if header_check.get("values") else []
        if not current:
            service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range=f"{name}!A1",
                valueInputOption="RAW",
                body={"values": [headers]},
            ).execute()
            return
        if current[: len(headers)] == headers:
            return
        if len(current) < len(headers):
            service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range=f"{name}!{_column_letter(len(current) + 1)}1",
                valueInputOption="RAW",
                body={"values": [headers[len(current) :]]},
            ).execute()
        else:
            service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range=f"{name}!A1:{_column_letter(len(headers))}1",
                valueInputOption="RAW",
                body={"values": [headers]},
            ).execute()

    def publish_system_metrics(self, metrics: list[Any], replace_run_id: str | None = None) -> dict[str, Any]:
        """Publishes system-wide metrics to a separate sheet in Google Sheets."""
        if not self.enabled:
            return {"status": "disabled"}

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

        added = self.append_rows(
            self.names["system_metrics"], SYSTEM_METRIC_HEADERS, metric_rows, replace_run_id
        )
        return {"status": "ok", "added": added}

    def append_rows(
        self,
        name: str,
        headers: list[str],
        rows: list[list[Any]],
        replace_run_id: str | None = None,
        value_input_option: str = "RAW",
    ) -> int:
        if not rows:
            return 0

        def _do_append() -> int:
            self.ensure_sheet(name, headers)
            pairs = self._run_id_rows(name)
            if replace_run_id:
                targets = [index for index, run_id in pairs if run_id == replace_run_id]
                if targets:
                    sheet_id = self._sheet_id(name)
                    requests = [
                        {
                            "deleteDimension": {
                                "range": {
                                    "sheetId": sheet_id,
                                    "dimension": "ROWS",
                                    "startIndex": index - 1,
                                    "endIndex": index,
                                }
                            }
                        }
                        for index in sorted(targets, reverse=True)
                    ]
                    self.service().spreadsheets().batchUpdate(
                        spreadsheetId=self.spreadsheet_id, body={"requests": requests}
                    ).execute()
                fresh = rows
            else:
                existing = {run_id for _, run_id in pairs}
                fresh = [row for row in rows if not row or str(row[0]) not in existing]

            if not fresh:
                return 0

            self.service().spreadsheets().values().append(
                spreadsheetId=self.spreadsheet_id,
                range=f"{name}!A1",
                valueInputOption=value_input_option,
                insertDataOption="INSERT_ROWS",
                body={"values": fresh},
            ).execute()
            return len(fresh)

        return retry_call(_do_append, self.max_retries, self.retry_delay, timeout=self.timeout)


    def _ensure_image_folder(self, drive: Any) -> str:
        if self.image_folder_id:
            return self.image_folder_id

        name = _escape_drive_query(self.image_folder_name)
        query = (
            f"name = '{name}' and mimeType = 'application/vnd.google-apps.folder' "
            "and trashed = false"
        )
        list_kwargs: dict[str, Any] = {
            "q": query,
            "fields": "files(id,name)",
            "pageSize": 10,
            "supportsAllDrives": True,
            "includeItemsFromAllDrives": True,
        }
        create_kwargs: dict[str, Any] = {"fields": "id", "supportsAllDrives": True}
        body: dict[str, Any] = {
            "name": self.image_folder_name,
            "mimeType": "application/vnd.google-apps.folder",
        }
        if self.shared_drive_id:
            escaped_drive = _escape_drive_query(self.shared_drive_id)
            query += f" and '{escaped_drive}' in parents"
            list_kwargs.update(
                {"q": query, "corpora": "drive", "driveId": self.shared_drive_id}
            )
            body["parents"] = [self.shared_drive_id]
        else:
            list_kwargs["spaces"] = "drive"

        response = drive.files().list(**list_kwargs).execute()
        files = response.get("files", [])
        if files:
            return str(files[0]["id"])
        created = drive.files().create(body=body, **create_kwargs).execute()
        return str(created["id"])

    def _make_public(self, drive: Any, file_id: str) -> None:
        if not self.image_public:
            return
        try:
            drive.permissions().create(
                fileId=file_id,
                body={"type": "anyone", "role": "reader"},
                fields="id",
                supportsAllDrives=True,
            ).execute()
        except HttpError as exc:
            # 409 — разрешение уже есть; это нормально при повторной публикации.
            if exc.resp.status != 409:
                raise

    def _upload_image(self, drive: Any, folder_id: str, ctx: RunContext, step: dict[str, Any]) -> dict[str, Any]:
        raw = str(step.get("image", ""))
        path = Path(raw)
        if not path.is_absolute():
            path = ctx.root / path
        if not path.exists():
            return {"url": "", "formula": "", "error": f"нет файла: {raw}"}

        cache_key = f"{step.get('image_hash', '')}_{path.name}"
        file_id = self._uploaded_files.get(cache_key)
        if not file_id:
            file_name = f"{ctx.run_id}_{path.name}"
            query = (
                f"'{_escape_drive_query(folder_id)}' in parents "
                f"and name = '{_escape_drive_query(file_name)}' and trashed = false"
            )
            found = (
                drive.files()
                .list(
                    q=query,
                    spaces="drive",
                    fields="files(id)",
                    pageSize=10,
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True,
                )
                .execute()
            )
            files = found.get("files", [])
            if files:
                file_id = str(files[0]["id"])
            else:
                media = MediaIoBaseUpload(
                    io.BytesIO(path.read_bytes()), mimetype="image/png", resumable=False
                )
                created = (
                    drive.files()
                    .create(
                        body={"name": file_name, "parents": [folder_id]},
                        media_body=media,
                        fields="id",
                        supportsAllDrives=True,
                    )
                    .execute()
                )
                file_id = str(created["id"])
            self._uploaded_files[cache_key] = file_id

        warning = ""
        try:
            self._make_public(drive, file_id)
        except Exception as exc:  # noqa: BLE001 — ссылка может быть видна и без public
            warning = f"не удалось сделать public: {type(exc).__name__}"
        url = f"https://drive.google.com/uc?export=view&id={file_id}"
        return {
            "url": url,
            "formula": f'=IMAGE("{url}", 4)',
            "file_id": file_id,
            "warning": warning,
        }

    def prepare_images(self, ctx: RunContext, manifest: dict[str, Any]) -> dict[str, Any]:
        if not self.enabled or not self.image_upload:
            # =IMAGE() в этом табличном проекте не отрисовывает даже публичные
            # URL (#N/A), поэтому в Sheets оставляем только ссылку на локальный Excel.
            for step in manifest.get("steps", []):
                step["image_url"] = ""
                step["image_formula"] = self.image_local_note
            return {"status": "disabled"}
        errors: list[str] = []
        try:
            drive = self.drive_service()
            folder_id = self._ensure_image_folder(drive)
        except Exception as exc:  # noqa: BLE001 — строки важнее картинок
            message = f"{type(exc).__name__}: {str(exc)[:180]}"
            for step in manifest.get("steps", []):
                step["image_url"] = ""
                step["image_formula"] = ""
            return {"status": "error", "uploaded": 0, "errors": [message]}
        for step in manifest.get("steps", []):
            try:
                info = self._upload_image(drive, folder_id, ctx, step)
            except Exception as exc:  # noqa: BLE001 — картинки не должны ломать таблицу
                info = {"url": "", "formula": ""}
                message = f"{step.get('seq')}: {type(exc).__name__}: {str(exc)[:180]}"
                if "storage quota" in str(exc).casefold():
                    message += " | нужен sheets.images.folder_id или shared_drive_id на Shared Drive"
                errors.append(message)
            step["image_url"] = info.get("url", "")
            step["image_formula"] = info.get("formula", "")
        return {
            "status": "ok" if not errors else "partial",
            "folder_id": folder_id,
            "uploaded": len(manifest.get("steps", [])),
            "errors": errors,
        }

    def _format_picture_columns(self, rows_count: int) -> None:
        if not self.image_upload or rows_count <= 0:
            return
        try:
            sheet_id = self._sheet_id(self.names["screens"])
            picture_index = SCREEN_HEADERS.index("picture")
            requests = [
                {
                    "updateDimensionProperties": {
                        "range": {
                            "sheetId": sheet_id,
                            "dimension": "COLUMNS",
                            "startIndex": picture_index,
                            "endIndex": picture_index + 1,
                        },
                        "properties": {"pixelSize": 360},
                        "fields": "pixelSize",
                    }
                },
                {
                    "updateDimensionProperties": {
                        "range": {
                            "sheetId": sheet_id,
                            "dimension": "ROWS",
                            "startIndex": 1,
                            "endIndex": rows_count + 1,
                        },
                        "properties": {"pixelSize": self.image_height},
                        "fields": "pixelSize",
                    }
                },
            ]
            self.service().spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id, body={"requests": requests}
            ).execute()
        except Exception:  # noqa: BLE001 — форматирование не критично
            pass

    def publish_run(
        self,
        ctx: RunContext,
        manifest: dict[str, Any],
        rows: list[dict[str, Any]],
        replace_run_id: str | None = None,
    ) -> dict[str, Any]:
        run_id = manifest["run_id"]
        images = self.prepare_images(ctx, manifest)
        run_row = [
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
                step.get("image_formula", ""),
                step.get("image_url", ""),
            ]
            for step in manifest.get("steps", [])
        ]
        metric_rows = [
            [row.get(field, "") for field in FIELDS]
            for row in rows
            if row.get("needed", True)
        ]

        payload = {
            "spreadsheet_id": self.spreadsheet_id,
            "runs": run_row,
            "screens": screen_rows,
            "metrics": metric_rows,
            "images": {"status": images.get("status", "disabled")},
        }
        payload_path = ctx.root / "sheets_payload.json"
        payload_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        if not self.enabled:
            return {"status": "disabled", "payload": str(payload_path), "images": images}

        added = {
            "runs": self.append_rows(
                self.names["runs"], RUN_HEADERS, run_row, replace_run_id
            ),
            "screens": self.append_rows(
                self.names["screens"],
                SCREEN_HEADERS,
                screen_rows,
                replace_run_id,
                value_input_option="USER_ENTERED",
            ),
            "metrics": self.append_rows(
                self.names["metrics"], FIELDS, metric_rows, replace_run_id
            ),
        }
        self._format_picture_columns(len(screen_rows))
        return {
            "status": "ok",
            "added": added,
            "images": images,
            "payload": str(payload_path),
        }
