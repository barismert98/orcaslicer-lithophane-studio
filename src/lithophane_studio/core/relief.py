"""From a picture to the thickness of every lattice vertex."""
from __future__ import annotations

import math
from dataclasses import dataclass, field as dataclass_field

from . import image as imaging
from . import optics, shape
from .field import Domain, Field, make_field, rectangle

FLAT_PANEL, CURVED, CYLINDER = "flat", "curved", "cylinder"
UPRIGHT, FLAT_PRINT = "upright", "lying"
PHYSICAL, LINEAR_THICKNESS = "physical", "linear"

MIN_PITCH = 0.2  # mm: half of a 0.4 mm nozzle, the finest detail its line can draw
MIN_THIN = 0.6  # mm: below this a 0.4 mm nozzle cannot lay two lines, and light leaks through gaps
MIN_ARC, MAX_ARC = 20.0, 330.0  # degrees
TONE_TABLE_SIZE = 4096  # thickness lookups per tone; finer than an 8-bit picture can tell apart
FRAME_EXTRA = 0.4  # mm the frame stands above the darkest tone, so the picture has a visible edge
RING_HEIGHT = 3.0  # mm of the lamp's base ring, standing on the plate inside the bottom of the frame
MIN_RING_LEDGE = 3.0  # mm of ledge a light rests on, each side of the opening
MIN_RING_OPENING = 10.0  # mm; narrower leaves no way to reach a light's switch from below
HANGER_TAB_RADIUS = 6.5  # mm of the loop around the hole
HANGER_HOLE_RADIUS = 2.5  # mm: a ribbon or a keyring fits, and a printed arch this small holds its shape
HANGER_OFFSET = 3.5  # mm from the top of the frame to the center of the hole
HANGER_EXTRA_HEIGHT = HANGER_OFFSET + HANGER_TAB_RADIUS
HANGER_SEGMENTS = 48
ROUND_BOTTOM_CONTACT = 3.0  # mm a round panel sinks into its foot, so it has a real join
FLAT_BOTTOM_SHAPES = (shape.SQUARE, shape.RECTANGLE, shape.ROUNDED_RECTANGLE, shape.HEXAGON)


@dataclass(frozen=True)
class Design:
    shape: str = shape.SQUARE
    width: float = 100.0
    height: float = 100.0
    frame: float = 4.0  # mm of opaque border around the art
    form: str = FLAT_PANEL
    arc_degrees: float = 120.0
    orientation: str = UPRIGHT
    pitch: float = 0.25  # mm between thickness samples
    thin: float = 0.8  # mm at the brightest tone
    thick: float = 3.2  # mm at the darkest tone
    frame_thickness: float = 3.6
    foot_depth: float = 16.0  # mm front to back: what keeps a tall thin panel on the plate
    foot_height: float = 3.0
    layer_height: float = 0.12
    line_width: float = 0.42
    # how far each millimeter of height may lean out toward the viewer before a layer droops
    max_overhang_slope: float = 1.5
    relief_inside: bool = False  # the relief faces away from the viewer, leaving a smooth outer face
    base_ring: bool = False  # a cylinder's ledge for a small light; also its wide first layer
    ring_opening: float = 32.0  # mm across the hole in the ring
    hanger: bool = False
    auto_tone: bool = True
    contrast: float = 1.0
    gamma: float = 1.0
    filament: optics.Filament = dataclass_field(default=optics.WHITE_PLA)

    def validate(self) -> None:
        if self.pitch < MIN_PITCH:
            raise ValueError(f"pitch must be at least {MIN_PITCH} mm for a 0.4 mm nozzle")
        if self.thin < MIN_THIN:
            raise ValueError(f"thin side must be at least {MIN_THIN} mm")
        if self.thick <= self.thin:
            raise ValueError("thick side must be thicker than the thin side")
        if self.frame_thickness < self.thick:
            raise ValueError("frame must be at least as thick as the darkest tone")
        if self.form == CURVED and not MIN_ARC <= self.arc_degrees <= MAX_ARC:
            raise ValueError(f"arc must be between {MIN_ARC} and {MAX_ARC} degrees")
        if self.form == CYLINDER and self.shape != shape.RECTANGLE:
            raise ValueError("a cylinder must use the rectangle shape")
        if self.relief_inside and self.orientation == FLAT_PRINT:
            raise ValueError("a panel printed lying flat keeps its relief on top")
        if self.base_ring:
            self._validate_ring()

    def _validate_ring(self) -> None:
        if self.frame < RING_HEIGHT:
            raise ValueError(f"The base ring needs a frame of at least {RING_HEIGHT:g} mm")
        largest = self.inside_diameter() - 2 * MIN_RING_LEDGE
        if not MIN_RING_OPENING <= self.ring_opening <= largest:
            raise ValueError(f"The light opening must be between {MIN_RING_OPENING:g} and {largest:.0f} mm for this lamp")

    def inside_diameter(self) -> float:
        """Clear width inside a cylinder, past the relief when the relief faces in."""
        return self.width / math.pi - (2 * self.thick if self.relief_inside else 0.0)

    @property
    def has_foot(self) -> bool:
        return self.orientation == UPRIGHT and self.form != CYLINDER

    def art_size(self) -> tuple:
        return shape.art_size(self.shape, self.width, self.height)


def _foot_outline(design: Design, base: shape.Outline):
    """A bar under the panel, sunk into a round shape so the join is more than a point."""
    bottom = min(y for _, y in base.points)
    half = base.width / 2
    sink = 0.0 if design.shape in FLAT_BOTTOM_SHAPES else max(design.frame, ROUND_BOTTOM_CONTACT)
    top = bottom + sink
    return rectangle(-half, half, top - design.foot_height, top), top


def hanger_center(design: Design) -> float:
    """Height of the hole's center, in the art's coordinates."""
    base = shape.base_outline(design.shape, design.width, design.height, design.frame)
    return max(y for _, y in base.points) + HANGER_OFFSET


def _circle(center_y: float, radius: float) -> shape.Outline:
    steps = [2 * math.pi * k / HANGER_SEGMENTS for k in range(HANGER_SEGMENTS)]
    return shape.Outline([(radius * math.cos(angle), center_y + radius * math.sin(angle)) for angle in steps])


def build_domain(design: Design) -> tuple:
    """The print's silhouette, the art outline, and the height of the foot's top (or None)."""
    art = shape.art_outline(design.shape, design.width, design.height)
    if design.form == CYLINDER:
        half_x, half_y = design.width / 2, design.height / 2 + design.frame
        return Domain([rectangle(-half_x, half_x, -half_y, half_y)]), art, None
    base = shape.base_outline(design.shape, design.width, design.height, design.frame)
    outlines, holes = [base], ()
    if design.hanger:
        center_y = hanger_center(design)
        outlines.append(_circle(center_y, HANGER_TAB_RADIUS))
        holes = ((0.0, center_y, HANGER_HOLE_RADIUS),)
    if not design.has_foot:
        return Domain(outlines, holes), art, None
    foot, foot_top = _foot_outline(design, base)
    return Domain(outlines + [foot], holes), art, foot_top


def art_pixels(design: Design, image: imaging.GrayImage) -> tuple:
    """The picture cropped to the art's proportions, one sample per pitch."""
    width_mm, height_mm = design.art_size()
    columns, rows = max(2, round(width_mm / design.pitch)), max(2, round(height_mm / design.pitch))
    return imaging.cover_resample(image, columns, rows), columns, rows


def sample_art(values: list, columns: int, rows: int, design: Design, x: float, y: float) -> float:
    """Bilinear lookup at art position (x, y); y runs up while the picture's rows run down."""
    width_mm, height_mm = design.art_size()
    u = min(max((x + width_mm / 2) / width_mm * columns - 0.5, 0.0), columns - 1.000001)
    v = min(max((height_mm / 2 - y) / height_mm * rows - 0.5, 0.0), rows - 1.000001)
    column, row = int(u), int(v)
    fx, fy = u - column, v - row
    at = row * columns + column
    top = values[at] * (1 - fx) + values[at + 1] * fx
    bottom = values[at + columns] * (1 - fx) + values[at + columns + 1] * fx
    return top * (1 - fy) + bottom * fy


def _tone_table(design: Design, tone_map: str) -> list:
    table = []
    for k in range(TONE_TABLE_SIZE + 1):
        tone = k / TONE_TABLE_SIZE
        if tone_map == LINEAR_THICKNESS:
            table.append(design.thick - (design.thick - design.thin) * tone)
        else:
            table.append(optics.thickness_for_luminance(optics.srgb_to_linear(tone), design.filament, design.thin, design.thick))
    return table


def thickness_pixels(design: Design, image: imaging.GrayImage, tone_map: str) -> tuple:
    values, columns, rows = art_pixels(design, image)
    if design.auto_tone:
        values = imaging.prepare_tone(values, columns, rows, design.pitch)
    if design.contrast != 1.0 or design.gamma != 1.0:
        values = imaging.apply_contrast_gamma(values, design.contrast, design.gamma)
    table = _tone_table(design, tone_map)
    return [table[round(value * TONE_TABLE_SIZE)] for value in values], columns, rows


def fill_foot(field: Field, design: Design, foot_top) -> None:
    if foot_top is None:
        return
    half_depth = design.foot_depth / 2
    for row in range(field.rows):
        for column in range(field.columns):
            vertex = field.index(column, row)
            if field.used[vertex] and field.ys[vertex] <= foot_top + 1e-6:
                field.foot[vertex], field.front[vertex], field.back[vertex] = 1, half_depth, half_depth


def fill_base_ring(field: Field, design: Design) -> None:
    """Thickens the bottom of a cylinder inward, leaving a round opening under the light."""
    if not design.base_ring:
        return
    span = field.xs[field.index(field.columns - 1, 0)] - field.xs[0]
    ledge = arc_radius(design, span) - design.ring_opening / 2
    top = min(field.ys) + RING_HEIGHT
    inward = field.front if design.relief_inside else field.back
    for vertex in range(len(field.ys)):
        if field.used[vertex] and field.ys[vertex] <= top + 1e-6:
            inward[vertex] = ledge


def limit_overhang(field: Field, design: Design) -> None:
    """Keeps each row from sticking out further than a layer can bridge.

    Half of the correction thins the protruding row and half thickens the row under it, so
    neither side of a hard edge absorbs all of the softening.
    """
    max_rise = design.max_overhang_slope * field.row_spacing
    columns = field.columns
    for column in range(columns):
        spans = _vertical_panel_spans(field, column)
        for low, high in spans:
            count = high - low + 1
            at = [low * columns + column + k * columns for k in range(count)]
            original = [field.front[v] for v in at]
            lowered, raised = list(original), list(original)
            for k in range(1, count):
                lowered[k] = min(lowered[k], lowered[k - 1] + max_rise)
            for k in range(count - 2, -1, -1):
                raised[k] = max(raised[k], raised[k + 1] - max_rise)
            for k, vertex in enumerate(at):
                field.front[vertex] = (lowered[k] + raised[k]) / 2


def _vertical_panel_spans(field: Field, column: int) -> list:
    spans, start = [], None
    for row in range(field.rows):
        vertex = field.index(column, row)
        inside = field.used[vertex] and not field.foot[vertex]
        if inside and start is None:
            start = row
        elif not inside and start is not None:
            spans.append((start, row - 1))
            start = None
    if start is not None:
        spans.append((start, field.rows - 1))
    return spans


def build_from_thickness(design: Design, thickness_at, label=None) -> Field:
    """Builds the field with `thickness_at(x, y)` for art points; `label` may recut the frame afterward."""
    design.validate()
    domain, art, foot_top = build_domain(design)
    field = make_field(domain, design.pitch, wraps=design.form == CYLINDER)
    half_height = design.height / 2 if design.form == CYLINDER else None
    for vertex in range(len(field.front)):
        if not field.used[vertex]:
            continue
        x, y = field.xs[vertex], field.ys[vertex]
        inside = abs(y) <= half_height if half_height is not None else art.contains(x, y)
        if inside:
            field.art[vertex] = 1
            field.front[vertex] = thickness_at(x, y)
        else:
            field.front[vertex] = design.frame_thickness
    fill_foot(field, design, foot_top)
    fill_base_ring(field, design)
    if label is not None:
        label(field)
    if design.orientation == UPRIGHT:
        limit_overhang(field, design)
    return field


def build_field(design: Design, image: imaging.GrayImage, tone_map: str = PHYSICAL) -> Field:
    pixels, columns, rows = thickness_pixels(design, image, tone_map)
    field = build_from_thickness(design, lambda x, y: sample_art(pixels, columns, rows, design, x, y))
    if design.form == CYLINDER:
        _blend_seam(field)
    return field


def _blend_seam(field: Field) -> None:
    """The first and last columns are one physical line on a cylinder, so they must agree."""
    last = field.columns - 1
    for row in range(field.rows):
        first_vertex, last_vertex = field.index(0, row), field.index(last, row)
        shared = (field.front[first_vertex] + field.front[last_vertex]) / 2
        field.front[first_vertex] = field.front[last_vertex] = shared


def arc_radius(design: Design, span: float) -> float:
    """Radius that bends `span` mm of lattice into the design's arc."""
    return span / (2 * math.pi) if design.form == CYLINDER else span / math.radians(design.arc_degrees)
