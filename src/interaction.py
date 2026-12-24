"""Интерфейс взаимодействия с окном.

Здесь зафиксирована абстракция InteractionEngine. Пока по умолчанию
используется NullInteractionEngine (никаких реальных кликов и нажатий),
так как задача требует «No interaction unless explicitly requested/configured».
Реальный движок (pyautogui/Playwright) может заменить NullInteractionEngine,
реализовав тот же метод execute(element_id, window_info, element=None, manifest=None, config=None).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import re

SAFETY_LOCK_PATH = Path("safety_mode.lock")

DENY_KEYWORDS = [
    "leave the guild", "exit", "logout", "quit", "sign out",
    "attack", "delete",
    "купить", "покупка", "purchase", "buy", "buy now", "shop", "store", "checkout", "pay", "payment", "subscribe", "магазин", "оплата", "оплатить", "корзина", "оформить", "продлить",
    "охота", "охотиться", "hunt", "hunting", "рейд", "raid", "бой", "battle", "сражение", "fight", "штурм", "assault", "погоня", "chase"
]


def is_safe() -> bool:
    """Safety Mode: взаимодействие разрешено только если lock-файл отсутствует."""
    try:
        return not SAFETY_LOCK_PATH.exists()
    except Exception:
        return False


def parse_rect(rect: Optional[str]) -> Optional[tuple[int, int, int, int]]:
    """Разбирает rect вида 'left,top,width,height'. Возвращает None для невалидного."""
    if rect is None:
        return None
    try:
        left, top, width, height = (int(part) for part in rect.split(","))
        if width <= 0 or height <= 0:
            return None
        return left, top, width, height
    except (TypeError, ValueError):
        return None


class InteractionEngine:
    """Абстрактный движок взаимодействия (должен быть реализован)."""

    def is_safe(self) -> bool:
        return is_safe()

    def execute(
        self,
        element_id: Optional[str],
        window_info: Any,
        element: Optional[dict[str, Any]] = None,
        manifest: Optional[dict[str, Any]] = None,
        config: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        raise NotImplementedError("InteractionEngine.execute must be implemented")


class NullInteractionEngine(InteractionEngine):
    """Отвечает, что взаимодействие не выполнено (dry-run по умолчанию)."""

    def is_safe(self) -> bool:
        return is_safe()

    def execute(
        self,
        element_id: Optional[str],
        window_info: Any,
        element: Optional[dict[str, Any]] = None,
        manifest: Optional[dict[str, Any]] = None,
        config: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        if element_id is None:
            return {"executed": False, "reason": "no element_id"}
        return {"executed": False, "reason": "interaction disabled", "element_id": element_id}


class PyAutoGuiInteractionEngine(InteractionEngine):
    """Опциональная реализация через pyautogui.

    Клик выполняется по центру прямоугольника элемента. Доступен только
    если отсутствует safety_mode.lock и элемент имеет валидный rect.
    """

    def execute(
        self,
        element_id: Optional[str],
        window_info: Any,
        element: Optional[dict[str, Any]] = None,
        manifest: Optional[dict[str, Any]] = None,
        config: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        if not self.is_safe():
            return {"executed": False, "reason": "safety_mode.lock exists"}

        if element is None or element.get("rect") is None:
            return {"executed": False, "reason": "element or rect missing"}

        rect = parse_rect(element["rect"])
        if rect is None:
            return {"executed": False, "reason": "invalid element rect"}

        left, top, width, height = rect
        x = left + width // 2
        y = top + height // 2

        # --- Safety Check ---
        if manifest is not None and config is not None:
            import pyautogui
            from src.ocr import recognize
            import tempfile
            import os

            # 80x40 region centered on (x, y)
            reg_w, reg_h = 80, 40
            reg_left = max(0, x - reg_w // 2)
            reg_top = max(0, y - reg_h // 2)
            
            screenshot = pyautogui.screenshot(region=(reg_left, reg_top, reg_w, reg_h))
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
                tmp_path = tmp.name
            
            try:
                screenshot.save(tmp_path)
                ocr_result = recognize(tmp_path, config)
                
                for word in ocr_result.words:
                    word_text = word.text.lower()
                    for deny in DENY_KEYWORDS:
                        if deny.lower() in word_text:
                            # Blocked!
                            reason = f"denied: {deny}"
                            manifest.setdefault("blocked_targets", []).append({
                                "element_id": element_id,
                                "x": x,
                                "y": y,
                                "label": word_text,
                                "reason": reason,
                                "clicked": False
                            })
                            return {"executed": False, "reason": reason, "element_id": element_id}
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
        # --- End Safety Check ---

        try:
            import pyautogui
        except ImportError:
            return {"executed": False, "reason": "pyautogui not installed"}

        from src.utils import retry_call

        def _do_click(click_x: float, click_y: float):
            pyautogui.click(click_x, click_y)

        # Use settings from config if provided, else defaults
        # Note: config here might be the global config or just interaction config
        max_retries = config.get("hardening", {}).get("retries", {}).get("max_retries", 3) if config else 3
        delay = config.get("hardening", {}).get("retries", {}).get("retry_delay", 2.0) if config else 2.0
        timeout = config.get("hardening", {}).get("timeouts", {}).get("interaction_seconds", 10) if config else 10

        try:
            retry_call(_do_click, max_retries, delay, timeout=timeout, click_x=x, click_y=y)
        except Exception as e:
            return {"executed": False, "reason": f"interaction failed after retries: {str(e)}", "element_id": element_id}

        return {"executed": True, "x": x, "y": y, "element_id": element_id}
