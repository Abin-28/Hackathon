# Riedel Bau — Floor Slab Opening Extractor

## Run (one command)

```powershell
pip install -r requirements.txt
python main.py
```

## Output (`output/` folder)

| File | What it is |
|------|------------|
| `openings_output.xlsx` | Full data — printable + excluded sheets |
| `report.html` | Visual summary — **open this in browser** |
| `visuals/SP_U1_0001_openings.png` | Each plan with coloured dots on detected openings |

**Legend on maps:** Green = ceiling, Blue = wall, Red = over 25 kg

## Input

Put all construction PDFs in `input/` folder.

## Excel columns

Floor | Plan file | Length | Width | Height | Geometry | Type | X/m | Y/m | Grid ref | Label | Number | Weight/kg

- **Geometry** = `round` or `rectangular` only
- **Height** = slab thickness (cm)
- **Label** = plan symbol text (e.g. `DDB 20/50`, `WDB Ø15`); empty if detected from drawing only
- **Printable sheet** = frames ≤ 25 kg for 3D printer

## Rebecca's 3 challenges (handled in code)

| Challenge | Module | How |
|-----------|--------|-----|
| **Missing labels** (drawing only) | `src/spatial/unlabeled.py` + `src/vision/shape_detector.py` | Detects filled vector symbols + Hough circles; adds row only if no label nearby |
| **One label → many openings** | `src/spatial/linking.py` | Links label text to nearby matching shapes; `Number` = count of distinct shapes |
| **Overlapping plans** | `src/spatial/deduplication.py` | Merges same opening across sheets; drops copies on plans that reference detail sheets |

## Project layout

```
main.py          ← run this
input/           ← PDFs
output/          ← results
src/             ← code
config/          ← settings
```
