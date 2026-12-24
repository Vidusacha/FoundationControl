"""Пассивный сканер экрана: снимок → OCR → отпечаток → граф в SQLite.

ScannerEngine никогда не кликает и не меняет состояние игры. Он только наблюдает
окно, распознаёт текст и записывает/обновляет узлы и элементы графа.
"""
from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .capture import RunContext, capture_window, is_blank_capture
from .config import resolve_path
from .fingerprint import VisualFingerprint
from .graph_manager import GraphManager
from .ocr import recognize
from .window import WindowInfo
from .anomaly_detector import AnomalyDetector

class ScannerEngine:
    def __init__(
        self, 
        config: dict[str, Any] | None = None, 
        graph: GraphManager | None = None,
        anomaly_detector: AnomalyDetector | None = None
    ):
        self.config = config or {}
        self.fingerprinter = VisualFingerprint()
        self.graph = graph
        self.anomaly_detector = anomaly_detector
        self._throttle_factor = 1.0

    def set_throttle(self, factor: float):
        """Adjust the scanning frequency. Factor > 1.0 increases delay."""
        self._throttle_factor = factor

    def _graph(self, dry_run: bool) -> GraphManager | None:
        if dry_run:
            return None
        if self.graph is None:
            db_path = resolve_path(
                self.config.get("scanner", {}).get("db_path", "data/game_graph.sqlite")
            )
            db_path.parent.mkdir(parents=True, exist_ok=True)
            self.graph = GraphManager(str(db_path))
        return self.graph

    def _context(self, scanner_config: dict[str, Any]) -> RunContext:
        shots = resolve_path(scanner_config.get("shots_dir", "data/scanner/shots"))
        shots.mkdir(parents=True, exist_ok=True)
        run_id = f"scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        return RunContext(run_id, shots.parent, shots, shots.parent / "scanner_manifest.json")

    def scan_screen(
        self,
        window_info: WindowInfo,
        config: dict[str, Any] | None = None,
        dry_run: bool | None = None,
    ) -> dict[str, Any]:
        """Сканировать одно окно; вернуть структурированный отчёт без кликов."""
        if self._throttle_factor > 1.0:
            time.sleep(self._throttle_factor - 1.0)

        cfg = config if config is not None else self.config
        scanner_config = cfg.get("scanner", {})
        is_dry = scanner_config.get("dry_run", True) if dry_run is None else dry_run
        ctx = self._context(scanner_config)

        res = capture_window(
            ctx,
            window_info,
            f"{ctx.run_id}_{window_info.hwnd}",
            cfg,
            focus=False,  # пассивное наблюдение: даже фокус окна не меняем
        )
        if isinstance(res, tuple):
            image_path, image = res
        else:
            image_path, image = res, None
            if image is None:
                try:
                    image = Image.open(image_path)
                except Exception:
                    image = None

        result: dict[str, Any] = {
            "status": "ok",
            "dry_run": bool(is_dry),
            "image": str(image_path),
            "window": {
                "hwnd": window_info.hwnd,
                "title": window_info.title,
                "rect": list(window_info.rect),
            },
            "fingerprint": None,
            "ocr_text": "",
            "elements": [],
            "graph": None,
            "warnings": [],
        }

        if image is None:
            result.update(status="error", warnings=["could_not_load_image"])
            return result

        if is_blank_capture(image):
            result.update(status="blank", warnings=["blank_capture"])
            if self.anomaly_detector:
                self.anomaly_detector.observe_scan(result)
            return result

        pixels = np.asarray(image.convert("RGB"))

        try:
            ocr = recognize(image_path, cfg)
        except Exception as exc:  # noqa: BLE001 — OCR не должен ронять сканер
            result.update(
                status="error",
                ocr_text="",
                warnings=[f"ocr_error: {type(exc).__name__}: {str(exc)[:200]}"],
            )
            if self.anomaly_detector:
                self.anomaly_detector.observe_scan(result)
            return result

        result["ocr_text"] = ocr.text
        fingerprint = self.fingerprinter.generate_fingerprint(ocr.text, pixels)
        result["fingerprint"] = fingerprint

        min_confidence = float(scanner_config.get("min_confidence", 0))
        ignored = [
            str(label).casefold()
            for label in cfg.get("tracking", {}).get("ignore_labels", [])
        ]
        elements: list[dict[str, Any]] = []
        for word in ocr.words:
            label = word.text.strip()
            if not label or word.conf < min_confidence:
                continue
            folded = label.casefold()
            if any(fragment in folded for fragment in ignored):
                continue
            elements.append(
                {
                    "label": label,
                    "rect": f"{word.left},{word.top},{word.width},{word.height}",
                    "type": "text",
                    "confidence": round(word.conf / 100.0, 4),
                    "block": word.block,
                    "line": word.line,
                }
            )
        result["elements"] = elements

        graph = self._graph(is_dry)
        if graph is None:
            result["graph"] = {
                "dry_run": True,
                "would_add_elements": len(elements),
                "screen_created": None,
            }
            return result

        result["graph"] = graph.apply_scan(
            fingerprint=fingerprint,
            ocr_text=ocr.text,
            elements=elements,
            mode=str(scanner_config.get("mode", "collect")),
            description=str(scanner_config.get("description") or "") or None,
            dry_run=False,
        )
        if self.anomaly_detector:
            self.anomaly_detector.observe_scan(result)
        return result
