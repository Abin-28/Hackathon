"""OCR package — scanned PDF text extraction."""

from src.ocr.engine import extract_text_with_ocr_fallback, is_tesseract_available

__all__ = ["extract_text_with_ocr_fallback", "is_tesseract_available"]
