"""Backlit color lithophanes from cyan, magenta and yellow bands under a white relief.

The print lies flat. Its first layer is white, then three bands follow, one per color, each up to
`layers` layers deep; every color layer that a pixel does not use is white. The white relief stands
on top. The model is mirrored, so the smooth color side faces the viewer and the relief faces the light.

Light through a pixel is modeled channel by channel as exp(-k * t) for each color layer crossed and
exp(-k * t^s) for the white, normalized to an all-white pixel at the thinnest relief. The light values
are estimates until a color strip has been printed and measured.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import manifold3d
import numpy as np

from . import filament_values, keyring_outline, mesh, optics, preview, relief, shape
from .plate_file import Part
from . import image as imaging
from .field import Field

FIRST_LAYER_HEIGHT = 0.2  # mm of white the colors stand on; also the plate's first layer
COLOR_LAYER_HEIGHT = 0.08  # mm; the tab's pick in color mode, since ordinary PLA only lets light through thin layers
COLOR_EDGE_INSET = 0.4  # mm the colors keep from the picture's edge, so none shows on the side
DEFAULT_LAYERS, MIN_LAYERS, MAX_LAYERS = 3, 1, 5  # color layers per band
DEFAULT_PIXEL, MIN_PIXEL, MAX_PIXEL = 0.8, 0.4, 1.6  # mm across one color cell; two nozzle widths by default
RELIEF_LEVELS = 16  # relief steps each band combination is matched at
LUMINANCE_STEPS = 64  # relief steps the brightness of each sample is read from
MATCH_CHUNK = 4096  # cells compared with the whole table at once, to bound memory
MIN_ATTENUATION = 0.01  # per mm; a fit never lets a color pass more light than clear plastic
LIGHT_FLOOR = 1e-6  # keeps a black reading from taking the logarithm of zero
LUMINANCE_FLOOR = 1e-6
COLOR_CHANNELS = 3
FIRST_SLOT, LAST_SLOT = 1, 8  # the filament slots OrcaSlicer offers with four-slot units

CALIBRATION_REFERENCE_LAYERS = 3  # the strip square a measurement is taken from
STRIP_CELL = 10.0  # mm from one strip square to the next
STRIP_SQUARE = 9.0  # mm across a strip square
STRIP_MARGIN = 3.0  # mm of plain white around the squares
STRIP_STEPS = 7  # squares per row: 0 to 6 color layers
STRIP_TOP = 0.8  # mm of white over the deepest square
STRIP_NAME = "Color strip"

CHANNEL_NAMES = ("Cyan", "Magenta", "Yellow")
WHITE_NAME = "White"

CYAN = optics.Filament("Cyan", filament_values.CYAN_ATTENUATION_RGB)
MAGENTA = optics.Filament("Magenta", filament_values.MAGENTA_ATTENUATION_RGB)
YELLOW = optics.Filament("Yellow", filament_values.YELLOW_ATTENUATION_RGB)
JADE_WHITE = optics.Filament("Jade White", filament_values.ATTENUATION_RGB, filament_values.STRETCH)

# sRGB primaries to CIE XYZ with the D65 white, and that white
RGB_TO_XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
D65_WHITE = RGB_TO_XYZ.sum(axis=1)
LAB_EPSILON, LAB_KAPPA = 216 / 24389, 24389 / 27
HEX_COLOR = re.compile(r"^#?[0-9a-fA-F]{6}$")
BYTE = 255


@dataclass(frozen=True)
class Palette:
    """The white and the three colors, and the filament slot of each: white first."""

    white: optics.Filament
    colors: tuple
    slots: tuple = (1, 2, 3, 4)

    def __post_init__(self) -> None:
        if len(self.colors) != COLOR_CHANNELS or len(self.slots) != COLOR_CHANNELS + 1:
            raise ValueError("a palette has a white and three colors")
        if len(set(self.slots)) != len(self.slots):
            raise ValueError("each filament needs its own slot")
        if not all(FIRST_SLOT <= slot <= LAST_SLOT for slot in self.slots):
            raise ValueError(f"slots run from {FIRST_SLOT} to {LAST_SLOT}")


DEFAULT_PALETTE = Palette(JADE_WHITE, (CYAN, MAGENTA, YELLOW))


@dataclass(frozen=True)
class ColorSettings:
    layers: int = DEFAULT_LAYERS
    pixel: float = DEFAULT_PIXEL

    def validate(self) -> None:
        if not MIN_LAYERS <= self.layers <= MAX_LAYERS:
            raise ValueError(f"color layers must be between {MIN_LAYERS} and {MAX_LAYERS}")
        if not MIN_PIXEL <= self.pixel <= MAX_PIXEL:
            raise ValueError(f"the color pixel must be between {MIN_PIXEL:g} and {MAX_PIXEL:g} mm")


@dataclass(frozen=True)
class ColorPlan:
    """Band layers per color cell (row 0 at the top) and the white relief per art sample."""

    counts: np.ndarray  # (cell rows, cell columns, 3)
    relief: np.ndarray  # (rows, columns) in mm above the color zone
    columns: int
    rows: int
    layers: int
    layer_height: float


@dataclass(frozen=True)
class ColorPrint:
    design: relief.Design
    settings: ColorSettings
    palette: Palette
    plan: ColorPlan
    field: Field
    parts: list


# The layout and the light model


def check_design(design: relief.Design) -> None:
    if design.orientation != relief.FLAT_PRINT or design.form != relief.FLAT_PANEL:
        raise ValueError("color prints are flat panels lying on the plate")


def zone_height(layers: int, layer_height: float) -> float:
    """The first layer and the three color bands under the relief."""
    return FIRST_LAYER_HEIGHT + COLOR_CHANNELS * layers * layer_height


def combinations(layers: int) -> np.ndarray:
    """Every count of cyan, magenta and yellow layers, as rows."""
    steps = np.arange(layers + 1)
    return np.stack(np.meshgrid(steps, steps, steps, indexing="ij"), axis=-1).reshape(-1, COLOR_CHANNELS)


def _light(counts, relief_mm, palette: Palette, layers: int, layer_height: float, thin: float) -> np.ndarray:
    """Linear light per channel, 1 for an all-white pixel at the thinnest relief."""
    counts = np.asarray(counts, dtype=float)
    relief_mm = np.asarray(relief_mm, dtype=float)
    absorbing = np.array([filament.attenuation_rgb for filament in palette.colors])
    white_k, stretch = np.array(palette.white.attenuation_rgb), palette.white.stretch
    full_white = FIRST_LAYER_HEIGHT + COLOR_CHANNELS * layers * layer_height
    white = full_white - counts.sum(axis=-1) * layer_height + relief_mm
    reference = full_white + thin
    colored = counts @ absorbing * layer_height
    return np.exp(-colored - white_k * (white[..., None] ** stretch - reference**stretch))


def transmission(counts, relief_mm: float, palette: Palette, layers: int, layer_height: float, thin: float = 0.8) -> tuple:
    return tuple(float(value) for value in _light(counts, relief_mm, palette, layers, layer_height, thin))


def _luminance(light: np.ndarray) -> np.ndarray:
    return light @ np.array(optics.LUMA_WEIGHTS)


def _lab(light: np.ndarray) -> np.ndarray:
    xyz = (light @ RGB_TO_XYZ.T) / D65_WHITE
    curved = np.where(xyz > LAB_EPSILON, np.cbrt(xyz), (LAB_KAPPA * xyz + 16) / 116)
    return np.stack([116 * curved[..., 1] - 16, 500 * (curved[..., 0] - curved[..., 1]), 200 * (curved[..., 1] - curved[..., 2])], axis=-1)


# Matching


def _srgb_to_linear(values) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    low = values / optics.SRGB_LINEAR_SLOPE
    high = ((values + optics.SRGB_OFFSET) / (1 + optics.SRGB_OFFSET)) ** optics.SRGB_EXPONENT
    return np.where(values <= optics.SRGB_THRESHOLD, low, high)


def _linear_to_srgb(values) -> np.ndarray:
    values = np.clip(np.asarray(values, dtype=float), 0.0, 1.0)
    low = values * optics.SRGB_LINEAR_SLOPE
    high = (1 + optics.SRGB_OFFSET) * values ** (1 / optics.SRGB_EXPONENT) - optics.SRGB_OFFSET
    return np.where(values <= optics.SRGB_LINEAR_THRESHOLD, low, high)


def _prepared_luminance(design: relief.Design, image: imaging.RgbImage, columns: int, rows: int) -> np.ndarray:
    """The picture's brightness after the same tone preparation a white print gets."""
    values = imaging.cover_resample(image.gray(), columns, rows)
    if design.auto_tone:
        values = imaging.prepare_tone(values, columns, rows, design.pitch)
    if design.contrast != 1.0 or design.gamma != 1.0:
        values = imaging.apply_contrast_gamma(values, design.contrast, design.gamma)
    return _srgb_to_linear(np.clip(np.array(values).reshape(rows, columns), 0.0, 1.0))


def _target_light(design: relief.Design, image: imaging.RgbImage, palette: Palette, layers: int, columns: int, rows: int) -> np.ndarray:
    """The light each art sample should pass: the picture's hue at its prepared brightness, lifted to what prints.

    Only the brightness is lifted to the darkest the white relief reaches, so a deep color keeps its hue
    instead of fading to gray; a black pixel, having no hue, stays neutral.
    """
    channels = np.stack([_srgb_to_linear(np.array(imaging.cover_resample(image.channel(k), columns, rows)).reshape(rows, columns)) for k in range(COLOR_CHANNELS)], axis=-1)
    brightness = _luminance(channels)
    darkest = float(_luminance(_light(np.zeros(COLOR_CHANNELS), design.thick, palette, layers, design.layer_height, design.thin)))
    wanted = darkest + (1 - darkest) * _prepared_luminance(design, image, columns, rows)
    hue = np.where(brightness[..., None] > LUMINANCE_FLOOR, channels, 1.0)
    return np.clip(hue * (wanted / np.maximum(_luminance(hue), LUMINANCE_FLOOR))[..., None], 0.0, 1.0)


def _cell_grid(design: relief.Design, pixel: float) -> tuple:
    width_mm, height_mm = design.art_size()
    return max(1, round(height_mm / pixel)), max(1, round(width_mm / pixel))


def _sample_cells(columns: int, rows: int, cell_rows: int, cell_columns: int) -> tuple:
    """Which cell row and column each art sample falls in."""
    row_of = ((np.arange(rows) + 0.5) / rows * cell_rows).astype(int)
    column_of = ((np.arange(columns) + 0.5) / columns * cell_columns).astype(int)
    return row_of, column_of


def _cell_average(target: np.ndarray, row_of: np.ndarray, column_of: np.ndarray, cell_rows: int, cell_columns: int) -> np.ndarray:
    sums = np.zeros((cell_rows, cell_columns, COLOR_CHANNELS))
    counts = np.zeros((cell_rows, cell_columns, 1))
    rows_index, columns_index = np.meshgrid(row_of, column_of, indexing="ij")
    np.add.at(sums, (rows_index, columns_index), target)
    np.add.at(counts, (rows_index, columns_index), 1.0)
    return sums / np.maximum(counts, 1.0)


def _nearest_combination(wanted: np.ndarray, palette: Palette, layers: int, design: relief.Design) -> np.ndarray:
    """For each wanted light, the band combination whose look at some relief comes closest in Lab."""
    combos = combinations(layers)
    levels = np.linspace(design.thin, design.thick, RELIEF_LEVELS)
    table = _lab(_light(combos[:, None, :], levels[None, :], palette, layers, design.layer_height, design.thin)).reshape(-1, COLOR_CHANNELS)
    flat = _lab(wanted.reshape(-1, COLOR_CHANNELS))
    best = np.empty(len(flat), dtype=int)
    for start in range(0, len(flat), MATCH_CHUNK):
        chunk = flat[start:start + MATCH_CHUNK]
        distance = ((chunk[:, None, :] - table[None, :, :]) ** 2).sum(axis=-1)
        best[start:start + MATCH_CHUNK] = distance.argmin(axis=1) // RELIEF_LEVELS
    return combos[best].reshape(*wanted.shape[:-1], COLOR_CHANNELS)


def _relief_for(sample_counts: np.ndarray, wanted: np.ndarray, palette: Palette, layers: int, design: relief.Design) -> np.ndarray:
    """The relief at which each sample's band combination passes the wanted brightness."""
    levels = np.linspace(design.thin, design.thick, LUMINANCE_STEPS)
    flat_counts = sample_counts.reshape(-1, COLOR_CHANNELS)
    curves = _luminance(_light(flat_counts[:, None, :], levels[None, :], palette, layers, design.layer_height, design.thin))
    goal = _luminance(wanted).reshape(-1, 1)
    brighter = np.clip((curves > goal).sum(axis=1), 1, LUMINANCE_STEPS - 1)  # curves fall as the relief grows
    above, below = np.take_along_axis(curves, (brighter - 1)[:, None], 1)[:, 0], np.take_along_axis(curves, brighter[:, None], 1)[:, 0]
    share = np.clip((above - goal[:, 0]) / np.maximum(above - below, LUMINANCE_FLOOR), 0.0, 1.0)
    found = levels[brighter - 1] + share * (levels[1] - levels[0])
    return np.clip(found, design.thin, design.thick).reshape(sample_counts.shape[:-1])


def plan(design: relief.Design, image: imaging.RgbImage, palette: Palette, settings: ColorSettings) -> ColorPlan:
    """Picks the band layers for every color cell and the relief for every art sample."""
    check_design(design)
    settings.validate()
    width_mm, height_mm = design.art_size()
    columns, rows = max(2, round(width_mm / design.pitch)), max(2, round(height_mm / design.pitch))
    target = _target_light(design, image, palette, settings.layers, columns, rows)
    cell_rows, cell_columns = _cell_grid(design, settings.pixel)
    row_of, column_of = _sample_cells(columns, rows, cell_rows, cell_columns)
    counts = _nearest_combination(_cell_average(target, row_of, column_of, cell_rows, cell_columns), palette, settings.layers, design)
    sample_counts = counts[row_of][:, column_of]
    relief_mm = _relief_for(sample_counts, target, palette, settings.layers, design)
    return ColorPlan(counts, relief_mm, columns, rows, settings.layers, design.layer_height)


def build_field(design: relief.Design, color_plan: ColorPlan) -> Field:
    """The white relief standing on the color zone; the frame is raised by the same zone."""
    zone = zone_height(color_plan.layers, color_plan.layer_height)
    values = color_plan.relief.ravel().tolist()

    def raise_frame(field: Field) -> None:
        for vertex in range(len(field.front)):
            if field.used[vertex] and not field.art[vertex]:
                field.front[vertex] += zone

    return relief.build_from_thickness(
        design, lambda x, y: zone + relief.sample_art(values, color_plan.columns, color_plan.rows, design, x, y), raise_frame
    )


# The parts


def _to_manifold(built: mesh.Mesh) -> manifold3d.Manifold:
    return manifold3d.Manifold(mesh=manifold3d.Mesh(
        vert_properties=np.array(built.vertices, dtype=np.float32), tri_verts=np.array(built.triangles, dtype=np.uint32)
    ))


def _to_mesh(solid: manifold3d.Manifold) -> mesh.Mesh:
    out = solid.to_mesh()
    vertices = [tuple(float(value) for value in row) for row in np.asarray(out.vert_properties)[:, :3]]
    return mesh.Mesh(vertices, [tuple(int(index) for index in row) for row in np.asarray(out.tri_verts)])


def _rectangle(left: float, bottom: float, right: float, top: float) -> list:
    return [(left, bottom), (right, bottom), (right, top), (left, top)]


def _cell_rectangles(mask: np.ndarray, design: relief.Design) -> list:
    """One rectangle per run of marked cells along a row, in art coordinates."""
    width_mm, height_mm = design.art_size()
    cell_rows, cell_columns = mask.shape
    wide, high = width_mm / cell_columns, height_mm / cell_rows
    rectangles = []
    for row in range(cell_rows):
        top = height_mm / 2 - row * high
        column = 0
        while column < cell_columns:
            if not mask[row, column]:
                column += 1
                continue
            start = column
            while column < cell_columns and mask[row, column]:
                column += 1
            rectangles.append(_rectangle(-width_mm / 2 + start * wide, top - high, -width_mm / 2 + column * wide, top))
    return rectangles


def _color_region(design: relief.Design) -> manifold3d.CrossSection:
    """Where colors may go: the picture, kept back from its edge and from any keyring hole."""
    region = keyring_outline.section(shape.art_outline(design.shape, design.width, design.height))
    region = region.offset(-COLOR_EDGE_INSET, manifold3d.JoinType.Miter)
    domain = relief.build_domain(design)[0]
    for hole in domain.holes:
        cut = manifold3d.CrossSection([list(hole)], manifold3d.FillRule.NonZero).offset(COLOR_EDGE_INSET, manifold3d.JoinType.Miter)
        region = region - cut
    return region


def _band(mask: np.ndarray, region: manifold3d.CrossSection, design: relief.Design, bottom: float, lowest: float):
    rectangles = _cell_rectangles(mask, design)
    if not rectangles:
        return None
    cells = manifold3d.CrossSection(rectangles, manifold3d.FillRule.Positive)
    layer = (cells ^ region).translate((0.0, -lowest))
    if layer.is_empty():
        return None
    return manifold3d.Manifold.extrude(layer, design.layer_height).translate((0.0, 0.0, bottom))


def _color_solids(design: relief.Design, color_plan: ColorPlan, lowest: float) -> list:
    region = _color_region(design)
    solids = []
    for channel in range(COLOR_CHANNELS):
        layers = []
        for layer in range(color_plan.layers):
            bottom = FIRST_LAYER_HEIGHT + (channel * color_plan.layers + layer) * color_plan.layer_height
            band = _band(color_plan.counts[:, :, channel] > layer, region, design, bottom, lowest)
            if band is not None:
                layers.append(band)
        solids.append(manifold3d.Manifold.batch_boolean(layers, manifold3d.OpType.Add) if layers else None)
    return solids


def _named_parts(white: manifold3d.Manifold, colors: list, palette: Palette, names=CHANNEL_NAMES) -> list:
    """Mirrored parts, white first, leaving out any color with nothing to print."""
    parts = [Part(WHITE_NAME, _to_mesh(white.mirror((1.0, 0.0, 0.0))), palette.slots[0])]
    for name, solid, slot in zip(names, colors, palette.slots[1:]):
        if solid is not None and not solid.is_empty():
            parts.append(Part(name, _to_mesh(solid.mirror((1.0, 0.0, 0.0))), slot))
    return parts


def build(design: relief.Design, image: imaging.RgbImage, palette: Palette, settings: ColorSettings) -> ColorPrint:
    color_plan = plan(design, image, palette, settings)
    field = build_field(design, color_plan)
    whole = _to_manifold(mesh.build_mesh(field, design))
    lowest = min(field.ys[vertex] for vertex in range(len(field.ys)) if field.used[vertex])
    colors = [None if solid is None else solid ^ whole for solid in _color_solids(design, color_plan, lowest)]
    present = [solid for solid in colors if solid is not None]
    white = whole - manifold3d.Manifold.batch_boolean(present, manifold3d.OpType.Add) if present else whole
    return ColorPrint(design, settings, palette, color_plan, field, _named_parts(white, colors, palette))


# The preview


def _vertex_counts(design: relief.Design, color_plan: ColorPlan, field: Field) -> np.ndarray:
    counts = color_plan.counts
    width_mm, height_mm = design.art_size()
    cell_rows, cell_columns = counts.shape[:2]
    xs, ys = np.array(field.xs), np.array(field.ys)
    column = np.clip(((xs + width_mm / 2) / width_mm * cell_columns).astype(int), 0, cell_columns - 1)
    row = np.clip(((height_mm / 2 - ys) / height_mm * cell_rows).astype(int), 0, cell_rows - 1)
    shown = counts[row, column]
    return np.where(np.array(field.art, dtype=bool)[:, None], shown, 0)


def render(color_print: ColorPrint) -> preview.Preview:
    return render_plan(color_print.design, color_print.plan, color_print.field, color_print.palette)


def sketch(design: relief.Design, image: imaging.RgbImage, palette: Palette, settings: ColorSettings) -> tuple:
    """The plan and the field of a print without its parts, which are all a preview needs."""
    color_plan = plan(design, image, palette, settings)
    return color_plan, build_field(design, color_plan)


def render_plan(design: relief.Design, color_plan: ColorPlan, field: Field, palette: Palette) -> preview.Preview:
    """The backlit print as the viewer sees it, from the color side; row 0 is the top of the print."""
    zone = zone_height(color_plan.layers, color_plan.layer_height)
    thickness = preview.effective_thickness(field, design.layer_height)
    relief_mm = np.maximum(np.array(thickness) - zone, 0.0)
    light = _light(_vertex_counts(design, color_plan, field), relief_mm, palette, color_plan.layers, design.layer_height, design.thin)
    used = np.array(field.used, dtype=bool)
    light[~used] = 0.0
    seen = np.stack([preview.scattered(light[:, k].tolist(), relief_mm.tolist(), field, design) for k in range(COLOR_CHANNELS)], axis=-1)
    encoded = np.round(_linear_to_srgb(seen) * BYTE).astype(np.uint8)
    encoded[~used] = preview.BACKGROUND
    picture = encoded.reshape(field.rows, field.columns, COLOR_CHANNELS)[::-1]
    return preview.Preview(field.columns, field.rows, picture.tobytes())


# The color strip


def _strip_height(layer_height: float) -> float:
    return FIRST_LAYER_HEIGHT + (STRIP_STEPS - 1) * layer_height + STRIP_TOP


def strip_parts(palette: Palette, layer_height: float) -> list:
    """Three rows of squares, cyan, magenta and yellow from the top, 0 to 6 layers deep under white."""
    wide = STRIP_STEPS * STRIP_CELL + 2 * STRIP_MARGIN
    deep = COLOR_CHANNELS * STRIP_CELL + 2 * STRIP_MARGIN
    slab = manifold3d.Manifold.cube((wide, deep, _strip_height(layer_height))).translate((-wide / 2, -deep / 2, 0.0))
    inset = (STRIP_CELL - STRIP_SQUARE) / 2
    colors = []
    for channel in range(COLOR_CHANNELS):
        bottom_edge = deep / 2 - STRIP_MARGIN - (channel + 1) * STRIP_CELL + inset
        squares = [
            manifold3d.Manifold.cube((STRIP_SQUARE, STRIP_SQUARE, step * layer_height)).translate(
                (-wide / 2 + STRIP_MARGIN + step * STRIP_CELL + inset, bottom_edge, FIRST_LAYER_HEIGHT)
            )
            for step in range(1, STRIP_STEPS)
        ]
        colors.append(manifold3d.Manifold.batch_boolean(squares, manifold3d.OpType.Add))
    white = slab - manifold3d.Manifold.batch_boolean(colors, manifold3d.OpType.Add)
    return _named_parts(white, colors, palette)


def strip_light(palette: Palette, channel, layers: int, layer_height: float) -> tuple:
    """Linear light through one strip square: `layers` of a color (None for plain white) under white."""
    total = _strip_height(layer_height)
    white = palette.white
    color_depth = 0 if channel is None else layers * layer_height
    passed = []
    for k in range(COLOR_CHANNELS):
        absorbed = white.attenuation_rgb[k] * (total - color_depth) ** white.stretch
        if channel is not None:
            absorbed += palette.colors[channel].attenuation_rgb[k] * color_depth
        passed.append(float(np.exp(-absorbed)))
    return tuple(passed)


def _hex_light(value: str) -> np.ndarray:
    if not isinstance(value, str) or not HEX_COLOR.match(value.strip()):
        raise ValueError(f"{value!r} is not a color like #a1b2c3")
    digits = value.strip().lstrip("#")
    encoded = np.array([int(digits[k:k + 2], 16) / BYTE for k in range(0, 6, 2)])
    return np.maximum(_srgb_to_linear(encoded), LIGHT_FLOOR)


def fit_strip(white_hex: str, sample_hexes: list, palette: Palette, layer_height: float) -> Palette:
    """Light values for the three colors from photos of the white square and each color's 3-layer square."""
    white_light = _hex_light(white_hex)
    samples = [_hex_light(value) for value in sample_hexes]
    if len(samples) != COLOR_CHANNELS:
        raise ValueError("give one color reading for each of cyan, magenta and yellow")
    total = _strip_height(layer_height)
    depth = CALIBRATION_REFERENCE_LAYERS * layer_height
    white_k, stretch = np.array(palette.white.attenuation_rgb), palette.white.stretch
    white_change = white_k * ((total - depth) ** stretch - total**stretch)
    fitted = []
    for filament, sample in zip(palette.colors, samples):
        attenuation = (-np.log(sample / white_light) - white_change) / depth
        fitted.append(optics.Filament(filament.name, tuple(float(max(value, MIN_ATTENUATION)) for value in attenuation)))
    return Palette(palette.white, tuple(fitted), palette.slots)
