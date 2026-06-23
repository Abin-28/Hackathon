"""Read PDF pages: native text, word positions, and metadata."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pypdf


@dataclass
class PdfPage:
    index: int
    text: str
    words: list[dict] = field(default_factory=list)
    width_pt: float = 0.0
    height_pt: float = 0.0


@dataclass
class PdfDocument:
    path: Path
    pages: list[PdfPage] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        return "".join(p.text for p in self.pages)

    @property
    def char_count(self) -> int:
        return len(self.full_text.strip())


def load_pdf(path: Path) -> PdfDocument:
    doc = PdfDocument(path=path)
    reader = pypdf.PdfReader(str(path))

    plumber_pages = None
    try:
        import pdfplumber
        plumber = pdfplumber.open(str(path))
        plumber_pages = plumber.pages
    except ImportError:
        plumber = None

    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        words: list[dict] = []
        w_pt, h_pt = float(page.mediabox.width), float(page.mediabox.height)

        if plumber_pages and i < len(plumber_pages):
            pp = plumber_pages[i]
            w_pt, h_pt = float(pp.width), float(pp.height)
            try:
                words = pp.extract_words(keep_blank_chars=False, use_text_flow=True) or []
            except Exception:
                words = []

        doc.pages.append(
            PdfPage(index=i, text=text, words=words, width_pt=w_pt, height_pt=h_pt)
        )

    if plumber_pages is not None:
        try:
            plumber.close()
        except Exception:
            pass

    return doc
