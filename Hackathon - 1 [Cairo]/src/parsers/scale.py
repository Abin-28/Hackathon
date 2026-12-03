"""Extract drawing scale from plan text (e.g. 1:50)."""

from __future__ import annotations

import re

from config.settings import DEFAULT_SCALE


def parse_scale(text: str) -> int:
    patterns = [
        r"1\s*:\s*(\d+)",
        r"1\s*/\s*(\d+)",
        r"M\s+1\s*:\s*(\d+)",
    ]
    counts: dict[int, int] = {}
    for pat in patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            ratio = int(m.group(1))
            if 10 <= ratio <= 500:
                counts[ratio] = counts.get(ratio, 0) + 1
    if not counts:
        return DEFAULT_SCALE
    return max(counts, key=counts.get)


def points_to_metres(x_pt: float, y_pt: float, page_height_pt: float, scale: int) -> tuple[float, float]:
    """
    Convert PDF points to building metres.
    Origin: bottom-left of plan area; Y flipped from PDF top-left system.
    """
    paper_m_x = x_pt * 0.0254 / 72
    paper_m_y = (page_height_pt - y_pt) * 0.0254 / 72
    return paper_m_x * scale, paper_m_y * scale
