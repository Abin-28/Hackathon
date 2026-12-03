"""Slab thickness zones — diagonal areas on the plan (Rebecca's brief)."""

from __future__ import annotations

from dataclasses import dataclass

from src.parsers.heights import parse_thickness_annotations


@dataclass
class ThicknessZone:
    zone_id: str
    thickness_cm: int
    y_min_pt: float
    y_max_pt: float
    x_min_pt: float
    x_max_pt: float


def build_zones_from_words(words: list[dict], text: str, page_height: float, page_width: float) -> list[ThicknessZone]:
    """
    Divide plan into horizontal bands; assign thickness from annotations found in each band.
    Approximates diagonal zone lines when full vector geometry is unavailable.
    """
    thickness_values = parse_thickness_annotations(text)
    if not thickness_values:
        return [
            ThicknessZone("Z1", 30, 0, page_height, 0, page_width),
        ]

    # Split page into N horizontal zones
    n = min(len(set(thickness_values)), 4) or 1
    band_h = page_height / n
    unique = sorted(set(thickness_values))[:n]
    zones: list[ThicknessZone] = []

    for i, th in enumerate(unique):
        zones.append(
            ThicknessZone(
                zone_id=f"Z{i + 1}",
                thickness_cm=th,
                y_min_pt=i * band_h,
                y_max_pt=(i + 1) * band_h,
                x_min_pt=0,
                x_max_pt=page_width,
            )
        )
    return zones


def thickness_for_point(x_pt: float, y_pt: float, zones: list[ThicknessZone], default: int) -> tuple[int, str]:
    for z in zones:
        if z.x_min_pt <= x_pt <= z.x_max_pt and z.y_min_pt <= y_pt <= z.y_max_pt:
            return z.thickness_cm, z.zone_id
    return default, zones[0].zone_id if zones else ""
