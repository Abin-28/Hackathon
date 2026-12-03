"""Add unlabeled openings only when clearly drawn but not labelled."""

from __future__ import annotations

import math

from src.models.opening import Opening
from src.parsers.labels import RawLabel
from src.spatial.linking import opening_from_unlabeled_shape
from src.vision.shape_detector import DetectedShape

LABEL_PROXIMITY_PT = 80


def _dim_key(shape: DetectedShape) -> tuple:
    return shape.length_cm, shape.width_cm, shape.shape


def known_dimensions(labels: list[RawLabel]) -> set[tuple]:
    return {(l.length_cm, l.width_cm, l.shape) for l in labels}


def label_near_shape(shape: DetectedShape, labels: list[RawLabel], radius_pt: float) -> bool:
    for label in labels:
        if label.x_pt is None or label.y_pt is None:
            continue
        if math.hypot(label.x_pt - shape.x_pt, label.y_pt - shape.y_pt) <= radius_pt:
            return True
    return False


def unlabeled_openings_from_shapes(
    shapes: list[DetectedShape],
    used_indices: set[int],
    labels: list[RawLabel],
    plan_file: str,
    floor: str,
    default_h: int,
    page_height_pt: float,
    scale: int,
    x_axes,
    y_axes,
    zones,
    thickness_for_point_fn,
) -> list[Opening]:
    """
    Challenge 1: add drawn openings with no nearby label text.
    Skips shapes already linked to a label (Challenge 2).
    """
    known = known_dimensions(labels)
    result: list[Opening] = []

    for i, shape in enumerate(shapes):
        if i in used_indices:
            continue
        if _dim_key(shape) not in known:
            continue
        if label_near_shape(shape, labels, LABEL_PROXIMITY_PT):
            continue
        h, _ = thickness_for_point_fn(shape.x_pt, shape.y_pt, zones, default_h)
        result.append(
            opening_from_unlabeled_shape(
                shape, plan_file, floor, h, page_height_pt, scale, x_axes, y_axes,
            )
        )
    return result
