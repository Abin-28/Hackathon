"""Challenge 3: deduplicate openings on overlapping plan sheets."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from config.settings import POSITION_TOLERANCE_M
from src.models.opening import Opening
from src.parsers.text_normalize import normalize_pdf_text
from src.readers.pdf_reader import load_pdf
from src.utils.paths import plan_name_from_file


def _plan_sort_key(plan_file: str) -> int:
    m = re.search(r"(\d{4})$", plan_file)
    return int(m.group(1)) if m else 9999


def parse_cross_references(text: str, own_plan: str) -> set[str]:
    refs = set(re.findall(r"SP_U\d+_\d{4}", text, re.I))
    refs.discard(own_plan)
    return refs


def build_reference_map(pdf_paths: list[Path]) -> dict[str, set[str]]:
    ref_map: dict[str, set[str]] = {}
    for p in pdf_paths:
        doc = load_pdf(p)
        text = normalize_pdf_text(doc.full_text)
        plan = plan_name_from_file(p.name)
        ref_map[plan] = parse_cross_references(text, plan)
    return ref_map


def _physical_key(op: Opening) -> tuple:
    if op.x_m is not None and op.y_m is not None:
        return (
            op.floor,
            op.length_cm,
            op.width_cm,
            op.height_cm,
            op.geometry,
            op.opening_type,
            round(op.x_m / POSITION_TOLERANCE_M),
            round(op.y_m / POSITION_TOLERANCE_M),
        )
    if op.grid_ref:
        return (
            op.floor,
            op.length_cm,
            op.width_cm,
            op.height_cm,
            op.geometry,
            op.opening_type,
            op.grid_ref,
        )
    return (
        op.floor,
        op.plan_file,
        op.length_cm,
        op.width_cm,
        op.height_cm,
        op.geometry,
        op.opening_type,
    )


def _pick_primary_plan(plans: set[str], ref_map: dict[str, set[str]]) -> str:
    """Prefer the detail sheet others reference (e.g. 0001 over 0002)."""
    for p in sorted(plans, key=_plan_sort_key):
        if any(p in ref_map.get(other, set()) for other in plans if other != p):
            return p
    return min(plans, key=_plan_sort_key)


def _same_opening(a: Opening, b: Opening) -> bool:
    if (
        a.floor,
        a.length_cm,
        a.width_cm,
        a.height_cm,
        a.geometry,
        a.opening_type,
    ) != (
        b.floor,
        b.length_cm,
        b.width_cm,
        b.height_cm,
        b.geometry,
        b.opening_type,
    ):
        return False
    if a.x_m is not None and b.x_m is not None and a.y_m is not None and b.y_m is not None:
        return (
            abs(a.x_m - b.x_m) <= POSITION_TOLERANCE_M
            and abs(a.y_m - b.y_m) <= POSITION_TOLERANCE_M
        )
    return bool(a.grid_ref) and a.grid_ref == b.grid_ref


def _drop_reference_copies(openings: list[Opening], ref_map: dict[str, set[str]]) -> list[Opening]:
    """Remove openings on overview sheets when the same opening exists on a referenced detail plan."""
    by_plan: dict[str, list[Opening]] = defaultdict(list)
    for op in openings:
        by_plan[op.plan_file].append(op)

    kept: list[Opening] = []
    for op in openings:
        refs = ref_map.get(op.plan_file, set())
        duplicate_on_ref = False
        for ref_plan in refs:
            for other in by_plan.get(ref_plan, []):
                if _same_opening(op, other):
                    duplicate_on_ref = True
                    break
            if duplicate_on_ref:
                break
        if not duplicate_on_ref:
            kept.append(op)
    return kept


def deduplicate_overlapping_plans(
    openings: list[Opening],
    pdf_paths: list[Path],
) -> list[Opening]:
    """
    Same physical opening on multiple overlapping sheets -> one row on primary plan.
    """
    ref_map = build_reference_map(pdf_paths)
    groups: dict[tuple, list[Opening]] = defaultdict(list)
    for op in openings:
        groups[_physical_key(op)].append(op)

    result: list[Opening] = []
    for group in groups.values():
        if len(group) == 1:
            result.append(group[0])
            continue

        plans = {g.plan_file for g in group}
        if len(plans) == 1:
            merged = group[0]
            merged.number = sum(g.number for g in group)
            result.append(merged)
            continue

        primary = _pick_primary_plan(plans, ref_map)
        keeper = next(g for g in group if g.plan_file == primary)
        keeper.number = max(g.number for g in group if g.plan_file == primary)
        result.append(keeper)

    result = _drop_reference_copies(result, ref_map)
    result.sort(key=lambda o: (_plan_sort_key(o.plan_file), o.opening_type, o.length_cm))
    return result


def filter_by_max_weight(openings: list[Opening], max_kg: float) -> tuple[list[Opening], list[Opening]]:
    ok, bad = [], []
    for op in openings:
        (ok if op.weight_kg <= max_kg else bad).append(op)
    return ok, bad
