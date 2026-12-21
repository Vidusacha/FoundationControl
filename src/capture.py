"""Создание папки запуска, снимков окна и manifest.json (шаг 5)."""
from __future__ import annotations

import hashlib
import json
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageGrab, ImageStat

from .config import resolve_path
from .window import WindowInfo, focus_window, get_window_rect


@dataclass(frozen=True)
class RunContext:
    run_id: str
    root: Path
    shots_dir: Path
    manifest_path: Path


def make_run_id(now: datetime | None = None) -> str:
    return (now or datetime.now()).strftime("%Y%m%d_%H%M%S")


def create_run(config: dict[str, Any], run_id: str | None = None) -> tuple[RunContext, dict[str, Any]]:
    root = resolve_path(config.get("capture", {}).get("out_dir", "data/runs"))
    run_id = run_id or make_run_id()
    run_root = root / run_id
    shots_dir = run_root / "shots"
    shots_dir.mkdir(parents=True, exist_ok=True)

    ctx = RunContext(run_id, run_root, shots_dir, run_root / "manifest.json")
    manifest: dict[str, Any] = {
        "run_id": run_id,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "status": "running",
        "game": {},
        "steps": [],
    }
    save_manifest(ctx, manifest)
    return ctx, manifest


def save_manifest(ctx: RunContext, manifest: dict[str, Any]) -> None:
    """Атомарная запись, чтобы прерванный запуск не оставил битый JSON."""
    manifest["updated_at"] = datetime.now().isoformat(timespec="seconds")
    fd, temporary = tempfile.mkstemp(prefix="manifest_", suffix=".json", dir=str(ctx.root))
    try:
        with open(fd, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=2)
        Path(temporary).replace(ctx.manifest_path)
    finally:
        if Path(temporary).exists():
            Path(temporary).unlink()


def file_hash(path: str | Path) -> str:
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return digest[:16]


def capture_window(
    ctx: RunContext,
    window: WindowInfo,
    name: str,
    config: dict[str, Any] | None = None,
    focus: bool = True,
) -> Path:
    """Снять окно игры и сохранить в shots/<name>.png."""
    if focus:
        focus_window(window.hwnd)
        settle = (config or {}).get("game", {}).get("settle_seconds", 0.4)
        time.sleep(float(settle))

    left, top, right, bottom = get_window_rect(window.hwnd)
    path = ctx.shots_dir / f"{name}.png"
    # pyautogui.screenshot() снимает только Primary и дает черный кадр,
    # если окно находится на втором мониторе. ImageGrab умеет все экраны.
    screenshot = ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True)
    screenshot.save(path)
    return path


def is_blank_capture(path: str | Path) -> bool:
    """Пустой/чёрный кадр: почти нулевое стандартное отклонение по каналам."""
    with Image.open(path) as image:
        stat = ImageStat.Stat(image.convert("RGB"))
    return all(value < 1.0 for value in stat.stddev)


def make_step(
    seq: int,
    screen_id: str,
    image_path: str | Path,
    ctx: RunContext,
    click: dict[str, Any] | None = None,
    ocr_preview: str | None = None,
) -> dict[str, Any]:
    image = Path(image_path)
    return {
        "seq": seq,
        "screen_id": screen_id,
        "image": str(image.relative_to(ctx.root)).replace("\\", "/"),
        "image_hash": file_hash(image),
        "click": click,
        "ocr_preview": ocr_preview,
        "captured_at": datetime.now().isoformat(timespec="seconds"),
    }


def add_step(ctx: RunContext, manifest: dict[str, Any], step: dict[str, Any]) -> None:
    manifest["steps"].append(step)
    save_manifest(ctx, manifest)


def finish_run(
    ctx: RunContext, manifest: dict[str, Any], status: str = "ok", error: str | None = None
) -> None:
    manifest["status"] = status
    manifest["finished_at"] = datetime.now().isoformat(timespec="seconds")
    if error:
        manifest["error"] = error
    save_manifest(ctx, manifest)
