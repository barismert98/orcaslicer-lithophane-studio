"""What the tab sends, turned into a checked design, and the numbers it shows back."""
from __future__ import annotations

import base64
import math
import re
from dataclasses import replace

from . import optics, preview, relief, shape

MAX_PRINT = 240.0  # mm on an X1 Carbon, leaving room for the purge and exclusion areas
PREVIEW_LONG_SIDE = 240  # samples: the first pass, quick enough to follow a slider
PREVIEW_DETAIL_LONG_SIDE = 600  # samples: the second pass; a 150 mm panel or smaller shows every printed sample
FILAMENT_DENSITY = 1.24  # g per cm3, PLA
CUBIC_MM_PER_CM3 = 1000.0
LAYER_CHOICES = (0.08, 0.12, 0.16)
FORMS = (relief.FLAT_PANEL, relief.CURVED, relief.CYLINDER)
ORIENTATIONS = (relief.UPRIGHT, relief.FLAT_PRINT)
BYTE = 255
NO_MATERIAL = 0  # in the thickness map; real thickness starts at 1
RELIEF_OUTSIDE, RELIEF_INSIDE = "outside", "inside"
RELIEF_SIDES = (RELIEF_OUTSIDE, RELIEF_INSIDE)
DEFAULT_BASE_RING = True  # it also gives a lamp its wide first layer, so it stays on unless turned off


def default_params() -> dict:
    design = relief.Design()
    return {
        "shape": design.shape,
        "width": design.width,
        "height": design.height,
        "frame": design.frame,
        "form": design.form,
        "arc_degrees": design.arc_degrees,
        "orientation": design.orientation,
        "thin": design.thin,
        "thick": design.thick,
        "layer_height": design.layer_height,
        "pitch": design.pitch,
        "auto_tone": design.auto_tone,
        "contrast": design.contrast,
        "gamma": design.gamma,
        "attenuation": design.filament.attenuation,
        "relief_side": RELIEF_OUTSIDE,
        "base_ring": DEFAULT_BASE_RING,
        "ring_opening": design.ring_opening,
        "hanger": design.hanger,
    }


def opening_params(saved) -> dict:
    """Defaults with any saved value on top; options from an older version are ignored."""
    params = default_params()
    for key, value in (saved or {}).items():
        if key in params:
            params[key] = value
    return params


def _filament(attenuation: float) -> optics.Filament:
    base = optics.WHITE_PLA
    ratio = attenuation / base.attenuation
    return optics.Filament(base.name, tuple(value * ratio for value in base.attenuation_rgb), base.stretch)


def _number(params: dict, key: str) -> float:
    try:
        return float(params[key])
    except (TypeError, ValueError):
        raise ValueError(f"{key.replace('_', ' ').capitalize()} is not a number") from None


def _choice(params: dict, key: str, options: tuple) -> str:
    if params[key] not in options:
        raise ValueError(f"Unknown {key}: {params[key]}")
    return params[key]


def _check_fits(design: relief.Design) -> None:
    art_width, art_height = design.art_size()
    if design.form == relief.CYLINDER:
        width, height = art_width / math.pi + 2 * design.frame_thickness, art_height + 2 * design.frame
    else:
        width, height = art_width + 2 * design.frame, art_height + 2 * design.frame
    if width > MAX_PRINT:
        raise ValueError(f"This is too wide for the printer: {width:.0f} mm, at most {MAX_PRINT:.0f} mm")
    extra = (design.foot_height if design.has_foot else 0.0) + (relief.HANGER_EXTRA_HEIGHT if design.hanger else 0.0)
    if height + extra > MAX_PRINT:
        raise ValueError(f"This is too tall for the printer: {height + extra:.0f} mm, at most {MAX_PRINT:.0f} mm")


def design_from(raw: dict) -> relief.Design:
    params = opening_params(raw)
    form = _choice(params, "form", FORMS)
    chosen_shape = shape.RECTANGLE if form == relief.CYLINDER else _choice(params, "shape", shape.SHAPES)
    orientation = _choice(params, "orientation", ORIENTATIONS)
    design = relief.Design(
        shape=chosen_shape,
        width=_number(params, "width"),
        height=_number(params, "height"),
        frame=_number(params, "frame"),
        form=form,
        arc_degrees=_number(params, "arc_degrees"),
        orientation=orientation,
        relief_inside=_choice(params, "relief_side", RELIEF_SIDES) == RELIEF_INSIDE and orientation != relief.FLAT_PRINT,
        base_ring=form == relief.CYLINDER and bool(params["base_ring"]),
        ring_opening=_number(params, "ring_opening"),
        hanger=form != relief.CYLINDER and bool(params["hanger"]),
        thin=_number(params, "thin"),
        thick=_number(params, "thick"),
        frame_thickness=max(_number(params, "thick") + relief.FRAME_EXTRA, relief.Design.frame_thickness),
        layer_height=_choice_layer(params),
        pitch=_number(params, "pitch"),
        auto_tone=bool(params["auto_tone"]),
        contrast=_number(params, "contrast"),
        gamma=_number(params, "gamma"),
        filament=_filament(_number(params, "attenuation")),
    )
    design = _fitted_ring(design)
    design.validate()
    _check_fits(design)
    return design


def _fitted_ring(design: relief.Design) -> relief.Design:
    """Keeps the light opening inside the lamp as its size changes; a lamp too narrow has no ring."""
    if not design.base_ring:
        return design
    largest = design.inside_diameter() - 2 * relief.MIN_RING_LEDGE
    if largest < relief.MIN_RING_OPENING:
        return replace(design, base_ring=False)
    return replace(design, ring_opening=min(max(design.ring_opening, relief.MIN_RING_OPENING), largest))


def _choice_layer(params: dict) -> float:
    layer = _number(params, "layer_height")
    if layer not in LAYER_CHOICES:
        raise ValueError(f"Layer height must be one of {LAYER_CHOICES}")
    return layer


def preview_design(design: relief.Design, long_side: int = PREVIEW_LONG_SIDE) -> relief.Design:
    """The same design with at most `long_side` samples, and never finer than the print."""
    width, height = design.art_size()
    return replace(design, pitch=max(design.pitch, max(width, height) / long_side))


def preview_stages(design: relief.Design) -> list:
    """A quick pass and then a detailed one; a small panel only needs the one."""
    stages = [preview_design(design), preview_design(design, PREVIEW_DETAIL_LONG_SIDE)]
    return stages[1:] if stages[0].pitch == stages[1].pitch else stages


def _foot_rows(field) -> int:
    middle = field.columns // 2
    return sum(1 for row in range(field.rows) if field.foot[field.index(middle, row)])


def _thickness_bytes(field, design: relief.Design, hidden_rows: int) -> bytes:
    span = design.frame_thickness - design.thin
    out = bytearray()
    for row in range(field.rows - 1, hidden_rows - 1, -1):
        for column in range(field.columns):
            vertex = field.index(column, row)
            if field.used[vertex]:
                share = min(max((field.front[vertex] - design.thin) / span, 0.0), 1.0)
                out.append(1 + round(share * (BYTE - 1)))
            else:
                out.append(NO_MATERIAL)
    return bytes(out)


def preview_payload(quick: relief.Design, field) -> dict:
    """The backlit picture and the thickness map of a preview field, both without the foot."""
    rendered = preview.render(field, quick)
    hidden = _foot_rows(field)
    height = field.rows - hidden
    return {
        "width": field.columns,
        "height": height,
        "form": quick.form,
        "arc_degrees": quick.arc_degrees,
        "rgb": base64.b64encode(rendered.rgb[:3 * field.columns * height]).decode("ascii"),
        "thickness": base64.b64encode(_thickness_bytes(field, quick, hidden)).decode("ascii"),
    }


def stats(design: relief.Design, field) -> dict:
    """Printed size, and a material estimate from the thickness of every cell."""
    used = [vertex for vertex, flag in enumerate(field.used) if flag]
    xs = [field.xs[v] for v in used]
    ys = [field.ys[v] for v in used]
    cell_area = field.column_spacing * field.row_spacing
    volume = cell_area * sum(field.front[v] + field.back[v] for v in used)
    black = optics.black_level(design.filament, design.thin, design.thick)
    return {
        "width_mm": round(_printed_width(design, max(xs) - min(xs)), 1),
        "height_mm": round(max(ys) - min(ys), 1),
        "grams": round(volume / CUBIC_MM_PER_CM3 * FILAMENT_DENSITY, 1),
        "contrast_ratio": round(1 / black, 1),
        "inside_mm": round(design.inside_diameter(), 1) if design.form == relief.CYLINDER else None,
    }


def _printed_width(design: relief.Design, lattice_width: float) -> float:
    """What a ruler would read across the print: a cylinder's width is its outer diameter."""
    if design.form != relief.CYLINDER:
        return lattice_width
    outer_wall = 0.0 if design.relief_inside else design.frame_thickness
    return lattice_width / math.pi + 2 * outer_wall


def first_number(value):
    """The first number in a preset value, which may be a list or a comma-joined string."""
    match = re.search(r"[\d.]+", str(value)) if value is not None else None
    return float(match.group()) if match else None


def bed_center(printable_area, fallback: tuple) -> tuple:
    """The middle of a preset's printable area, such as "0x0,256x0,256x256,0x256"."""
    corners = re.findall(r"([-\d.]+)x([-\d.]+)", str(printable_area or ""))
    if not corners:
        return fallback
    xs, ys = [float(x) for x, _ in corners], [float(y) for _, y in corners]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
