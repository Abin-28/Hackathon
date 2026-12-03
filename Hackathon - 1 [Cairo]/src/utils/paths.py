"""Plan metadata helpers."""

from __future__ import annotations

import re
from pathlib import Path

from config.settings import DEFAULT_FLOOR


def plan_name_from_file(filename: str) -> str:
    """Plan name = PDF filename without extension (e.g. SP_U1_0001)."""
    return Path(filename).stem


def floor_from_filename(filename: str) -> str:
    """
    Read floor from filename when possible:
      SP_U1_0001 -> U1
      SP_U2_0001 -> U2
      Floor_2_OG   -> 2OG
    """
    stem = Path(filename).stem
    m = re.search(r"U(\d+)", stem, re.IGNORECASE)
    if m:
        return f"U{m.group(1)}"
    m = re.search(r"(\d+)\s*_?\s*OG", stem, re.IGNORECASE)
    if m:
        return f"{m.group(1)}OG"
    return DEFAULT_FLOOR


def discover_pdf_paths(root: Path) -> list[Path]:
    input_dir = root / "input"
    search_dirs = [input_dir] if input_dir.is_dir() and any(input_dir.glob("*.pdf")) else [root]

    seen: set[str] = set()
    paths: list[Path] = []
    for folder in search_dirs:
        if not folder.is_dir():
            continue
        for p in sorted(folder.glob("*.pdf")):
            if p.name not in seen:
                seen.add(p.name)
                paths.append(p)
    return paths
