"""How much backlight a printed thickness of filament passes.

Transmission is modeled as T(t) = exp(-k * t^s). With s = 1 this is Beer-Lambert. A published
measurement of printed plastics reports that multiple scattering rules out a plain exponential,
so a calibration print may fit s below 1. Everything visible is relative to the thinnest area,
because the brightness of the light source is unknown.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import filament_values

LUMA_WEIGHTS = (0.2126, 0.7152, 0.0722)  # Rec. 709, the primaries sRGB uses
SRGB_THRESHOLD = 0.04045
SRGB_LINEAR_SLOPE = 12.92
SRGB_LINEAR_THRESHOLD = SRGB_THRESHOLD / SRGB_LINEAR_SLOPE
SRGB_OFFSET = 0.055
SRGB_EXPONENT = 2.4


@dataclass(frozen=True)
class Filament:
    """Attenuation per millimeter for red, green and blue, and the stretch of the curve."""

    name: str
    attenuation_rgb: tuple
    stretch: float = 1.0

    def __post_init__(self) -> None:
        if any(value <= 0 for value in self.attenuation_rgb) or self.stretch <= 0:
            raise ValueError("attenuation and stretch must be positive")

    @property
    def attenuation(self) -> float:
        return sum(weight * value for weight, value in zip(LUMA_WEIGHTS, self.attenuation_rgb))


WHITE_PLA = Filament(filament_values.FILAMENT_NAME, filament_values.ATTENUATION_RGB, filament_values.STRETCH)


def srgb_to_linear(value: float) -> float:
    if value <= SRGB_THRESHOLD:
        return value / SRGB_LINEAR_SLOPE
    return ((value + SRGB_OFFSET) / (1 + SRGB_OFFSET)) ** SRGB_EXPONENT


def linear_to_srgb(value: float) -> float:
    if value <= SRGB_LINEAR_THRESHOLD:
        return value * SRGB_LINEAR_SLOPE
    return (1 + SRGB_OFFSET) * value ** (1 / SRGB_EXPONENT) - SRGB_OFFSET


def transmission(thickness: float, attenuation: float, stretch: float = 1.0) -> float:
    return math.exp(-attenuation * thickness**stretch)


def relative_luminance(thickness: float, filament: Filament, thin: float) -> float:
    """Light through this thickness, as a share of the light through the thinnest area."""
    return transmission(thickness, filament.attenuation, filament.stretch) / transmission(thin, filament.attenuation, filament.stretch)


def black_level(filament: Filament, thin: float, thick: float) -> float:
    """The darkest tone the print can show, as a share of its brightest."""
    return relative_luminance(thick, filament, thin)


def thickness_for_luminance(luminance: float, filament: Filament, thin: float, thick: float) -> float:
    """The thickness that shows this linear luminance, with black mapped to the print's darkest tone."""
    black = black_level(filament, thin, thick)
    shown = black + (1 - black) * luminance
    depth = filament.attenuation * thin**filament.stretch - math.log(shown)
    return min(max((depth / filament.attenuation) ** (1 / filament.stretch), thin), thick)
