"""Print settings that suit a lithophane, as OrcaSlicer process options."""
from __future__ import annotations

import math

from . import relief

MAX_LAYER_HEIGHT = 0.16  # above this the layer lines start to show through the light
OUTER_WALL_SPEED = 60  # mm/s
INNER_WALL_SPEED = 100
BRIM_WIDTH = 6.0  # mm, for shapes with no foot of their own
PER_VARIANT_KEYS = ("outer_wall_speed", "inner_wall_speed")  # OrcaSlicer keeps one value per nozzle-flow variant
VARIANTS = 2
EXTRA_WALLS = 1  # one more than the thickest area needs, so walls and infill never leave a gap between them
DEFAULT_BED_TYPE = "Supertack Plate"  # OrcaSlicer's name for the Bambu Cool Plate SuperTack


def recommended(design: relief.Design) -> dict:
    if design.layer_height > MAX_LAYER_HEIGHT:
        raise ValueError(f"layer height must be at most {MAX_LAYER_HEIGHT} mm for a lithophane")
    chosen = {
        "curr_bed_type": DEFAULT_BED_TYPE,
        "layer_height": design.layer_height,
        "wall_generator": "arachne",
        "outer_wall_line_width": design.line_width,
        "inner_wall_line_width": design.line_width,
        "wall_loops": math.ceil(design.frame_thickness / (2 * design.line_width)) + EXTRA_WALLS,
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "zig-zag",
        "outer_wall_speed": OUTER_WALL_SPEED,
        "inner_wall_speed": INNER_WALL_SPEED,
        "seam_position": "aligned",
        "enable_support": 0,
    }
    needs_brim = not design.has_foot and not design.base_ring and design.orientation == relief.UPRIGHT
    chosen["brim_type"] = "outer_only" if needs_brim else "no_brim"
    chosen["brim_width"] = BRIM_WIDTH if needs_brim else 0
    return chosen


def per_object(design: relief.Design) -> dict:
    """The recommended options as text for a model file; the plate type belongs to the project, not an object."""
    chosen = {key: str(value) for key, value in recommended(design).items() if key != "curr_bed_type"}
    for key in PER_VARIANT_KEYS:
        chosen[key] = ",".join([chosen[key]] * VARIANTS)
    return chosen
