"""OCR fallback for scanned / image-only construction PDFs."""

from __future__ import annotations

import logging
from pathlib import Path

from config.settings import MIN_TEXT_CHARS_FOR_NATIVE

logger = logging.getLogger(__name__)


def is_tesseract_available() -> bool:
    try:
        import pytesseract  # noqa: F401
        return True
    except ImportError:
        return False


def ocr_page_image(image) -> str:
    import pytesseract
    return pytesseract.image_to_string(image, lang="deu+eng")


def pdf_page_to_image(pdf_path: Path, page_index: int = 0, dpi: int = 200):
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(str(pdf_path))
        page = doc[page_index]
        pix = page.get_pixmap(dpi=dpi)
        from PIL import Image
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        doc.close()
        return img
    except ImportError:
        try:
            from pdf2image import convert_from_path
            images = convert_from_path(str(pdf_path), dpi=dpi, first_page=page_index + 1, last_page=page_index + 1)
            return images[0] if images else None
        except ImportError:
            logger.warning("Install pymupdf or pdf2image for OCR support")
            return None


def extract_text_with_ocr_fallback(pdf_path: Path, native_text: str, page_index: int = 0) -> tuple[str, str]:
    """
    Returns (text, source) where source is 'native' or 'ocr'.
    """
    if len(native_text.strip()) >= MIN_TEXT_CHARS_FOR_NATIVE:
        return native_text, "native"

    if not is_tesseract_available():
        logger.warning("Short text in %s — install pytesseract for OCR fallback", pdf_path.name)
        return native_text, "native"

    img = pdf_page_to_image(pdf_path, page_index)
    if img is None:
        return native_text, "native"

    logger.info("OCR fallback for %s page %s", pdf_path.name, page_index)
    ocr_text = ocr_page_image(img)
    return ocr_text if len(ocr_text.strip()) > len(native_text.strip()) else native_text, "ocr"
