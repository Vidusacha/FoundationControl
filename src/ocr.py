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
    rgb = np.asarray(image.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if scale > 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    if mode == "gray":
        return Image.fromarray(gray)
    if mode == "sharp":
        enhanced = cv2.detailEnhance(
            cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR), sigma_s=10, sigma_r=0.15
        )
        return Image.fromarray(cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY))
    if mode == "otsu":
        _, thresholded = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return Image.fromarray(thresholded)
    if mode == "orig":
        return image.convert("RGB")
    raise ValueError(f"Неизвестный режим предобработки OCR: {mode!r}")


def recognize(
    image_path: str | Path,
    config: dict[str, Any],
    mode: str | None = None,
    scale: int | None = None,
) -> OCRResult:
    ocr = config.get("ocr", {})
    mode = mode or ocr.get("preprocess", "gray")
    scale = int(scale if scale is not None else ocr.get("scale", 3))
    psm = int(ocr.get("psm", 11))
    lang = ocr.get("lang", "rus+eng")

    image = Image.open(image_path).convert("RGB")
    prepared = preprocess_image(image, mode, scale)

    text = pytesseract.image_to_string(prepared, lang=lang, config=f"--psm {psm}")
    data = pytesseract.image_to_data(
        prepared, lang=lang, config=f"--psm {psm}", output_type=pytesseract.Output.DICT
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
                left=int(data["left"][index] / scale),
                top=int(data["top"][index] / scale),
                width=int(data["width"][index] / scale),
                height=int(data["height"][index] / scale),
                block=int(data["block_num"][index]),
                line=int(data["line_num"][index]),
            )
        )
    return OCRResult(text, tuple(words), image.size, mode, scale, psm, lang)
