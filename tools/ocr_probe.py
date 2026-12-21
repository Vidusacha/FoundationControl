"""Compare Tesseract settings on a game screenshot."""
from __future__ import annotations

import io

import cv2
import numpy as np
import pytesseract
from PIL import Image

IMAGE = r"data\probe\game_window.png"


def variants(image: Image.Image) -> dict[str, Image.Image]:
    rgb = np.asarray(image.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    variants: dict[str, Image.Image] = {"orig": image.convert("RGB")}
    for scale in (2, 3):
        up = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        variants[f"gray_x{scale}"] = Image.fromarray(up)
        sharp = cv2.detailEnhance(cv2.cvtColor(up, cv2.COLOR_GRAY2BGR), sigma_s=10, sigma_r=0.15)
        sharp = cv2.cvtColor(sharp, cv2.COLOR_BGR2GRAY)
        variants[f"sharp_x{scale}"] = Image.fromarray(sharp)
        _, otsu = cv2.threshold(up, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        variants[f"otsu_x{scale}"] = Image.fromarray(otsu)
    return variants


def main() -> None:
    image = Image.open(IMAGE)
    for name, prepared in variants(image).items():
        for psm in (6, 11):
            data = pytesseract.image_to_data(
                prepared,
                lang="rus+eng",
                config=f"--psm {psm}",
                output_type=pytesseract.Output.DICT,
            )
            words = [
                (int(data["conf"][i]), data["text"][i])
                for i in range(len(data["text"]))
                if data["text"][i].strip() and int(data["conf"][i]) > 40
            ]
            words.sort(reverse=True)
            print(f"\n=== {name} psm={psm} words={len(words)} ===")
            print(" | ".join(f"{w}({c})" for c, w in words[:40]))


if __name__ == "__main__":
    main()
