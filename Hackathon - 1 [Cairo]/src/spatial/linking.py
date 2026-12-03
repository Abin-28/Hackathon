"""
Link text labels to drawn openings on the plan.

Solves:
  Challenge 1 — shapes without labels (unused shapes -> vision)
  Challenge 2 — one label, multiple nearby openings (count all matching shapes)
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from config.settings import LABEL_SHAPE_LINK_RADIUS_PT, MAX_SHAPES_PER_LABEL, MIN_SHAPE_SEPARATION_PT
from src.models.opening import Opening
from src.parsers.labels import RawLabel
from src.spatial.coordinates import label_to_metres, nearest_grid_ref
from src.vision.shape_detector import DetectedShape


def _dim_match(shape: DetectedShape, label: RawLabel, tol: float = 0.25) -> bool:
    if label.shape == "round":
        if shape.shape != "round":
            return False
        return abs(shape.length_cm - label.length_cm) <= max(2, label.length_cm * tol)
    if shape.shape != "rectangular":
        return False
    a, b = label.length_cm, label.width_cm
    s1, s2 = shape.length_cm, shape.width_cm
    return (
        abs(s1 - a) <= max(2, a * tol) and abs(s2 - b) <= max(2, b * tol)
    ) or (
        abs(s1 - b) <= max(2, b * tol) and abs(s2 - a) <= max(2, a * tol)
    )


def _dist_pt(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.hypot(x1 - x2, y1 - y2)


def shapes_for_label(label: RawLabel, shapes: list[DetectedShape]) -> list[DetectedShape]:
    """Challenge 2: count distinct nearby shapes (one label -> multiple openings)."""
    if label.x_pt is None or label.y_pt is None:
        return []

    candidates: list[tuple[float, DetectedShape]] = []
    for sh in shapes:
        if not _dim_match(sh, label):
            continue
        d = _dist_pt(label.x_pt, label.y_pt, sh.x_pt, sh.y_pt)
        if d <= LABEL_SHAPE_LINK_RADIUS_PT:
            candidates.append((d, sh))
    candidates.sort(key=lambda x: x[0])

    selected: list[DetectedShape] = []
    for _, sh in candidates:
        if any(
            _dist_pt(sh.x_pt, sh.y_pt, s.x_pt, s.y_pt) < MIN_SHAPE_SEPARATION_PT for s in selected
        ):
            continue
        selected.append(sh)
        if len(selected) >= MAX_SHAPES_PER_LABEL:
            break
    return selected


def opening_from_label_and_shape(
    label: RawLabel,
    shape: DetectedShape | None,
    number: int,
    plan_file: str,
    floor: str,
    height_cm: int,
    page_height_pt: float,
    scale: int,
    x_axes,
    y_axes,
) -> Opening:
    x_pt = shape.x_pt if shape else label.x_pt
    y_pt = shape.y_pt if shape else label.y_pt
    x_m = y_m = None
    grid = ""
    if x_pt is not None and y_pt is not None:
        x_m, y_m = label_to_metres(x_pt, y_pt, page_height_pt, scale)
        grid = nearest_grid_ref(x_pt, y_pt, x_axes, y_axes)

    return Opening(
        floor=floor,
        plan_file=plan_file,
        length_cm=label.length_cm,
        width_cm=label.width_cm,
        height_cm=height_cm,
        geometry=label.shape,
        opening_type=label.opening_type,
        number=number,
        x_m=x_m,
        y_m=y_m,
        x_pt=x_pt,
        y_pt=y_pt,
        grid_ref=grid,
        label=label.label,
    )


def opening_from_unlabeled_shape(
    shape: DetectedShape,
    plan_file: str,
    floor: str,
    height_cm: int,
    page_height_pt: float,
    scale: int,
    x_axes,
    y_axes,
    opening_type: str = "Ceiling",
) -> Opening:
    x_m, y_m = label_to_metres(shape.x_pt, shape.y_pt, page_height_pt, scale)
    return Opening(
        floor=floor,
        plan_file=plan_file,
        length_cm=shape.length_cm,
        width_cm=shape.width_cm,
        height_cm=height_cm,
        geometry=shape.shape,
        opening_type=opening_type,
        number=1,
        x_m=x_m,
        y_m=y_m,
        x_pt=shape.x_pt,
        y_pt=shape.y_pt,
        grid_ref=nearest_grid_ref(shape.x_pt, shape.y_pt, x_axes, y_axes),
        label="",
    )


@dataclass
class LinkResult:
    openings: list[Opening]
    used_shape_ids: set[int]


def link_page(
    labels: list[RawLabel],
    shapes: list[DetectedShape],
    plan_file: str,
    floor: str,
    heights: dict[int, int],
    default_h: int,
    height_for_label_fn,
    page_height_pt: float,
    scale: int,
    x_axes,
    y_axes,
) -> LinkResult:
    openings: list[Opening] = []
    used: set[int] = set()

    for label in labels:
        h = height_for_label_fn(label)
        matched = shapes_for_label(label, shapes)
        for i, sh in enumerate(shapes):
            if sh in matched:
                used.add(i)

        if matched:
            # Challenge 2: one label -> N openings (same dimensions nearby)
            primary = matched[0]
            openings.append(
                opening_from_label_and_shape(
                    label, primary, len(matched), plan_file, floor, h,
                    page_height_pt, scale, x_axes, y_axes,
                )
            )
        else:
            openings.append(
                opening_from_label_and_shape(
                    label, None, 1, plan_file, floor, h,
                    page_height_pt, scale, x_axes, y_axes,
                )
            )

    return LinkResult(openings=openings, used_shape_ids=used)
