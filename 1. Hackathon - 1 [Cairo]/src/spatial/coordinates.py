"""Building coordinates and grid references from PDF positions."""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.parsers.scale import points_to_metres

GRID_LABEL = re.compile(r"^[A-Y]$|^[A-Y]'$|^M'$|^T'$")


@dataclass
class GridAxis:
    label: str
    x_pt: float
    y_pt: float


def extract_grid_axes(words: list[dict]) -> tuple[list[GridAxis], list[GridAxis]]:
    x_axes: list[GridAxis] = []
    y_axes: list[GridAxis] = []
    if not words:
        return x_axes, y_axes

    xs = [w["x0"] for w in words]
    ys = [w["top"] for w in words]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    x_margin = (max_x - min_x) * 0.08
    y_margin = (max_y - min_y) * 0.08

    for w in words:
        t = w.get("text", "").strip()
        if not GRID_LABEL.match(t):
            continue
        cx = (w["x0"] + w["x1"]) / 2
        cy = (w["top"] + w["bottom"]) / 2
        if cy < min_y + y_margin:
            x_axes.append(GridAxis(t, cx, cy))
        elif cx < min_x + x_margin:
            y_axes.append(GridAxis(t, cx, cy))

    return sorted(x_axes, key=lambda a: a.x_pt), sorted(y_axes, key=lambda a: a.y_pt)


def nearest_grid_ref(x_pt: float, y_pt: float, x_axes: list[GridAxis], y_axes: list[GridAxis]) -> str:
    if not x_axes and not y_axes:
        return ""
    col = min(x_axes, key=lambda a: abs(a.x_pt - x_pt)).label if x_axes else "?"
    row = min(y_axes, key=lambda a: abs(a.y_pt - y_pt)).label if y_axes else "?"
    return f"{col}/{row}"


def label_to_metres(
    x_pt: float, y_pt: float, page_height_pt: float, scale: int
) -> tuple[float, float]:
    return points_to_metres(x_pt, y_pt, page_height_pt, scale)
