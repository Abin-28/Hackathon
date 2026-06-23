"""Parse plan legend to discover which codes mean ceiling vs wall."""

from __future__ import annotations

import re


def parse_legend_codes(text: str) -> dict[str, str]:
    """
    Scan legend area for patterns like:
      DDB - Deckendurchbruch
      WDB - Wanddurchbruch
    Returns {code: Ceiling|Wall}.
    """
    mapping: dict[str, str] = {}
    patterns = [
        (r"\b(DDB|DA|DD)\b[^\n]{0,40}(?:decke|decken|decke)", "Ceiling"),
        (r"\b(WDB|WA|WD)\b[^\n]{0,40}(?:wand|wände)", "Wall"),
        (r"(?:decke|decken)[^\n]{0,40}\b(DDB|DA|DD)\b", "Ceiling"),
        (r"(?:wand|wände)[^\n]{0,40}\b(WDB|WA|WD)\b", "Wall"),
    ]
    for pat, kind in patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            code = m.group(1).upper()
            mapping[code] = kind

    # Defaults from hackathon brief when legend not found
    for code in ("DDB", "DA", "DD"):
        mapping.setdefault(code, "Ceiling")
    for code in ("WDB", "WA", "WD"):
        mapping.setdefault(code, "Wall")
    return mapping
