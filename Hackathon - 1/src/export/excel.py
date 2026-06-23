"""Export openings to Excel."""

from __future__ import annotations

from pathlib import Path

from src.models.opening import Opening

COLUMNS = [
    "Floor",
    "Plan file (PDF)",
    "Length / cm",
    "Width / cm",
    "Height / cm",
    "Geometry",
    "Type",
    "X / m",
    "Y / m",
    "Grid ref",
    "Label",
    "Number",
    "Weight / kg",
]


def _write_sheet(ws, openings: list[Opening]) -> None:
    from openpyxl.styles import Font

    for col_idx, header in enumerate(COLUMNS, start=1):
        ws.cell(row=1, column=col_idx, value=header).font = Font(bold=True)

    for row_idx, opening in enumerate(openings, start=2):
        row = opening.as_row()
        for col_idx, header in enumerate(COLUMNS, start=1):
            ws.cell(row=row_idx, column=col_idx, value=row[header])

    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 2, 10), 35)


def export_to_excel(
    printable: list[Opening],
    output_path: Path,
    excluded: list[Opening] | None = None,
) -> None:
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Printable_under_25kg"
    _write_sheet(ws, printable)

    if excluded:
        ws2 = wb.create_sheet("Excluded_over_25kg")
        _write_sheet(ws2, excluded)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
