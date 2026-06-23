"""Main extraction pipeline with all 3 Riedel Bau challenges handled."""

from __future__ import annotations

import logging
from pathlib import Path

from config.settings import MAX_FRAME_WEIGHT_KG
from src.models.opening import Opening
from src.ocr.engine import extract_text_with_ocr_fallback
from src.parsers.heights import (
    default_slab_height,
    height_from_text_window,
    parse_slab_heights_by_diameter,
)
from src.parsers.labels import parse_labels_from_text, parse_labels_from_words
from src.parsers.scale import parse_scale
from src.parsers.text_normalize import normalize_pdf_text
from src.readers.pdf_reader import load_pdf
from src.spatial.coordinates import extract_grid_axes
from src.spatial.deduplication import deduplicate_overlapping_plans, filter_by_max_weight
from src.spatial.linking import link_page
from src.spatial.unlabeled import unlabeled_openings_from_shapes
from src.spatial.zones import build_zones_from_words, thickness_for_point
from src.utils.paths import discover_pdf_paths, floor_from_filename, plan_name_from_file
from src.vision.shape_detector import detect_shapes_on_page

logger = logging.getLogger(__name__)


def process_pdf(pdf_path: Path) -> list[Opening]:
    doc = load_pdf(pdf_path)
    plan_file = plan_name_from_file(pdf_path.name)
    floor = floor_from_filename(pdf_path.name)
    all_openings: list[Opening] = []

    for page in doc.pages:
        text, _ = extract_text_with_ocr_fallback(pdf_path, page.text, page.index)
        text = normalize_pdf_text(text)

        labels = parse_labels_from_words(page.words, text) or parse_labels_from_text(text)
        shapes = detect_shapes_on_page(
            pdf_path, page.index, parse_scale(text), page.width_pt, page.height_pt
        )

        slab_by_d = parse_slab_heights_by_diameter(text)
        default_h = default_slab_height(slab_by_d)
        zones = build_zones_from_words(page.words, text, page.height_pt, page.width_pt)
        scale = parse_scale(text)
        x_axes, y_axes = extract_grid_axes(page.words)

        def height_for_label(label):
            window = text[max(0, label.text_start - 120) : label.text_end + 220]
            diam = label.length_cm if label.shape == "round" else None
            h = height_from_text_window(
                window, diam, slab_by_d.get(label.length_cm, default_h) if diam else default_h
            )
            if label.x_pt is not None and label.y_pt is not None:
                h_z, _ = thickness_for_point(label.x_pt, label.y_pt, zones, h)
                if diam is None:
                    h = h_z
            return h

        linked = link_page(
            labels, shapes, plan_file, floor, slab_by_d, default_h,
            height_for_label, page.height_pt, scale, x_axes, y_axes,
        )
        all_openings.extend(linked.openings)

        all_openings.extend(
            unlabeled_openings_from_shapes(
                shapes,
                linked.used_shape_ids,
                labels,
                plan_file,
                floor,
                default_h,
                page.height_pt,
                scale,
                x_axes,
                y_axes,
                zones,
                thickness_for_point,
            )
        )

    return all_openings


def run_pipeline(root: Path) -> tuple[list[Opening], list[Opening], list[Path]]:
    pdf_paths = discover_pdf_paths(root)
    if not pdf_paths:
        logger.warning("No PDF files in input/ folder")
        return [], [], []

    all_openings: list[Opening] = []
    for pdf_path in pdf_paths:
        logger.info("Processing %s", pdf_path.name)
        all_openings.extend(process_pdf(pdf_path))

    all_openings = deduplicate_overlapping_plans(all_openings, pdf_paths)
    return *filter_by_max_weight(all_openings, MAX_FRAME_WEIGHT_KG), pdf_paths
