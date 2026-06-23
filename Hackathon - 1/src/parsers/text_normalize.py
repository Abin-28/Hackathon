"""Normalize PDF text encoding quirks."""

from __future__ import annotations

import re


def normalize_pdf_text(text: str) -> str:
    text = text.replace("\u0420", "Ø").replace("\u00d8", "Ø").replace("�", "Ø")
    text = re.sub(r"RDOK\s*=\s*\n\s*-\s*\n", "RDOK= -", text)
    text = re.sub(r"RDUK\s*=\s*\n\s*-\s*\n", "RDUK= -", text)
    text = re.sub(r"d\s*=\s*\n\s*(\d+)\s*cm", r"d=\1cm", text)
    return text
