"""
Riedel Bau — Floor Slab Opening Extractor

Run:
    python main.py

Output folder:
    output/openings_output.xlsx   — Excel data
    output/report.html            — visual summary (open in browser)
    output/visuals/*.png          — each plan with markers
"""

from __future__ import annotations

import logging
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from config.settings import OUTPUT_DIR  # noqa: E402
from src.export.excel import export_to_excel  # noqa: E402
from src.export.visualize import export_all_visuals  # noqa: E402
from src.pipeline.runner import run_pipeline  # noqa: E402


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    printable, excluded, pdf_paths = run_pipeline(ROOT)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    excel_path = OUTPUT_DIR / "openings_output.xlsx"
    try:
        export_to_excel(printable, excel_path, excluded=excluded)
    except PermissionError:
        print("ERROR: Close openings_output.xlsx in Excel, then run python main.py again.")
        return

    report_path = export_all_visuals(ROOT, printable, excluded, OUTPUT_DIR)

    print(f"PDFs processed: {len(pdf_paths)}")
    for p in pdf_paths:
        print(f"  - {p.name}")
    print(f"Printable (<=25 kg): {len(printable)}")
    print(f"Excluded (>25 kg): {len(excluded)}")
    print(f"Excel:  {excel_path}")
    print(f"Report: {report_path}")
    print(f"Images: {OUTPUT_DIR / 'visuals'}")

    try:
        webbrowser.open(report_path.as_uri())
    except Exception:
        pass


if __name__ == "__main__":
    main()
