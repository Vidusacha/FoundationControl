"""Преобразование OCR-результатов в структурированные строки (шаг 7).

Собираем «всё подряд»: каждая строка текста, ключ-значение и каждое число
попадает в long-format таблицу. Потом пользователь сможет отфильтровать нужные метрики.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any, Iterable

from .capture import RunContext
from .ocr import OCRResult, recognize

FIELDS = [
    "run_id",
    "timestamp",
    "screen",
    "source",
    "key",
    "value",
    "raw_line",
    "confidence",
    "row_id",
    "needed",
]

def contains_ignored(text: str, labels: list[str]) -> bool:
    lowered = text.casefold()
    return any(str(label).casefold() in lowered for label in labels if str(label).strip())


NUMBER_PATTERNS: dict[str, re.Pattern[str]] = {
    "percent": re.compile(r"\b\d+(?:[.,]\d+)?\s?%"),
    "time": re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b"),
    "fraction": re.compile(r"\b\d+/\d+\b"),
    "level": re.compile(r"(?i)\bур\.?\s*\d+(?:/\d+)?"),
    "number": re.compile(
        r"(?<![\w.,])(?:\d{1,3}(?:[ \u00a0]\d{3})+|\d+)(?:[.,]\d+)?[KMBkmb]?(?![\w])"
    ),
}


def lines_from_words(result: OCRResult) -> list[tuple[str, int]]:
    grouped: dict[tuple[int, int], list[tuple[int, Any]]] = {}
    for word in result.words:
        grouped.setdefault((word.block, word.line), []).append((word.left, word))
    lines: list[tuple[str, int]] = []
    for key in sorted(grouped):
        words = [word for _, word in sorted(grouped[key], key=lambda item: item[0])]
        text = " ".join(word.text for word in words).strip()
        if not text:
            continue
        confidence = round(sum(word.conf for word in words) / len(words))
        lines.append((text, confidence))
    return lines


def extract_numbers(line: str) -> Iterable[tuple[str, str]]:
    for name, pattern in NUMBER_PATTERNS.items():
        for match in pattern.finditer(line):
            value = match.group(0).strip()
            yield (name, value)


def parse_result(
    result: OCRResult,
    run_id: str,
    timestamp: str,
    screen: str,
    config: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    ignored_labels = [
        str(item)
        for item in (config or {}).get("tracking", {}).get("ignore_labels", [])
    ]
    counter = 0

    def add(source: str, key: str, value: str, raw_line: str, confidence: int) -> None:
        nonlocal counter
        counter += 1
        rows.append(
            {
                "run_id": run_id,
                "timestamp": timestamp,
                "screen": screen,
                "source": source,
                "key": key,
                "value": value,
                "raw_line": raw_line,
                "confidence": confidence,
                "row_id": f"{run_id}:{screen}:{counter:04d}",
                "needed": True,
            }
        )

    for line, confidence in lines_from_words(result):
        if contains_ignored(line, ignored_labels):
            continue  # чат не содержит метрик для трекинга
        add("line", "text", line, line, confidence)

        if ":" in line:
            key, _, value = line.partition(":")
            key, value = key.strip(), value.strip()
            if key and value and len(key) <= 32:
                add("kv", key, value, line, confidence)

        for name, value in extract_numbers(line):
            add("number", name, value, line, confidence)

    return rows


def write_csv(rows: list[dict[str, Any]], path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in FIELDS})
    return target


def process_run(
    ctx: RunContext, manifest: dict[str, Any], config: dict[str, Any]
) -> list[dict[str, Any]]:
    """Распознать все снимки запуска, сохранить raw/parsed и вернуть строки."""
    raw: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    ignored_fragments = [
        str(item).casefold()
        for item in config.get("tracking", {}).get("ignore_screen_fragments", [])
        if str(item).strip()
    ]
    ignored_screens: list[str] = []

    for step in manifest.get("steps", []):
        image = ctx.root / step["image"]
        result = recognize(image, config)
        screen_id = step["screen_id"]
        raw.append(
            {"seq": step["seq"], "screen_id": screen_id, "ocr": result.to_dict()}
        )
        if any(fragment in screen_id.casefold() for fragment in ignored_fragments):
            ignored_screens.append(screen_id)
            continue
        rows.extend(
            parse_result(
                result,
                ctx.run_id,
                step.get("captured_at", manifest.get("started_at", "")),
                screen_id,
                config,
            )
        )

    manifest["filters"] = {
        "ignored_labels": [
            str(item) for item in config.get("tracking", {}).get("ignore_labels", [])
        ],
        "ignored_screens": ignored_screens,
    }
    raw_path = ctx.root / "ocr_raw.json"
    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(rows, ctx.root / "parsed.csv")
    return rows
