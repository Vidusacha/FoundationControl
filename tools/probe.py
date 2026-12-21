"""Разведочный скрипт: найти окно игры, перевести фокус и сохранить снимок.

Тонкая обёртка над src.window (шаг 4). Не запускает игру, если её нет.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pyautogui  # noqa: E402
import win32gui  # noqa: E402

from src.config import load_config  # noqa: E402
from src.window import find_game_window, focus_window, get_window_rect, set_dpi_awareness  # noqa: E402


def main() -> None:
    set_dpi_awareness()
    window = find_game_window(load_config())
    if window is None:
        raise SystemExit("Окно игры не найдено. Запустите игру.")

    print(f"hwnd={window.hwnd} title={window.title!r} rect={window.rect} pid={window.pid}")
    focus_window(window.hwnd)
    foreground = win32gui.GetWindowText(win32gui.GetForegroundWindow())
    print(f"Foreground now: {foreground!r}")
    time.sleep(1.0)

    left, top, right, bottom = get_window_rect(window.hwnd)
    screenshot = pyautogui.screenshot(region=(left, top, right - left, bottom - top))
    target = ROOT / "data" / "probe" / "game_window.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    screenshot.save(target)
    print(f"Saved {target} size={screenshot.size} rect={(left, top, right, bottom)}")


if __name__ == "__main__":
    main()
