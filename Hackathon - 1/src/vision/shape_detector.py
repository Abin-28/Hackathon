"""Detect openings on plan drawings: filtered PDF vectors + OpenCV circles."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from config.settings import MAX_OPENING_CM, MIN_OPENING_CM, VISION_DPI, VISION_MAX_DIMENSION_PX

logger = logging.getLogger(__name__)


@dataclass
class DetectedShape:
    shape: str  # round | rectangular
    length_cm: int
    width_cm: int
    x_pt: float
    y_pt: float


def _paper_pt_to_real_cm(pt: float, scale: int) -> float:
    return (pt * 2.54 / 72) * scale


def detect_vector_shapes(pdf_path, page_index: int, scale: int) -> list[DetectedShape]:
    """Filled vector symbols only (typical green/solid opening markers on CAD exports)."""
    try:
        import fitz
    except ImportError:
        return []

    shapes: list[DetectedShape] = []
    try:
        doc = fitz.open(str(pdf_path))
        page = doc[page_index]
        for drawing in page.get_drawings():
            if drawing.get("type") != "f":
                continue
            rect = drawing.get("rect")
            if rect is None:
                continue
            w_pt, h_pt = rect.width, rect.height
            if w_pt < 4 or h_pt < 4:
                continue
            w_cm = round(_paper_pt_to_real_cm(w_pt, scale))
            h_cm = round(_paper_pt_to_real_cm(h_pt, scale))
            lo, hi = min(w_cm, h_cm), max(w_cm, h_cm)
            if lo < MIN_OPENING_CM or hi > MAX_OPENING_CM:
                continue
            cx, cy = (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2
            if abs(w_cm - h_cm) <= max(2, lo * 0.15):
                d = max(w_cm, h_cm)
                shapes.append(DetectedShape("round", d, d, cx, cy))
            else:
                shapes.append(DetectedShape("rectangular", hi, lo, cx, cy))
        doc.close()
    except Exception as e:
        logger.debug("Vector detection: %s", e)
    return shapes


def _downscale(gray, max_dim: int):
    import cv2

    h, w = gray.shape[:2]
    if max(h, w) <= max_dim:
        return gray, 1.0
    s = max_dim / max(h, w)
    return cv2.resize(gray, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA), s


def detect_cv_circles(
    pdf_path, page_index: int, scale: int, page_width_pt: float, page_height_pt: float
) -> list[DetectedShape]:
    """Round openings via Hough circles (for scanned / raster-heavy sheets)."""
    try:
        import cv2
        import fitz
        import numpy as np
    except ImportError:
        return []

    try:
        doc = fitz.open(str(pdf_path))
        page = doc[page_index]
        pix = page.get_pixmap(dpi=VISION_DPI)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        if pix.n == 4:
            img = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
        else:
            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        doc.close()

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray_small, rs = _downscale(cv2.medianBlur(gray, 5), VISION_MAX_DIMENSION_PX)
        px_per_cm = (pix.width / page_width_pt) * (72 / 2.54)
        shapes: list[DetectedShape] = []

        min_r = max(3, int((MIN_OPENING_CM / scale) * px_per_cm / 2 * rs))
        max_r = max(min_r + 2, int((MAX_OPENING_CM / scale) * px_per_cm / 2 * rs))

        try:
            circles = cv2.HoughCircles(
                gray_small,
                cv2.HOUGH_GRADIENT,
                dp=2,
                minDist=max(min_r * 2, 10),
                param1=100,
                param2=45,
                minRadius=min_r,
                maxRadius=max_r,
            )
        except cv2.error:
            circles = None

        if circles is not None:
            for c in circles[0][:25]:
                x_px, y_px, r_px = [v / rs for v in c]
                diam = round((2 * r_px / px_per_cm) * scale)
                if MIN_OPENING_CM <= diam <= MAX_OPENING_CM:
                    shapes.append(
                        DetectedShape(
                            "round",
                            diam,
                            diam,
                            x_px / pix.width * page_width_pt,
                            y_px / pix.height * page_height_pt,
                        )
                    )
        return shapes
    except Exception as e:
        logger.warning("CV detection skipped: %s", e)
        return []


def _dedupe_shapes(shapes: list[DetectedShape], dist_pt: float = 15) -> list[DetectedShape]:
    kept: list[DetectedShape] = []
    for sh in shapes:
        if any(
            sh.shape == k.shape
            and sh.length_cm == k.length_cm
            and sh.width_cm == k.width_cm
            and abs(sh.x_pt - k.x_pt) < dist_pt
            and abs(sh.y_pt - k.y_pt) < dist_pt
            for k in kept
        ):
            continue
        kept.append(sh)
    return kept


def detect_shapes_on_page(
    pdf_path, page_index: int, scale: int, page_width_pt: float, page_height_pt: float
) -> list[DetectedShape]:
    vectors = detect_vector_shapes(pdf_path, page_index, scale)
    circles = detect_cv_circles(pdf_path, page_index, scale, page_width_pt, page_height_pt)
    return _dedupe_shapes(vectors + circles)
