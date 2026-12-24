"""Распознавание скриншотов через Tesseract (шаг 7).

Варианты предобработки проверены tools/ocr_probe.py:
для иконок и подписей интерфейса игры лучше всего себя показали gray/sharp при scale=3 и --psm 11.
Координаты слов всегда возвращаются в пикселях исходного изображения.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytesseract
from PIL import Image

@dataclass(frozen=True)
class Word:
    text: str
    conf: int
    left: int
    top: int
    width: int
    height: int
    block: int = 0
    line: int = 0


@dataclass(frozen=True)
class OCRResult:
    text: str
    words: tuple[Word, ...]
    image_size: tuple[int, int]
    preprocess: str
    scale: int
    psm: int
    lang: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["words"] = [asdict(word) for word in self.words]
        data["image_size"] = list(self.image_size)
        return data


def preprocess_image(image: Image.Image, mode: str, scale: int) -> Image.Image:
    # image is expected to be RGB already if called from recognize
    gray = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2GRAY)
    if scale > 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    if mode == "gray":
        return Image.fromarray(gray)
    if mode == "sharp":
        enhanced = cv2.detailEnhance(gray, sigma_s=10, sigma_r=0.15)
        return Image.fromarray(enhanced)
    if mode == "otsu":
        _, thresholded = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return Image.fromarray(thresholded)
    if mode == "orig":
        return image
    raise ValueError(f"Неизвестный режим предобработки OCR: {mode!r}")


def recognize(
    image_path: str | Path,
    config: dict[str, Any],
    mode: str | None = None,
    scale: int | None = None,
) -> OCRResult:
    from .utils import retry_call

    def _do_recognize(m: str, s: int, p: int, l: str) -> OCRResult:
        ocr = config.get("ocr", {})
        
        image = Image.open(image_path).convert("RGB")
        prepared = preprocess_image(image, m, s)

        text = pytesseract.image_to_string(prepared, lang=l, config=f"--psm {p}")
        data = pytesseract.image_to_data(
            prepared, lang=l, config=f"--psm {p}", output_type=pytesseract.Output.DICT
        )
        words: list[Word] = []
        for index, raw in enumerate(data["text"]):
            label = raw.strip()
            if not label:
                continue
            words.append(
                Word(
                    text=label,
                    conf=int(data["conf"][index]),
                    left=int(data["left"][index] / s),
                    top=int(data["top"][index] / s),
                    width=int(data["width"][index] / s),
                    height=int(data["height"][index] / s),
                    block=int(data["block_num"][index]),
                    line=int(data["line_num"][index]),
                )
            )
        return OCRResult(text, tuple(words), image.size, m, s, p, l)

    h_cfg = config.get("hardening", {})
    r_cfg = h_cfg.get("retries", {})
    t_cfg = h_cfg.get("timeouts", {})
    max_retries = int(r_cfg.get("max_retries", 3))
    delay = float(r_cfg.get("retry_delay", 2.0))
    timeout = float(t_cfg.get("ocr_seconds", 30.0))

    ocr_cfg = config.get("ocr", {})
    m = mode or ocr_cfg.get("preprocess", "gray")
    s = int(scale if scale is not None else ocr_cfg.get("scale", 3))
    p = int(ocr_cfg.get("psm", 11))
    l = ocr_cfg.get("lang", "rus+eng")

    return retry_call(lambda: _do_recognize(m, s, p, l), max_retries, delay, timeout=timeout)
