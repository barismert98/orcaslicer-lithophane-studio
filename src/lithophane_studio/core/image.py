"""Grayscale pictures and the automatic tone preparation, in plain Python.

Tones here are sRGB-encoded values from 0 to 1 in a flat list, row by row from the top of the picture.
"""
from __future__ import annotations

import base64
import math
from dataclasses import dataclass
from itertools import accumulate

from . import optics

PERCENTILE_LOW, PERCENTILE_HIGH = 0.005, 0.995  # ignore specular glints and stray black pixels
MINIMUM_TONE_SPAN = 0.02  # a nearly flat picture has no range worth stretching
LOCAL_CONTRAST_AMOUNT = 0.35
LOCAL_CONTRAST_RADIUS = 0.06  # of the picture's longer side: wide enough to lift shapes, not to halo edges
DETAIL_AMOUNT = 0.6  # compensates for the sideways spread of light inside the plastic
DETAIL_SIGMA_MM = 0.5
BOX_PASSES = 3  # three box blurs are close to a Gaussian
GAUSSIAN_MIN_BOX_SIGMA = 0.82  # below this a box of radius 1 is already too wide


@dataclass(frozen=True)
class GrayImage:
    width: int
    height: int
    data: bytes

    def __post_init__(self) -> None:
        if len(self.data) != self.width * self.height:
            raise ValueError("image data does not match its size")

    @classmethod
    def from_base64(cls, width: int, height: int, data: str) -> "GrayImage":
        return cls(int(width), int(height), base64.b64decode(data))


RGB_CHANNELS = 3
BYTE = 255


@dataclass(frozen=True)
class RgbImage:
    """A color picture as 8-bit sRGB, red, green and blue per pixel, row by row from the top."""

    width: int
    height: int
    data: bytes

    def __post_init__(self) -> None:
        if len(self.data) != RGB_CHANNELS * self.width * self.height:
            raise ValueError("image data does not match its size")

    @classmethod
    def from_base64(cls, width: int, height: int, data: str) -> "RgbImage":
        return cls(int(width), int(height), base64.b64decode(data))

    def channel(self, index: int) -> GrayImage:
        return GrayImage(self.width, self.height, self.data[index::RGB_CHANNELS])

    def gray(self) -> GrayImage:
        """The picture's brightness: the luminance of its linear light, encoded back to sRGB."""
        table = [optics.srgb_to_linear(value / BYTE) for value in range(BYTE + 1)]
        red, green, blue = self.data[0::RGB_CHANNELS], self.data[1::RGB_CHANNELS], self.data[2::RGB_CHANNELS]
        weights = optics.LUMA_WEIGHTS
        gray = bytes(
            round(optics.linear_to_srgb(min(1.0, weights[0] * table[r] + weights[1] * table[g] + weights[2] * table[b])) * BYTE)
            for r, g, b in zip(red, green, blue)
        )
        return GrayImage(self.width, self.height, gray)


def _center_crop_box(image: GrayImage, aspect: float) -> tuple:
    if image.width / image.height > aspect:
        wide = image.height * aspect
        return (image.width - wide) / 2, 0.0, wide, float(image.height)
    high = image.width / aspect
    return 0.0, (image.height - high) / 2, float(image.width), high


def cover_resample(image: GrayImage, width: int, height: int) -> list:
    """The picture's largest centered crop with the target's proportions, scaled to the target."""
    left, top, wide, high = _center_crop_box(image, width / height)
    if wide >= width and high >= height:
        return _area_average(image, left, top, wide, high, width, height)
    return _bilinear(image, left, top, wide, high, width, height)


def _area_average(image: GrayImage, left: float, top: float, wide: float, high: float, width: int, height: int) -> list:
    columns = image.width
    table = [0] * (columns + 1)
    tables = [table]
    for row in range(image.height):
        sums = list(accumulate(image.data[row * columns:(row + 1) * columns], initial=0))
        table = [above + here for above, here in zip(table, sums)]
        tables.append(table)
    result = []
    x_edges = [_clamped_index(left + wide * i / width, columns) for i in range(width + 1)]
    y_edges = [_clamped_index(top + high * j / height, image.height) for j in range(height + 1)]
    for j in range(height):
        lower, upper = y_edges[j], max(y_edges[j + 1], y_edges[j] + 1)
        low_row, high_row = tables[lower], tables[upper]
        for i in range(width):
            start, stop = x_edges[i], max(x_edges[i + 1], x_edges[i] + 1)
            total = high_row[stop] - low_row[stop] - high_row[start] + low_row[start]
            result.append(total / ((stop - start) * (upper - lower) * 255))
    return result


def _clamped_index(value: float, limit: int) -> int:
    return min(int(value + 0.5), limit)


def _bilinear(image: GrayImage, left: float, top: float, wide: float, high: float, width: int, height: int) -> list:
    columns, rows, data = image.width, image.height, image.data
    result = []
    for j in range(height):
        y = min(max(top + high * (j + 0.5) / height - 0.5, 0.0), rows - 1.0)
        row, fy = min(int(y), rows - 2) if rows > 1 else 0, y - (min(int(y), rows - 2) if rows > 1 else 0)
        for i in range(width):
            x = min(max(left + wide * (i + 0.5) / width - 0.5, 0.0), columns - 1.0)
            column = min(int(x), columns - 2) if columns > 1 else 0
            fx = x - column
            at = row * columns + column
            right = 1 if columns > 1 else 0
            down = columns if rows > 1 else 0
            top_tone = data[at] * (1 - fx) + data[at + right] * fx
            bottom_tone = data[at + down] * (1 - fx) + data[at + down + right] * fx
            result.append((top_tone * (1 - fy) + bottom_tone * fy) / 255)
    return result


def _box_lines(values: list, length: int, stride: int, start: int, radius: int, output: list) -> None:
    """Averages one line, repeating its end values so the mean is kept near the edges."""
    line = [values[start + stride * k] for k in range(length)]
    window = line[0] * (radius + 1) + sum(line[min(k, length - 1)] for k in range(1, radius + 1))
    size = 2 * radius + 1
    for k in range(length):
        output[start + stride * k] = window / size
        window += line[min(k + radius + 1, length - 1)] - line[max(k - radius, 0)]


def box_blur(values: list, width: int, height: int, radius: int) -> list:
    if radius < 1:
        return list(values)
    across = [0.0] * len(values)
    for row in range(height):
        _box_lines(values, width, 1, row * width, radius, across)
    down = [0.0] * len(values)
    for column in range(width):
        _box_lines(across, height, width, column, radius, down)
    return down


def _three_tap(values: list, width: int, height: int, share: float) -> list:
    """A small blur: each sample keeps most of itself and borrows `share` from each neighbor."""
    across = list(values)
    for row in range(height):
        for column in range(width):
            at = row * width + column
            left, right = values[at - 1 if column else at], values[at + 1 if column < width - 1 else at]
            across[at] = values[at] * (1 - 2 * share) + (left + right) * share
    down = list(across)
    for row in range(height):
        for column in range(width):
            at = row * width + column
            above, below = across[at - width if row else at], across[at + width if row < height - 1 else at]
            down[at] = across[at] * (1 - 2 * share) + (above + below) * share
    return down


def gaussian_blur(values: list, width: int, height: int, sigma: float) -> list:
    """A Gaussian of this sigma, in samples."""
    if sigma <= 0:
        return list(values)
    if sigma < GAUSSIAN_MIN_BOX_SIGMA:
        return _three_tap(values, width, height, sigma * sigma / 2)
    radius = max(1, round((math.sqrt(4 * sigma * sigma + 1) - 1) / 2))
    for _ in range(BOX_PASSES):
        values = box_blur(values, width, height, radius)
    return values


def _stretch_levels(values: list) -> list:
    ordered = sorted(values)
    low = ordered[int(PERCENTILE_LOW * (len(ordered) - 1))]
    high = ordered[int(PERCENTILE_HIGH * (len(ordered) - 1))]
    if high - low < MINIMUM_TONE_SPAN:
        return list(values)
    return [min(max((value - low) / (high - low), 0.0), 1.0) for value in values]


def _unsharp(values: list, blurred: list, amount: float) -> list:
    return [min(max(value + amount * (value - soft), 0.0), 1.0) for value, soft in zip(values, blurred)]


def prepare_tone(values: list, width: int, height: int, pitch: float) -> list:
    """Full tonal range, then local contrast, then compensation for light spreading in the plastic."""
    stretched = _stretch_levels(values)
    wide_sigma = LOCAL_CONTRAST_RADIUS * max(width, height)
    lifted = _unsharp(stretched, gaussian_blur(stretched, width, height, wide_sigma), LOCAL_CONTRAST_AMOUNT)
    return _unsharp(lifted, gaussian_blur(lifted, width, height, DETAIL_SIGMA_MM / pitch), DETAIL_AMOUNT)


def apply_contrast_gamma(values: list, contrast: float, gamma: float) -> list:
    """The user's own adjustment: contrast around mid-gray, then gamma."""
    return [min(max(0.5 + (value - 0.5) * contrast, 0.0), 1.0) ** gamma for value in values]
