"""Extract labelled openings from PDF text and positioned words."""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.parsers.heights import (
    default_slab_height,
    height_from_text_window,
    parse_slab_heights_by_diameter,
)
from src.parsers.legend import parse_legend_codes
from src.parsers.text_normalize import normalize_pdf_text


@dataclass
class RawLabel:
    code: str
    length_cm: int
    width_cm: int
    shape: str  # round | rectangular
    opening_type: str
    label: str = ""  # e.g. DDB 20/50, WDB Ø15
    x_pt: float | None = None
    y_pt: float | None = None
    text_start: int = 0
    text_end: int = 0


def _build_label_regex(codes: tuple[str, ...]) -> re.Pattern:
    code = "|".join(sorted(codes, key=len, reverse=True))
    return re.compile(
        rf"(?:{code})\s*(?:Ø\s*(\d+)|(\d+)\s*/\s*(\d+))",
        re.IGNORECASE,
    )


def opening_patterns_from_legend(text: str) -> list[tuple[re.Pattern, str, str]]:
    legend = parse_legend_codes(text)
    ceiling_codes = tuple(c for c, t in legend.items() if t == "Ceiling")
    wall_codes = tuple(c for c, t in legend.items() if t == "Wall")
    return [
        (_build_label_regex(ceiling_codes), "rectangular", "Ceiling"),
        (_build_label_regex(wall_codes), "rectangular", "Wall"),
    ]


def parse_labels_from_text(text: str) -> list[RawLabel]:
    text = normalize_pdf_text(text)
    labels: list[RawLabel] = []

    for pattern, _shape_default, opening_type in opening_patterns_from_legend(text):
        for match in pattern.finditer(text):
            if match.group(1):
                length = width = int(match.group(1))
                shape = "round"
            else:
                length, width = int(match.group(2)), int(match.group(3))
                shape = "rectangular"
            raw = re.sub(r"\s+", " ", match.group(0).strip())
            code_match = re.match(r"([A-Za-z]+)", raw)
            code = code_match.group(1).upper() if code_match else raw.split()[0].upper()
            labels.append(
                RawLabel(
                    code=code,
                    length_cm=length,
                    width_cm=width,
                    shape=shape,
                    opening_type=opening_type,
                    label=raw,
                    text_start=match.start(),
                    text_end=match.end(),
                )
            )
    return labels


def _word_center(w: dict) -> tuple[float, float]:
    return (w["x0"] + w["x1"]) / 2, (w["top"] + w["bottom"]) / 2


def enrich_labels_with_positions(labels: list[RawLabel], words: list[dict]) -> list[RawLabel]:
    """Assign a unique PDF position to each label match (fixes one-label-many-locations)."""
    if not words:
        return labels

    used_indices: set[int] = set()
    for label in labels:
        if label.shape == "round":
            pattern = rf"{label.code}\s*Ø\s*{label.length_cm}"
        else:
            pattern = rf"{label.code}\s*{label.length_cm}\s*/\s*{label.width_cm}"
        label_re = re.compile(pattern, re.I)

        best_i = None
        best_score = -1.0
        for i, w in enumerate(words):
            if i in used_indices:
                continue
            chunk = words[i].get("text", "")
            if i + 1 < len(words):
                chunk = chunk + " " + words[i + 1].get("text", "")
            if not label_re.search(chunk) and label.code.lower() not in w.get("text", "").lower():
                continue
            score = 2.0 if label_re.search(chunk) else 1.0
            if score > best_score:
                best_score = score
                best_i = i

        if best_i is not None:
            used_indices.add(best_i)
            w = words[best_i]
            label.x_pt = (w["x0"] + w["x1"]) / 2
            label.y_pt = (w["top"] + w["bottom"]) / 2
    return labels


def parse_labels_from_words(words: list[dict], page_text: str) -> list[RawLabel]:
    labels = parse_labels_from_text(page_text)
    return enrich_labels_with_positions(labels, words)


def slab_context_defaults(text: str) -> tuple[dict[int, int], int]:
    slab = parse_slab_heights_by_diameter(text)
    return slab, default_slab_height(slab)


def resolve_height(label: RawLabel, text: str, slab_by_d: dict[int, int], default_h: int) -> int:
    window = text[max(0, label.text_start - 120) : label.text_end + 220]
    diam = label.length_cm if label.shape == "round" else None
    fallback = slab_by_d.get(label.length_cm, default_h) if diam else default_h
    return height_from_text_window(window, diam, fallback)
