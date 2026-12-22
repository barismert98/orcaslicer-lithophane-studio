"""What the tab sends, turned into a checked design, and the numbers it shows back."""
from __future__ import annotations

import base64
import math
import re
from dataclasses import replace

import numpy as np

from . import color, keychain, keyring, keyring_outline, optics, preview, relief, shape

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
MIN_SIZE = 20.0  # mm of picture; smaller than this the frame and the keyring leave almost no picture
MAX_FLAT_SIZE = 230.0  # mm a picture field accepts; the full check with frame and foot is _check_fits
MAX_FRAME = 15.0  # mm
MIN_KEYCHAIN_FRAME = 1.0  # mm: thinner, the separate parts of a heart or a paw no longer join into one piece
MIN_KEYRING_FRAME = keyring_outline.MIN_KEYRING_FRAME  # mm: keeps the keyring hole's 3 mm wall clear of the picture
# The loop choice of version 1.2.0 and earlier, as the shared keyring kinds closest to what it made.
LEGACY_LOOPS = {"none": keyring.NONE, "hanging": keyring.LOOP, "keyring": keyring.TAB}
# What the tab's other number fields accept, as (lowest, highest).
NUMBER_LIMITS = {
    "frame": (0.0, MAX_FRAME),
    "contrast": (0.5, 2.5),
    "gamma": (0.5, 2.0),
    "attenuation": (0.2, 4.0),
}
LABELS = {"attenuation": "Filament light loss", "color_layers": "Color layers", "color_pixel": "Color pixel size"}
# Print time in minutes = the sum of each coefficient times its feature (see print_features). Fitted with
# tools/fit_print_time.py to OrcaSlicer 2.5.2 slices of the photos in tests/inapp/fit, on the X1 Carbon profile
# with the settings this plugin stores on the object; tests/test_print_time.py guards the worst error.
# Upright, a layer is one row of the picture: its walls follow the row's zigzag. Lying flat, a layer is a
# thickness contour: walls run along every contour, and the whole area gets slow top and bottom surfaces.
PRINT_TIME_MODEL = {
    relief.UPRIGHT: {"line": 0.45749, "zigzag": 0.0026337, "fixed": -13.239},
    relief.FLAT_PRINT: {"line": 0.050644, "contours": 0.00068472, "area": 0.005824, "fixed": 13.344},
}

# A color print changes filament about once on every layer of the color bands that holds a color, plus once
# back to white above them. Each change on the X1 Carbon purges and wipes on the prime tower; this is a rough
# figure to be refitted from a sliced color print.
MINUTES_PER_FILAMENT_CHANGE = 1.5
COLOR_NAMES = ("cyan", "magenta", "yellow")
DEFAULT_COLOR_SLOTS = [1, 2, 3, 4]  # white, cyan, magenta, yellow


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
        "keyring": design.keyring,
        "hole_size": design.hole_size,
        "position": design.position,
        "corners": keyring.DEFAULT_CORNERS,
        "corner_radius": keyring.DEFAULT_CORNER_RADIUS,
        "color_mode": False,
        "color_layers": color.DEFAULT_LAYERS,
        "color_pixel": color.DEFAULT_PIXEL,
        "color_slots": list(DEFAULT_COLOR_SLOTS),
        "color_values": None,
    }


def opening_params(saved) -> dict:
    """Defaults with any saved value on top; old option names are mapped and unknown ones ignored."""
    params = default_params()
    for key, value in _shared_names(saved or {}).items():
        if key in params:
            params[key] = value
    return params


def _shared_names(saved: dict) -> dict:
    """Maps the shared keyring module's old names, then this plugin's own loop choice, to today's names."""
    saved = keyring.renamed(saved)
    if "loop" in saved:
        saved.setdefault("keyring", LEGACY_LOOPS.get(saved["loop"], keyring.NONE))
        del saved["loop"]
    return saved


def _filament(attenuation: float) -> optics.Filament:
    base = optics.WHITE_PLA
    ratio = attenuation / base.attenuation
    return optics.Filament(base.name, tuple(value * ratio for value in base.attenuation_rgb), base.stretch)


def _label(key: str) -> str:
    return LABELS.get(key, key.replace("_", " ").capitalize())


def _number(params: dict, key: str) -> float:
    try:
        value = float(params[key])
    except (TypeError, ValueError):
        raise ValueError(f"{_label(key)} is not a number") from None
    if not math.isfinite(value):
        raise ValueError(f"{_label(key)} is not a number")
    if key in NUMBER_LIMITS:
        low, high = NUMBER_LIMITS[key]
        if not low <= value <= high:
            raise ValueError(f"{_label(key)} must be between {low:g} and {high:g}")
    return value


def _size(params: dict, key: str, label: str) -> float:
    value = _number(params, key)
    if value < MIN_SIZE:
        raise ValueError(f"{label} must be at least {MIN_SIZE:g} mm")
    return value


def size_limits() -> dict:
    """What the size fields accept: a lamp's width is the distance around it, so it reaches much further."""
    return {"min": MIN_SIZE, "flat_max": MAX_FLAT_SIZE, "around_max": math.floor(MAX_PRINT * math.pi)}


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
    extra = design.foot_height if design.has_foot else 0.0
    if design.keyring != keyring.NONE:
        left, right, bottom, top = relief.build_domain(design)[0].extents()
        width, height, extra = right - left, top - bottom, 0.0
        if width > MAX_PRINT:
            raise ValueError(f"This is too wide for the printer: {width:.0f} mm, at most {MAX_PRINT:.0f} mm")
    if height + extra > MAX_PRINT:
        raise ValueError(f"This is too tall for the printer: {height + extra:.0f} mm, at most {MAX_PRINT:.0f} mm")


def design_from(raw: dict) -> relief.Design:
    params = opening_params(raw)
    form = _choice(params, "form", FORMS)
    in_color = bool(params["color_mode"])
    if in_color and form != relief.FLAT_PANEL:
        raise ValueError("Color prints are flat panels lying on the plate. Pick the flat panel form.")
    chosen_shape = shape.RECTANGLE if form == relief.CYLINDER else _choice(params, "shape", shape.ALL_SHAPES)
    # A bent panel lying on the plate would be an arch with nothing under it, so it always stands up.
    orientation = _choice(params, "orientation", ORIENTATIONS) if form == relief.FLAT_PANEL else relief.UPRIGHT
    if in_color:
        orientation = relief.FLAT_PRINT  # the color bands are layers, so they need the print lying down
    width = _size(params, "width", "Lamp width" if form == relief.CYLINDER else "Picture width")
    # A shape with one size takes its height from its width, so a height left from another shape is ignored.
    one_size = chosen_shape in shape_shares()
    height = shape.art_size(chosen_shape, width, width)[1] if one_size else _size(params, "height", "Picture height")
    frame = _number(params, "frame")
    if chosen_shape in keychain.KEYCHAIN_SHAPES:
        frame = max(frame, MIN_KEYCHAIN_FRAME)
    chosen_keyring = params["keyring"] if form != relief.CYLINDER else keyring.NONE
    if chosen_keyring != keyring.NONE:
        frame = max(frame, MIN_KEYRING_FRAME)
    corners = params["corners"] if keyring_outline.has_corners(chosen_shape) else keyring.SHARP
    design = relief.Design(
        shape=chosen_shape,
        width=width,
        height=height,
        frame=frame,
        form=form,
        arc_degrees=_number(params, "arc_degrees"),
        orientation=orientation,
        relief_inside=_choice(params, "relief_side", RELIEF_SIDES) == RELIEF_INSIDE and orientation != relief.FLAT_PRINT,
        base_ring=form == relief.CYLINDER and bool(params["base_ring"]),
        ring_opening=_number(params, "ring_opening"),
        keyring=chosen_keyring,
        hole_size=_number(params, "hole_size"),
        position=params["position"],
        corners=corners,
        corner_radius=_number(params, "corner_radius"),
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


def color_from(raw: dict) -> tuple:
    """The color settings and the palette, with measured light values in place of the estimates when given."""
    params = opening_params(raw)
    layers = _number(params, "color_layers")
    if layers != int(layers):
        raise ValueError("Color layers must be a whole number")
    settings = color.ColorSettings(int(layers), _number(params, "color_pixel"))
    settings.validate()
    slots = params["color_slots"]
    if not isinstance(slots, (list, tuple)) or not all(isinstance(slot, int) for slot in slots):
        raise ValueError("Pick a filament slot for white, cyan, magenta and yellow")
    base = color.DEFAULT_PALETTE
    return settings, color.Palette(base.white, _measured_colors(params["color_values"], base.colors), tuple(slots))


def _measured_colors(values, estimates: tuple) -> tuple:
    if not values:
        return estimates
    measured = []
    for name, estimate in zip(COLOR_NAMES, estimates):
        triple = values.get(name) if isinstance(values, dict) else None
        if not isinstance(triple, (list, tuple)) or len(triple) != color.COLOR_CHANNELS:
            raise ValueError(f"The {name} light values need three numbers")
        numbers = tuple(float(value) for value in triple)
        if not all(math.isfinite(value) and value > 0 for value in numbers):
            raise ValueError(f"The {name} light values must be positive numbers")
        measured.append(optics.Filament(estimate.name, numbers))
    return tuple(measured)


def _fitted_ring(design: relief.Design) -> relief.Design:
    """Keeps the light opening inside the lamp as its size changes.

    A lamp too narrow for an opening, or with a frame too low to hold the ring, has no ring; the tab says so.
    """
    if not design.base_ring:
        return design
    largest = design.inside_diameter() - 2 * relief.MIN_RING_LEDGE
    if largest < relief.MIN_RING_OPENING or design.frame < relief.RING_HEIGHT:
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


def preview_layer_height(design: relief.Design):
    """A print lying flat can only be whole layers thick, and the preview should show those steps."""
    return design.layer_height if design.orientation == relief.FLAT_PRINT else None


def shape_shares() -> dict:
    """Height over width for every shape with one size, so the tab can crop the picture to match."""
    return {name: shape.art_size(name, 1.0, 1.0)[1] for name in shape.ALL_SHAPES if name not in (shape.RECTANGLE, shape.OVAL, shape.ROUNDED_RECTANGLE)}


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
    rendered = preview.render(field, quick, layer_height=preview_layer_height(quick))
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


def color_preview_payload(design: relief.Design, color_plan, field, palette) -> dict:
    """The backlit color picture and the thickness map; a print lying flat has no foot to hide."""
    rendered = color.render_plan(design, color_plan, field, palette)
    return {
        "width": field.columns,
        "height": field.rows,
        "form": design.form,
        "arc_degrees": design.arc_degrees,
        "rgb": base64.b64encode(rendered.rgb).decode("ascii"),
        "thickness": base64.b64encode(_thickness_bytes(field, design, 0)).decode("ascii"),
    }


def color_stats(design: relief.Design, color_plan, field) -> dict:
    """The panel's numbers, with the color layers in use and the time the filament changes add."""
    shown = stats(design, field)
    used = sum(int(color_plan.counts[..., channel].max()) for channel in range(color.COLOR_CHANNELS))
    changes = used + 1 if used else 0
    shown.update({
        "color_layers_used": used,
        "filament_changes": changes,
        "minutes": round(shown["minutes"] + changes * MINUTES_PER_FILAMENT_CHANGE),
    })
    return shown


def stats(design: relief.Design, field) -> dict:
    """Printed size, and a material estimate from the thickness of every cell."""
    used = [vertex for vertex, flag in enumerate(field.used) if flag]
    xs = [field.xs[v] for v in used]
    ys = [field.ys[v] for v in used]
    volume = material_volume(design, field)
    black = optics.black_level(design.filament, design.thin, design.thick)
    grams = volume / CUBIC_MM_PER_CM3 * FILAMENT_DENSITY
    return {
        "width_mm": round(_printed_width(design, max(xs) - min(xs)), 1),
        "height_mm": round(max(ys) - min(ys), 1),
        "grams": round(grams, 1),
        "minutes": round(print_minutes(design, print_features(design, field, grams))),
        "contrast_ratio": round(1 / black, 1),
        "inside_mm": round(design.inside_diameter(), 1) if design.form == relief.CYLINDER else None,
        "base_ring": design.base_ring,
    }


def _variation(thickness, used, axis: int) -> float:
    """The summed thickness steps between neighboring samples along one axis, where both samples are plastic."""
    steps = np.abs(np.diff(thickness, axis=axis))
    both = np.logical_and(np.delete(used, 0, axis=axis), np.delete(used, -1, axis=axis))
    return float(steps[both].sum())


def print_features(design: relief.Design, field, grams: float) -> dict:
    """What the print time depends on, from a field's thickness; the names match PRINT_TIME_MODEL."""
    grid = (field.rows, field.columns)
    thickness = (np.asarray(field.front, dtype=float) + np.asarray(field.back, dtype=float)).reshape(grid)
    used = np.frombuffer(bytes(field.used), dtype=np.uint8).reshape(grid).astype(bool)
    along_rows = _variation(thickness, used, axis=1) * field.row_spacing
    along_columns = _variation(thickness, used, axis=0) * field.column_spacing
    return {
        "line": grams / design.layer_height,  # follows the length of line laid down
        "zigzag": along_rows / design.layer_height,
        "contours": (along_rows + along_columns) / design.layer_height,  # every layer's outline, summed
        "area": float(used.sum()) * field.column_spacing * field.row_spacing,
        "fixed": 1.0,
    }


def minutes_from_features(orientation: str, features: dict) -> float:
    return sum(coefficient * features[name] for name, coefficient in PRINT_TIME_MODEL[orientation].items())


def material_volume(design: relief.Design, field) -> float:
    """Cubic mm of plastic. A curved form bends the lattice around radius R: plastic reaching `inward` mm inside
    it and `outward` mm outside it fills (outward + inward) * (1 + (outward - inward) / 2R) per unit of lattice
    area, because the inner side is shorter around. Inward relief puts the thick side inside."""
    front = np.asarray(field.front, dtype=float)
    back = np.asarray(field.back, dtype=float)
    used = np.frombuffer(bytes(field.used), dtype=np.uint8).astype(bool)
    depth = front + back
    if design.form != relief.FLAT_PANEL:
        span = field.xs[field.index(field.columns - 1, 0)] - field.xs[0]
        radius = relief.arc_radius(design, span)
        inward, outward = (front, back) if design.relief_inside else (back, front)
        depth = depth * (1 + (outward - inward) / (2 * radius))
    return float(depth[used].sum()) * field.column_spacing * field.row_spacing


def print_minutes(design: relief.Design, features: dict) -> float:
    """A rough print time; see PRINT_TIME_MODEL."""
    return minutes_from_features(design.orientation, features)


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
