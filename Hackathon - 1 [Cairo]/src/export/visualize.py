"""Visual maps of detected openings on each plan + HTML summary."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from config.settings import INPUT_DIR, MAX_FRAME_WEIGHT_KG
from src.models.opening import Opening
from src.utils.paths import discover_pdf_paths


def _color_for(op: Opening) -> tuple[int, int, int]:
    if op.weight_kg > MAX_FRAME_WEIGHT_KG:
        return (220, 50, 50)  # red = too heavy
    if op.opening_type == "Ceiling":
        return (30, 180, 80)  # green
    return (30, 120, 220)  # blue = wall


def render_plan_image(
    pdf_path: Path,
    openings: list[Opening],
    output_png: Path,
    dpi: int = 110,
) -> None:
    try:
        import fitz
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return

    plan_openings = [o for o in openings if o.plan_file == pdf_path.stem and o.x_pt is not None]
    if not plan_openings:
        return

    doc = fitz.open(str(pdf_path))
    page = doc[0]
    page_w, page_h = page.rect.width, page.rect.height
    pix = page.get_pixmap(dpi=dpi)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    doc.close()

    draw = ImageDraw.Draw(img, "RGBA")
    sx = pix.width / page_w
    sy = pix.height / page_h

    for op in plan_openings:
        x = op.x_pt * sx
        y = op.y_pt * sy
        color = _color_for(op)
        r = max(8, min(18, 6 + op.number * 2))
        draw.ellipse([x - r, y - r, x + r, y + r], outline=color + (255,), width=3, fill=color + (60,))
        marker = op.label or (
            f"{op.length_cm}x{op.width_cm}" if op.geometry == "rectangular" else f"O{op.length_cm}"
        )
        draw.text((x + r + 2, y - 6), marker, fill=color)

    output_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_png, "PNG")


def export_summary_html(
    printable: list[Opening],
    excluded: list[Opening],
    visuals_dir: Path,
    output_html: Path,
) -> None:
    all_ops = printable + excluded
    by_plan = Counter(o.plan_file for o in all_ops)
    by_type = Counter(o.opening_type for o in all_ops)
    labeled = sum(1 for o in all_ops if o.label)

    images = sorted(visuals_dir.glob("*_openings.png"))
    img_rows = ""
    for img in images:
        rel = img.name
        plan = img.stem.replace("_openings", "")
        count = by_plan.get(plan, 0)
        img_rows += f"""
        <div class="card">
          <h3>{plan}</h3>
          <p>{count} opening groups detected</p>
          <img src="visuals/{rel}" alt="{plan}">
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Opening Extraction Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; background: #f5f7fa; color: #222; }}
    h1 {{ color: #1a5276; }}
    .stats {{ display: flex; gap: 16px; flex-wrap: wrap; margin: 20px 0; }}
    .stat {{ background: white; padding: 16px 24px; border-radius: 8px; box-shadow: 0 1px 4px #0002; }}
    .stat b {{ font-size: 1.6em; display: block; }}
    .legend span {{ margin-right: 16px; }}
    .dot {{ display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 4px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 20px; }}
    .card {{ background: white; padding: 16px; border-radius: 8px; box-shadow: 0 1px 4px #0002; }}
    .card img {{ width: 100%; border: 1px solid #ddd; border-radius: 4px; }}
    a {{ color: #1a5276; }}
  </style>
</head>
<body>
  <h1>Floor Slab Opening Extraction Report</h1>
  <p>Auto-generated from construction PDFs. Green = ceiling, blue = wall, red = over 25 kg.</p>

  <div class="stats">
    <div class="stat"><b>{len(all_ops)}</b>Total opening groups</div>
    <div class="stat"><b>{len(printable)}</b>Printable (&le;{MAX_FRAME_WEIGHT_KG:g} kg)</div>
    <div class="stat"><b>{len(excluded)}</b>Excluded (&gt;{MAX_FRAME_WEIGHT_KG:g} kg)</div>
    <div class="stat"><b>{len(by_plan)}</b>Plan files</div>
  </div>

  <p class="legend">
    <span><i class="dot" style="background:#1eb450"></i>Ceiling</span>
    <span><i class="dot" style="background:#1e78dc"></i>Wall</span>
    <span><i class="dot" style="background:#dc3232"></i>Over 25 kg</span>
  </p>

  <p><a href="openings_output.xlsx">Download Excel: openings_output.xlsx</a></p>

  <h2>Plan visuals</h2>
  <div class="grid">{img_rows or "<p>No position data for visuals.</p>"}</div>

  <h2>Breakdown</h2>
  <ul>
    <li>By type: {dict(by_type)}</li>
    <li>With plan label: {labeled} / {len(all_ops)}</li>
  </ul>
</body>
</html>"""

    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(html, encoding="utf-8")


def export_all_visuals(
    root: Path,
    printable: list[Opening],
    excluded: list[Opening],
    output_dir: Path,
) -> Path:
    all_ops = printable + excluded
    visuals_dir = output_dir / "visuals"
    visuals_dir.mkdir(parents=True, exist_ok=True)

    for pdf_path in discover_pdf_paths(root):
        out_png = visuals_dir / f"{pdf_path.stem}_openings.png"
        render_plan_image(pdf_path, all_ops, out_png)

    html_path = output_dir / "report.html"
    export_summary_html(printable, excluded, visuals_dir, html_path)
    return html_path
