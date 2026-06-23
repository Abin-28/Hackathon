"""Data model for a detected opening."""

from __future__ import annotations

import math
from dataclasses import dataclass

from config.settings import CONCRETE_DENSITY_G_CM3


@dataclass
class Opening:
    floor: str
    plan_file: str
    length_cm: int
    width_cm: int
    height_cm: int
    geometry: str  # round | rectangular
    opening_type: str  # Ceiling | Wall
    number: int = 1
    weight_kg: float = 0.0
    x_m: float | None = None
    y_m: float | None = None
    x_pt: float | None = None
    y_pt: float | None = None
    grid_ref: str = ""
    label: str = ""

    def __post_init__(self) -> None:
        if self.weight_kg == 0.0:
            self.weight_kg = calc_weight_kg(
                self.length_cm, self.width_cm, self.height_cm, self.geometry
            )

    def as_row(self) -> dict:
        return {
            "Floor": self.floor,
            "Plan file (PDF)": self.plan_file,
            "Length / cm": self.length_cm,
            "Width / cm": self.width_cm,
            "Height / cm": self.height_cm,
            "Geometry": self.geometry,
            "Type": self.opening_type,
            "X / m": format_coord(self.x_m),
            "Y / m": format_coord(self.y_m),
            "Grid ref": self.grid_ref,
            "Label": self.label,
            "Number": self.number,
            "Weight / kg": format_weight_de(self.weight_kg),
        }


def format_weight_de(kg: float) -> str:
    return f"{kg:.1f}".replace(".", ",")


def format_coord(v: float | None) -> str:
    if v is None:
        return ""
    return f"{v:.2f}".replace(".", ",")


def calc_weight_kg(length: int, width: int, height: int, geometry: str) -> float:
    if geometry == "round":
        r = length / 2
        vol = math.pi * r * r * height
    else:
        vol = length * width * height
    return vol * CONCRETE_DENSITY_G_CM3 / 1000
