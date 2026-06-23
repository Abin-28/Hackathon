"""Slab / wall thickness from RD annotations and zone labels."""

from __future__ import annotations

import re
from collections import Counter

RD_BLOCK = re.compile(
    r"RDOK\s*=\s*([-+]?\d+(?:\.\d+)?)\s*"
    r"RDUK\s*=\s*([-+]?\d+(?:\.\d+)?)\s*"
    r"(?:;\s*)?d\s*=\s*(\d+)\s*cm",
    re.IGNORECASE,
)

THICKNESS_ANNOT = re.compile(
    r"(?:decke|wand|st\d?|ukrd|okrb|d=)\s*.*?(\d{2,3})\s*cm",
    re.IGNORECASE,
)


def parse_slab_heights_by_diameter(text: str) -> dict[int, int]:
    heights: dict[int, int] = {}
    for rdok, rduk, diameter in RD_BLOCK.findall(text):
        slab_m = abs(float(rduk) - float(rdok))
        heights[int(diameter)] = round(slab_m * 100)
    return heights


def default_slab_height(heights: dict[int, int]) -> int:
    if not heights:
        return 30
    return Counter(heights.values()).most_common(1)[0][0]


def height_from_text_window(
    window: str,
    diameter: int | None,
    fallback: int,
) -> int:
    for rdok, rduk, d in RD_BLOCK.findall(window):
        if diameter is None or int(d) == diameter:
            return round(abs(float(rduk) - float(rdok)) * 100)
    if diameter is not None:
        m = re.search(rf"d\s*=\s*{diameter}\s*cm", window, re.IGNORECASE)
        if m:
            nums = re.findall(r"([-+]?\d+(?:\.\d+)?)", window[: m.start()][-80:])
            if len(nums) >= 2:
                return round(abs(float(nums[-1]) - float(nums[-2])) * 100)
    return fallback


def parse_thickness_annotations(text: str) -> list[int]:
    values = []
    for m in THICKNESS_ANNOT.finditer(text):
        v = int(m.group(1))
        if 15 <= v <= 80:
            values.append(v)
    for rdok, rduk, _ in RD_BLOCK.findall(text):
        v = round(abs(float(rduk) - float(rdok)) * 100)
        if 15 <= v <= 80:
            values.append(v)
    return values
