"""Project settings."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_ROOT / "input"
OUTPUT_DIR = PROJECT_ROOT / "output"

DEFAULT_FLOOR = "U1"
CONCRETE_DENSITY_G_CM3 = 2.4
MAX_FRAME_WEIGHT_KG = 25.0
DEFAULT_SCALE = 50
MIN_TEXT_CHARS_FOR_NATIVE = 500
POSITION_TOLERANCE_M = 0.25
LABEL_SHAPE_LINK_RADIUS_PT = 150  # arrow reach from label to opening on 1:50 plans
MIN_SHAPE_SEPARATION_PT = 35  # distinct openings must be this far apart
MAX_SHAPES_PER_LABEL = 5
VISION_DPI = 72
VISION_MAX_DIMENSION_PX = 1800
MAX_OPENING_CM = 200
MIN_OPENING_CM = 5
