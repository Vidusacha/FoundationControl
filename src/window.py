"""Управление процессом и окном игры Foundation Galactic Frontier.

Вынесено из tools/probe.py (шаг 4 roadmap). Без лишней магии: поиск окна по заголовку,
фокус с обходом foreground-lock, запуск по glob-пути, закрытие через WM_CLOSE.
"""
from __future__ import annotations

import ctypes
import glob as globlib
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psutil
import logging
import win32api
import win32con
import win32gui
import win32process

logger = logging.getLogger(__name__)

from .config import load_config, resolve_path

Rect = tuple[int, int, int, int]


@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    title: str
    rect: Rect
    pid: int


def set_dpi_awareness() -> None:
    """Чтобы координаты мыши совпадали с пикселями скриншота."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def enum_windows(needle: str | None = None) -> list[WindowInfo]:
    found: list[WindowInfo] = []

    def callback(hwnd: int, _: object) -> None:
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)
        if needle and needle.lower() not in title.lower():
            return
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        found.append(WindowInfo(hwnd, title, win32gui.GetWindowRect(hwnd), pid))

    win32gui.EnumWindows(callback, None)
    return found


def find_game_window(
    config_or_title: dict[str, Any] | str | None = None,
    pid: int | None = None,
) -> WindowInfo | None:
    """Найти окно игры по подстроке заголовка, опционально сверив PID."""
    if config_or_title is None:
        config_or_title = load_config()
    needle = (
        config_or_title
        if isinstance(config_or_title, str)
        else config_or_title.get("game", {}).get("title_contains", "Foundation")
    )
    for window in enum_windows(needle):
        if pid is None or window.pid == pid:
            return window
    return None


def focus_window(hwnd: int) -> None:
    """Надёжный фокус: обходим foreground-lock через AttachThreadInput."""
    foreground = win32gui.GetForegroundWindow()
    current_thread = win32api.GetCurrentThreadId()
    foreground_thread = win32process.GetWindowThreadProcessId(foreground)[0]
    attached = False
    if foreground_thread and foreground_thread != current_thread:
        attached = bool(
            ctypes.windll.user32.AttachThreadInput(current_thread, foreground_thread, True)
        )
    try:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        ctypes.windll.user32.keybd_event(0x12, 0, 0, 0)  # ALT down
        ctypes.windll.user32.keybd_event(0x12, 0, 2, 0)  # ALT up
        win32gui.SetForegroundWindow(hwnd)
        win32gui.BringWindowToTop(hwnd)
    except Exception as e:
        logger.warning(f"Failed to focus window {hwnd}: {e}")
    finally:
        if attached:
            ctypes.windll.user32.AttachThreadInput(current_thread, foreground_thread, False)


def get_window_rect(hwnd: int) -> Rect:
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    return (left, top, right, bottom)


def resolve_exe_path(config: dict[str, Any]) -> Path:
    game = config.get("game", {})
    explicit = game.get("exe_path")
    if explicit:
        path = resolve_path(explicit)
        if path.exists():
            return path
        raise FileNotFoundError(f"Игра не найдена по exe_path: {path}")

    pattern = game.get("exe_glob", "")
    matches: list[Path] = []
    if pattern:
        matches = sorted(
            (Path(p) for p in globlib.glob(str(resolve_path(pattern))) if Path(p).is_file()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    if not matches:
        raise FileNotFoundError(f"Игра не найдена по exe_glob: {pattern!r}")
    return matches[0]


def find_running_process(config: dict[str, Any]) -> psutil.Process | None:
    try:
        exe = resolve_exe_path(config)
    except FileNotFoundError:
        return None
    wanted = str(exe).casefold()
    for process in psutil.process_iter(["pid", "exe"]):
        current = (process.info.get("exe") or "").casefold()
        if current == wanted:
            return psutil.Process(process.info["pid"])
    return None


def launch_game(config: dict[str, Any]) -> tuple[psutil.Process, bool]:
    """Вернуть (процесс, launched_by_us). Если игра уже открыта — не запускать заново."""
    existing = find_running_process(config)
    if existing is not None:
        return existing, False

    exe = resolve_exe_path(config)
    child = subprocess.Popen([str(exe)], cwd=str(exe.parent), close_fds=True)
    return psutil.Process(child.pid), True


def wait_for_window(
    config: dict[str, Any], timeout: float | None = None, pid: int | None = None
) -> WindowInfo | None:
    timeout = config.get("game", {}).get("wait_ready_seconds", 25) if timeout is None else timeout
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        window = find_game_window(config, pid=pid)
        if window is not None:
            return window
        time.sleep(0.5)
    return None


def ensure_game(config: dict[str, Any]) -> tuple[WindowInfo, psutil.Process, bool]:
    """Главная точка входа: окно есть → использовать; нет → запустить и дождаться."""
    set_dpi_awareness()
    window = find_game_window(config)
    if window is not None:
        return window, psutil.Process(window.pid), False

    process, launched = launch_game(config)
    window = wait_for_window(config, pid=process.pid if launched else None)
    if window is None:
        raise RuntimeError("Окно игры не появилось после запуска")
    focus_window(window.hwnd)
    time.sleep(float(config.get("game", {}).get("settle_seconds", 0.8)))
    window = find_game_window(config) or window
    return window, process, launched


def close_game(
    hwnd: int | None = None,
    process: psutil.Process | None = None,
    timeout: float = 10.0,
) -> bool:
    """Закрыть игру вежливо (WM_CLOSE), при необходимости — завершить процесс."""
    if hwnd is not None and win32gui.IsWindow(hwnd):
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
    if process is None:
        return True
    try:
        process.wait(timeout=timeout)
        return True
    except psutil.TimeoutExpired:
        for child in process.children(recursive=True):
            try:
                child.terminate()
            except psutil.Error:
                pass
        try:
            process.terminate()
            process.wait(timeout=3)
        except psutil.Error:
            try:
                process.kill()
            except psutil.Error:
                pass
        return not process.is_running()
