"""The printed calibration strip, and fitting a filament to a photo of it lit from behind.

The strip is a row of known thicknesses. The fit needs only the relative brightness of those
patches, so neither the light's power nor the camera's exposure has to be known.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import optics, relief, shape
from .field import Field

CLIP_HIGH, CLIP_LOW = 250.0, 8.0  # 8-bit values at which a camera has stopped measuring
MINIMUM_PATCHES = 3
MINIMUM_PATCHES_FOR_STRETCH = 5  # fewer points cannot tell a curve from a noisy line
STRETCH_STEPS = tuple(k / 100 for k in range(60, 131, 5))
GLYPH_COLUMNS, GLYPH_ROWS = 3, 5
GLYPHS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
}


@dataclass(frozen=True)
class Fit:
    attenuation: float
    stretch: float
    r_squared: float
    used: int


def _usable_points(patches: list, dark_value) -> list:
    dark = optics.srgb_to_linear(dark_value / 255) if dark_value is not None else 0.0
    points = []
    for thickness, value in patches:
        linear = optics.srgb_to_linear(value / 255) - dark
        if CLIP_LOW < value < CLIP_HIGH and linear > 0:
            points.append((thickness, math.log(linear)))
    return points


def _line_fit(points: list, stretch: float) -> tuple:
    """Fits log(light) against thickness^stretch; returns the slope's size and R squared."""
    xs = [thickness**stretch for thickness, _ in points]
    ys = [value for _, value in points]
    mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
    spread_x = sum((x - mean_x) ** 2 for x in xs)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / spread_x
    residual = sum((y - (mean_y + slope * (x - mean_x))) ** 2 for x, y in zip(xs, ys))
    total = sum((y - mean_y) ** 2 for y in ys)
    return -slope, 1.0 - residual / total if total else 0.0


def _fit_points(points: list, stretches: tuple) -> Fit:
    if len(points) < MINIMUM_PATCHES:
        raise ValueError(f"need at least {MINIMUM_PATCHES} usable patches, found {len(points)}")
    candidates = stretches if len(points) >= MINIMUM_PATCHES_FOR_STRETCH else (1.0,)
    best = None
    for stretch in candidates:
        attenuation, r_squared = _line_fit(points, stretch)
        if attenuation > 0 and (best is None or r_squared > best.r_squared):
            best = Fit(attenuation, stretch, r_squared, len(points))
    if best is None:
        raise ValueError("brightness does not fall with thickness: check the photo")
    return best


def fit_attenuation(patches: list, dark_value=None) -> Fit:
    """`patches` is (thickness mm, 8-bit camera value); `dark_value` is the camera's black level."""
    return _fit_points(_usable_points(patches, dark_value), STRETCH_STEPS)


def filament_from_patches(name: str, patches: list, dark_value=None) -> optics.Filament:
    """Fits green for the curve's shape, then each channel with that shape, for the print's tint."""
    channel_points = [_usable_points([(t, rgb[channel]) for t, rgb in patches], dark_value) for channel in range(3)]
    stretch = _fit_points(channel_points[1], STRETCH_STEPS).stretch
    attenuation = tuple(_fit_points(points, (stretch,)).attenuation for points in channel_points)
    return optics.Filament(name, attenuation, stretch)


@dataclass(frozen=True)
class StripDesign:
    thicknesses: tuple = (0.8, 1.1, 1.4, 1.7, 2.0, 2.4, 2.8, 3.2)
    step_width: float = 8.0
    step_height: float = 12.0
    frame: float = 7.0  # wide enough for the printed labels
    digit_cell: float = 1.0  # mm; one stroke of a glyph must be at least two nozzle lines wide
    digit_thickness: float = 2.4  # a cut this shallow keeps its edges printable when upright
    layer_height: float = 0.12

    def as_design(self) -> relief.Design:
        return relief.Design(
            shape=shape.RECTANGLE,
            width=self.step_width * len(self.thicknesses),
            height=self.step_height,
            frame=self.frame,
            thin=min(self.thicknesses),
            thick=max(self.thicknesses),
            layer_height=self.layer_height,
            auto_tone=False,
        )


def _digit_cells(text: str, cell: float) -> list:
    """Glyph cells as (left, bottom) offsets from the text's lower left corner."""
    found = []
    for index, digit in enumerate(text):
        for row, line in enumerate(GLYPHS[digit]):
            for column, mark in enumerate(line):
                if mark == "1":
                    found.append((index * (GLYPH_COLUMNS + 1) * cell + column * cell, (GLYPH_ROWS - 1 - row) * cell))
    return found


def _label_bands(design: StripDesign) -> list:
    """One (center x, text) per step: thickness in tenths of a millimeter."""
    width = design.step_width * len(design.thicknesses)
    return [(-width / 2 + (k + 0.5) * design.step_width, str(round(t * 10))) for k, t in enumerate(design.thicknesses)]


def _cut_labels(field: Field, design: StripDesign, panel: relief.Design) -> None:
    baseline = panel.height / 2 + (design.frame - GLYPH_ROWS * design.digit_cell) / 2
    cuts = []
    for center, text in _label_bands(design):
        text_width = (len(text) * GLYPH_COLUMNS + len(text) - 1) * design.digit_cell
        left = center - text_width / 2
        cuts.extend((left + dx, baseline + dy) for dx, dy in _digit_cells(text, design.digit_cell))
    for vertex in range(len(field.front)):
        if field.used[vertex] and not field.art[vertex] and not field.foot[vertex]:
            x, y = field.xs[vertex], field.ys[vertex]
            if any(cx <= x <= cx + design.digit_cell and cy <= y <= cy + design.digit_cell for cx, cy in cuts):
                field.front[vertex] = design.digit_thickness


def build_strip_field(design: StripDesign) -> Field:
    panel = design.as_design()
    width = design.step_width * len(design.thicknesses)

    def thickness_at(x: float, _y: float) -> float:
        step = min(int((x + width / 2) / design.step_width), len(design.thicknesses) - 1)
        return design.thicknesses[step]

    return relief.build_from_thickness(panel, thickness_at, label=lambda field: _cut_labels(field, design, panel))
