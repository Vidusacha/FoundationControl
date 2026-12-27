"""Обход кликабельных элементов окна игры (шаг 6).

Безопасный режим по умолчанию: config.capture.dry_run=true — клики НЕ отправляются,
но снимки и manifest пишутся. Реальные клики включаются только после явного
изменения конфига и согласования deny-list с пользователем.
"""
from __future__ import annotations

import re
import time
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import cv2
import numpy as np
import pyautogui
from PIL import Image

from .capture import (
    RunContext,
    add_step,
    capture_window,
    file_hash,
    finish_run,
    is_blank_capture,
    make_step,
    save_manifest,
)
from .config import resolve_path
from .ocr import OCRResult, recognize
from .window import WindowInfo, focus_window

TargetProvider = Callable[[str | Path, WindowInfo, dict[str, Any]], list["ClickTarget"]]


@dataclass(frozen=True)
class ClickTarget:
    x: int
    y: int
    label: str
    source: str
    confidence: int = 100

    @property
    def key(self) -> str:
        return f"{self.source}:{self.x//5}:{self.y//5}:{self.label.casefold()}"


def slugify(text: str, fallback: str = "target") -> str:
    slug = re.sub(r"[^0-9A-Za-z]+", "_", text, flags=re.UNICODE).strip("_").lower()
    return (slug[:24] or fallback)


def _absolute_point(rect: tuple[int, int, int, int], x: float, y: float) -> tuple[int, int]:
    left, top, right, bottom = rect
    width, height = right - left, bottom - top
    px = x * width if 0 <= x <= 1 else x
    py = y * height if 0 <= y <= 1 else y
    return (left + int(px), top + int(py))


def config_targets(rect: tuple[int, int, int, int], config: dict[str, Any]) -> list[ClickTarget]:
    """Явные точки из config.crawler.click_plan (доли 0..1 или пиксели окна)."""
    targets: list[ClickTarget] = []
    for item in config.get("crawler", {}).get("click_plan", []):
        if "x" not in item or "y" not in item:
            continue
        x, y = _absolute_point(rect, float(item["x"]), float(item["y"]))
        targets.append(
            ClickTarget(x, y, str(item.get("label", f"{x}x{y}")), "config")
        )
    return targets


DEFAULT_DENY_LABELS: tuple[str, ...] = (
    "exit",
    "quit",
    "close",
    "logout",
    "log out",
    "sign out",
    "выход",
    "выйти",
    "закрыть",
    "purchas",
    "buy",
    "pay",
    "delete",
    "uninstall",
)


def _deny_labels(config: dict[str, Any]) -> list[str]:
    crawler_cfg = config.get("crawler", {})
    safety_cfg = config.get("safety", {})
    labels: list[str] = []
    if crawler_cfg.get("use_default_deny_labels", True):
        labels.extend(DEFAULT_DENY_LABELS)
    labels.extend(str(item) for item in crawler_cfg.get("deny_labels", []))
    labels.extend(str(item) for item in safety_cfg.get("deny_words", []))
    return labels


def ocr_targets(
    image_path: str | Path,
    rect: tuple[int, int, int, int],
    config: dict[str, Any],
    ocr_result: OCRResult | None = None,
) -> list[ClickTarget]:
    """Кандидаты на клик по тексту: короткие подписи с высоким confidence."""
    crawler_cfg = config.get("crawler", {})
    if not crawler_cfg.get("use_ocr_targets", True):
        return []
    min_conf = int(config.get("ocr", {}).get("min_confidence", 40))
    min_length = int(crawler_cfg.get("min_label_length", 3))
    min_alpha = int(crawler_cfg.get("min_alpha_chars", 2))
    max_length = int(crawler_cfg.get("max_label_length", 20))
    title_bar = int(crawler_cfg.get("title_bar_height", 45))
    result = ocr_result or recognize(image_path, config)
    ignored_labels = [
        str(item) for item in config.get("tracking", {}).get("ignore_labels", [])
    ]

    targets: list[ClickTarget] = []
    scale_x = (rect[2] - rect[0]) / result.image_size[0]
    scale_y = (rect[3] - rect[1]) / result.image_size[1]
    for word in result.words:
        label = word.text.strip()
        if matched_label(label, ignored_labels):
            continue  # чат и прочее, что пользователь не хочет трекать
        alnum_count = sum(ch.isalnum() for ch in label)
        alpha_count = sum(ch.isalpha() for ch in label)
        if (
            word.conf < min_conf
            or len(label) > max_length
            or len(label) < min_length
            or alnum_count < min_length
            or alpha_count < min_alpha
        ):
            continue
        if len(set(label)) == 1:  # 'eee', 'aaa' и т.п. — шум
            continue
        center_x = (word.left + word.width / 2) * scale_x
        center_y = (word.top + word.height / 2) * scale_y
        if center_y <= title_bar:  # заголовок окна — не игровая кнопка
            continue
        targets.append(
            ClickTarget(
                rect[0] + int(center_x),
                rect[1] + int(center_y),
                label,
                "ocr",
                word.conf,
            )
        )
    return targets


def collect_targets(
    image_path: str | Path,
    window: WindowInfo,
    config: dict[str, Any],
    provider: TargetProvider | None = None,
    ocr_result: OCRResult | None = None,
) -> list[ClickTarget]:
    if provider is not None:
        targets = provider(image_path, window, config)
    else:
        targets = config_targets(window.rect, config) + ocr_targets(
            image_path, window.rect, config, ocr_result
        )

    seen: set[tuple[int, int]] = set()
    unique: list[ClickTarget] = []
    for target in targets:
        cell = (target.x // 5, target.y // 5)
        if cell in seen:
            continue
        seen.add(cell)
        unique.append(target)
    return unique


def load_deny_templates(config: dict[str, Any]) -> list[tuple[str, np.ndarray]]:
    templates: list[tuple[str, np.ndarray]] = []
    for raw in config.get("crawler", {}).get("deny_templates", []):
        path = resolve_path(raw)
        if not path.exists():
            continue
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if image is not None:
            templates.append((path.name, image))
    return templates


def find_template_regions(
    image_path: str | Path,
    templates: list[tuple[str, np.ndarray]],
    threshold: float,
) -> list[tuple[str, int, int, int, int]]:
    """Найти на экране запрещённые иконки; координаты относительно картинки."""
    screen = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if screen is None or not templates:
        return []
    regions: list[tuple[str, int, int, int, int]] = []
    seen: set[tuple[str, int, int]] = set()
    for name, template in templates:
        if template.shape[0] > screen.shape[0] or template.shape[1] > screen.shape[1]:
            continue
        result = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
        for y, x in zip(*np.where(result >= threshold)):
            cell = (name, int(x) // 10, int(y) // 10)
            if cell in seen:
                continue
            seen.add(cell)
            regions.append(
                (name, int(x), int(y), int(x) + template.shape[1], int(y) + template.shape[0])
            )
    return regions


def matched_label(text: str, labels: list[str]) -> str | None:
    lowered = text.casefold()
    for label in labels:
        needle = str(label).casefold().strip()
        if needle and needle in lowered:
            return needle
    return None


def nearby_texts(
    target: ClickTarget,
    rect: tuple[int, int, int, int],
    ocr_result: OCRResult | None,
    config: dict[str, Any],
) -> list[str]:
    """Слова OCR рядом с точкой клика — проверка «ожидаемого результата»."""
    if ocr_result is None:
        return []
    crawler_cfg = config.get("crawler", {})
    radius_x = int(crawler_cfg.get("context_radius_x", 80))
    radius_y = int(crawler_cfg.get("context_radius_y", 40))
    min_conf = int(config.get("ocr", {}).get("min_confidence", 40))
    image_width, image_height = ocr_result.image_size
    left, top, right, bottom = rect
    if right <= left or bottom <= top:
        return []
    scale_x = image_width / (right - left)
    scale_y = image_height / (bottom - top)
    target_x = (target.x - left) * scale_x
    target_y = (target.y - top) * scale_y
    found: list[str] = []
    for word in ocr_result.words:
        if word.conf < min_conf:
            continue
        center_x = word.left + word.width / 2
        center_y = word.top + word.height / 2
        if abs(center_x - target_x) <= radius_x and abs(center_y - target_y) <= radius_y:
            text = word.text.strip()
            if text:
                found.append(text)
    return found


def block_reason(
    target: ClickTarget,
    config: dict[str, Any],
    regions: list[tuple[str, int, int, int, int]],
    ocr_result: OCRResult | None = None,
    rect: tuple[int, int, int, int] | None = None,
) -> str | None:
    """Вернуть причину блокировки, если кликать НЕЛЬЗЯ. Ни одного исключения пользователя не обойти."""
    crawler_cfg = config.get("crawler", {})

    # 1) сама подпись цели
    deny_labels = _deny_labels(config)
    action = matched_label(target.label, crawler_cfg.get("action_labels", []))
    if action:
        return f"action:{action}"
    forbidden = matched_label(target.label, deny_labels)
    if forbidden:
        return f"denied:{forbidden}"

    # 2) OCR вокруг точки: если рядом написано exit/attack/leave — не кликаем
    context = (
        nearby_texts(target, rect, ocr_result, config)
        if rect is not None
        else []
    )
    if context:
        joined = " ".join(context)
        action = matched_label(joined, crawler_cfg.get("action_labels", []))
        if action:
            return f"action_context:{action}:{'|'.join(context[:4])}"
        forbidden = matched_label(joined, deny_labels)
        if forbidden:
            return f"denied_context:{forbidden}:{'|'.join(context[:4])}"

    # deny_rects задаются абсолютными экранными пикселями
    for item in crawler_cfg.get("deny_rects", []):
        if (
            float(item.get("left", 0)) <= target.x <= float(item.get("right", 0))
            and float(item.get("top", 0)) <= target.y <= float(item.get("bottom", 0))
        ):
            return "deny_region"

    for name, left, top, right, bottom in regions:
        if left <= target.x <= right and top <= target.y <= bottom:
            return f"deny_template:{name}"
    return None


def perform_click(target: ClickTarget, config: dict[str, Any], hwnd: int) -> bool:
    """Вернуть True, если клик реально отправлен."""
    if config.get("capture", {}).get("dry_run", True):
        return False
    focus_window(hwnd)
    pyautogui.click(target.x, target.y)
    return True


def _save_crawler_checkpoint(
    ctx: RunContext,
    queue: list[tuple[str, int, str | None]],
    visited_hashes: set[str],
    visited_targets: set[str],
) -> None:
    """Saves the current crawler state to a JSON file."""
    checkpoint_path = ctx.root / "crawler_checkpoint.json"
    data = {
        "queue": queue,
        "visited_hashes": list(visited_hashes),
        "visited_targets": list(visited_targets),
    }
    with open(checkpoint_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def crawl(
    ctx: RunContext,
    manifest: dict[str, Any],
    window: WindowInfo,
    config: dict[str, Any],
    provider: TargetProvider | None = None,
    throttle_factor: float = 1.0,
) -> dict[str, Any]:
    """Ограниченный DFS по экранам. Возвращает обновлённый manifest."""
    if ctx.telemetry:
        ctx.telemetry.emit("run_started", run_id=ctx.run_id, data={"step": len(manifest["steps"]), "screen_id": "base"})
    
    if ctx.profiler:
        ctx.profiler.collect_once()
        
    capture_cfg = config.get("capture", {})
    max_steps = int(capture_cfg.get("max_steps", 40))
    max_depth = int(capture_cfg.get("max_depth", 3))
    base_delay = float(capture_cfg.get("click_delay_seconds", 0.5))
    delay = base_delay * throttle_factor
    back_key = str(capture_cfg.get("back_key", "esc"))
    dry_run = bool(capture_cfg.get("dry_run", True))

    visited_hashes: set[str] = set()
    visited_targets: set[str] = set()
    queue: list[tuple[str, int, str | None]] = [("base", 0, None)]

    # Check for resumption
    checkpoint_path = ctx.root / "crawler_checkpoint.json"
    if manifest.get("resumed") and checkpoint_path.exists():
        try:
            with open(checkpoint_path, "r", encoding="utf-8") as f:
                checkpoint = json.load(f)
            queue = checkpoint.get("queue", [("base", 0, None)])
            visited_hashes = set(checkpoint.get("visited_hashes", []))
            visited_targets = set(checkpoint.get("visited_targets", []))
        except Exception:
            # If loading fails, we fall back to the default empty state
            pass

    manifest["game"] = {
        "hwnd": window.hwnd,
        "pid": window.pid,
        "title": window.title,
        "rect": list(window.rect),
        "dry_run": dry_run,
    }

    while queue and len(manifest["steps"]) < max_steps:
        screen_id, depth, _ = queue.pop(0)
        if ctx.telemetry:
            ctx.telemetry.emit("step_started", run_id=ctx.run_id, data={"step": len(manifest["steps"]), "screen_id": screen_id})
        try:
            res = capture_window(ctx, window, f"{len(manifest['steps']):03d}_{slugify(screen_id)}", config)
            if isinstance(res, tuple):
                base_path, base_image = res
            else:
                base_path, base_image = res, None
                if base_image is None:
                    try:
                        base_image = Image.open(base_path)
                    except Exception:
                        base_image = None
        except OSError as e:
            manifest.setdefault("warnings", []).append(f"capture_failed: {e}")
            if ctx.telemetry:
                ctx.telemetry.emit("error", run_id=ctx.run_id, data={"type": "capture_error", "error": str(e)})
            continue
        base_hash = file_hash(base_path)
        visited_hashes.add(base_hash)
        base_step = make_step(len(manifest["steps"]), screen_id, base_path, ctx)
        add_step(ctx, manifest, base_step)
        if base_image is not None and is_blank_capture(base_image):
            manifest.setdefault("warnings", []).append(
                f"blank_frame: {base_step['image']}"
            )
            if ctx.telemetry:
                ctx.telemetry.emit("error", run_id=ctx.run_id, data={"type": "blank_frame", "step": len(manifest["steps"])})

        if base_step["seq"] == 0:
            manifest["base_step"] = 0  # первый посадочный экран — база пользователя

        # OCR один раз на экран: и для кандидатов, и для проверки намерения перед кликом
        ocr_result = recognize(base_path, config)

        # Запрещённые визуальные шаблоны (вложение пользователя и др.)
        raw_regions = find_template_regions(
            base_path,
            load_deny_templates(config),
            float(config.get("crawler", {}).get("template_threshold", 0.85)),
        )
        regions = [
            (
                name,
                window.rect[0] + left,
                window.rect[1] + top,
                window.rect[0] + right,
                window.rect[1] + bottom,
            )
            for name, left, top, right, bottom in raw_regions
        ]

        if depth >= max_depth:
            continue

        for target in collect_targets(base_path, window, config, provider, ocr_result):
            if len(manifest["steps"]) >= max_steps:
                break
            if target.key in visited_targets:
                continue
            visited_targets.add(target.key)

            reason = block_reason(target, config, regions, ocr_result, window.rect)
            if reason is not None:
                # НЕ кликаем. «Just write»: цель и причина идут в manifest без клика.
                manifest.setdefault("blocked_targets", []).append(
                    {
                        "screen_id": screen_id,
                        "captured_image": base_step["image"],
                        "x": target.x,
                        "y": target.y,
                        "label": target.label,
                        "source": target.source,
                        "confidence": target.confidence,
                        "clicked": False,
                        "reason": reason,
                    }
                )
                save_manifest(ctx, manifest)
                continue

            clicked = perform_click(target, config, window.hwnd)
            if ctx.telemetry:
                ctx.telemetry.emit("click_performed", run_id=ctx.run_id, data={"target": target.label, "sent": clicked})
            time.sleep(delay)

            seq = len(manifest["steps"])
            child_id = f"{screen_id}/{slugify(target.label, f'x{target.x}y{target.y}')}"
            try:
                res = capture_window(ctx, window, f"{seq:03d}_{slugify(child_id)}", config)
                if isinstance(res, tuple):
                    child_path, child_image = res
                else:
                    child_path, child_image = res, None
                    if child_image is None:
                        try:
                            child_image = Image.open(child_path)
                        except Exception:
                            child_image = None
            except OSError as e:
                manifest.setdefault("warnings", []).append(f"child_capture_failed: {e}")
                if ctx.telemetry:
                    ctx.telemetry.emit("error", run_id=ctx.run_id, data={"type": "child_capture_error", "error": str(e)})
                continue
            child_hash = file_hash(child_path)
            child_step = make_step(
                seq,
                child_id,
                child_path,
                ctx,
                click={
                    "x": target.x,
                    "y": target.y,
                    "label": target.label,
                    "source": target.source,
                    "confidence": target.confidence,
                    "sent": clicked,
                },
            )
            add_step(ctx, manifest, child_step)
            if child_image is not None and is_blank_capture(child_image):
                manifest.setdefault("warnings", []).append(
                    f"blank_frame: {child_step['image']}"
                )

            if child_hash not in visited_hashes:
                visited_hashes.add(child_hash)
                queue.append((child_id, depth + 1, target.key))
                _save_crawler_checkpoint(ctx, queue, visited_hashes, visited_targets)

            # Only press back_key when the click actually changed the screen
            if child_hash != base_hash and clicked and not dry_run and back_key:
                pyautogui.press(back_key)
                time.sleep(delay)

    finish_run(ctx, manifest, "ok_dry_run" if dry_run else "ok")
    if ctx.telemetry:
        ctx.telemetry.emit("run_finished", run_id=ctx.run_id, data={"status": manifest["status"]})
    checkpoint_path = ctx.root / "crawler_checkpoint.json"
    if checkpoint_path.exists():
        checkpoint_path.unlink()
    return manifest
