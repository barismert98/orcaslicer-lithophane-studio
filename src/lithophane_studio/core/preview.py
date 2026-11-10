"""What the print is expected to look like with a light behind it.

Light passes through the thickness the optics module gives and spreads sideways on the way,
by the amounts in filament_values.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import image as imaging
from . import optics, relief
from .field import Field
from .filament_values import SCATTER_BASE_MM, SCATTER_PER_MM

BACKGROUND = 18  # what is drawn outside the print
BYTE = 255


@dataclass(frozen=True)
class Preview:
    width: int
    height: int
    rgb: bytes


def effective_thickness(field: Field, layer_height=None) -> list:
    """Thickness at each vertex; a print lying flat can only be whole layers thick."""
    total = [front + back for front, back in zip(field.front, field.back)]
    if layer_height:
        return [round(value / layer_height) * layer_height for value in total]
    return total


def _scattered(transmitted: list, thickness: list, field: Field, design: relief.Design) -> list:
    """Blends a light and a heavy blur by thickness: thick plastic spreads light further."""
    spacing = (field.column_spacing + field.row_spacing) / 2
    near = imaging.gaussian_blur(transmitted, field.columns, field.rows, (SCATTER_BASE_MM + SCATTER_PER_MM * design.thin) / spacing)
    far = imaging.gaussian_blur(transmitted, field.columns, field.rows, (SCATTER_BASE_MM + SCATTER_PER_MM * design.thick) / spacing)
    span = design.thick - design.thin
    blended = []
    for value_near, value_far, value in zip(near, far, thickness):
        share = min(max((value - design.thin) / span, 0.0), 1.0)
        blended.append(value_near * (1 - share) + value_far * share)
    return blended


def render(field: Field, design: relief.Design, scatter: bool = True, layer_height=None) -> Preview:
    """The backlit print, as sRGB; row 0 of the picture is the top of the print."""
    filament = design.filament
    k, stretch = filament.attenuation, filament.stretch
    thickness = effective_thickness(field, layer_height)
    transmitted = [math.exp(-k * value**stretch) if used else 0.0 for value, used in zip(thickness, field.used)]
    seen = _scattered(transmitted, thickness, field, design) if scatter else transmitted
    white = math.exp(-k * design.thin**stretch)
    offsets = [channel - k for channel in filament.attenuation_rgb]
    neutral = [math.exp(offset * design.thin**stretch) for offset in offsets]
    rgb = bytearray(BACKGROUND.to_bytes(1, "little") * (3 * field.columns * field.rows))
    for row in range(field.rows):
        target = (field.rows - 1 - row) * field.columns * 3
        for column in range(field.columns):
            vertex = row * field.columns + column
            if field.used[vertex]:
                value = max(seen[vertex], 1e-12)
                depth = -math.log(value) / k  # the thickness^stretch this much light has crossed
                base = value / white
                for channel in range(3):
                    linear = min(base * math.exp(-offsets[channel] * depth) * neutral[channel], 1.0)
                    rgb[target + 3 * column + channel] = round(optics.linear_to_srgb(linear) * BYTE)
    return Preview(field.columns, field.rows, bytes(rgb))


def rendered_luminance(result: Preview, column: int, row: int) -> float:
    start = (row * result.width + column) * 3
    linear = (optics.srgb_to_linear(channel / BYTE) for channel in result.rgb[start:start + 3])
    return sum(weight * value for weight, value in zip(optics.LUMA_WEIGHTS, linear))


def tone_error(result: Preview, field: Field, image: imaging.GrayImage, design: relief.Design) -> float:
    """RMS difference (0-255) from the best tones this print can show.

    The target is the source with its black lifted to the print's darkest tone, so a print whose
    thickness range cannot reach black is not punished for what no mapping could do.
    """
    values, columns, rows = relief.art_pixels(design, image)
    black = optics.black_level(design.filament, design.thin, design.thick)
    total, count = 0.0, 0
    for vertex, in_art in enumerate(field.art):
        if not in_art:
            continue
        tone = relief.sample_art(values, columns, rows, design, field.xs[vertex], field.ys[vertex])
        wanted = optics.linear_to_srgb(black + (1 - black) * optics.srgb_to_linear(tone))
        row, column = divmod(vertex, field.columns)
        shown = optics.linear_to_srgb(min(rendered_luminance(result, column, field.rows - 1 - row), 1.0))
        total += ((shown - wanted) * BYTE) ** 2
        count += 1
    return math.sqrt(total / count)
