"""Shared keyring options and geometry for the factory's keychain plugins (Song Keychain, QR Studio, Lithophane Studio).

Master copy: templates/shared/keyring/keyring.py. Each plugin vendors an identical copy, because wheels
cannot share a package. Change the master copy first, then copy it into each plugin.

Every size is in mm. A body is any flat, closed manifold3d.CrossSection. `attach` adds the keyring to
one side of it and returns the new outline and the holes cut from it. Every hole keeps a HOLE_WALL wall.
Bodies are treated as convex at the end that grows: the grown end is the hull of that end.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import manifold3d

# Keyring kinds. The first six are shared by every plugin; EXTRA_KEYRINGS are optional per plugin.
NONE, CORNER_HOLE, INNER_HOLE, TAB, LOOP, SLOT = "none", "corner_hole", "inner_hole", "tab", "loop", "slot"
POINT, INNER_SLOT = "point", "inner_slot"
KEYRINGS = (NONE, CORNER_HOLE, INNER_HOLE, TAB, LOOP, SLOT)
EXTRA_KEYRINGS = (POINT, INNER_SLOT)
LEFT, RIGHT, TOP = "left", "right", "top"
POSITIONS = (LEFT, RIGHT, TOP)
ROUND, CHAMFER, SHARP = "round", "chamfer", "sharp"
CORNERS = (ROUND, CHAMFER, SHARP)
HOLE_SIZES = (4.0, 5.0, 6.0)

LABELS = {
    NONE: "None", CORNER_HOLE: "Hole in the corner", INNER_HOLE: "Hole inside", TAB: "Round tab", LOOP: "Hanging loop",
    SLOT: "Strap slot", POINT: "Pointed tag", INNER_SLOT: "Slot inside",
    LEFT: "Left", RIGHT: "Right", TOP: "Top",
    ROUND: "Round", CHAMFER: "Chamfered", SHARP: "Sharp",
}
DEFAULT_KEYRING = CORNER_HOLE
DEFAULT_HOLE_SIZE = 5.0
DEFAULT_POSITION = LEFT  # plates; Lithophane Studio uses TOP
DEFAULT_THICKNESS = 2.4
MIN_THICKNESS, MAX_THICKNESS = 2.0, 4.0
DEFAULT_CORNERS, DEFAULT_CORNER_RADIUS = ROUND, 2.0
MAX_CORNER_RADIUS, CORNER_STEP = 6.0, 0.5
LEGACY_NAMES = {"attachment": "keyring", "side": "position"}  # Song Keychain 0.6.0 and earlier

HOLE_WALL = 3.0  # around every hole; also clears a 1.84 mm line frame by 1 mm
INNER_GAP = 2.0  # hole inside: between the hole and the body's old end
CORNER_GAP = 1.0
TAB_OVERLAP = 1.0  # how far a tab reaches into the body
LOOP_GAP = 2.0
MAX_SPAN = 24.0  # a loop or strap slot never spans more of the edge than this
POINT_EXTENSION, POINT_TIP_RADIUS = 12.0, 2.0
SEARCH_STEP, SEARCH_LIMIT = 0.25, 400
CIRCLE_SEGMENTS = 48
EMPTY_AREA = 1e-6
TOLERANCE = 1e-6


@dataclass(frozen=True)
class KeyringOptions:
    keyring: str = DEFAULT_KEYRING
    hole_size: float = DEFAULT_HOLE_SIZE
    position: str = DEFAULT_POSITION

    def validate(self, extras: tuple = EXTRA_KEYRINGS) -> None:
        if self.keyring not in KEYRINGS + tuple(extras):
            raise ValueError("Unknown keyring.")
        if self.position not in POSITIONS:
            raise ValueError("Unknown keyring position.")
        if not any(abs(self.hole_size - size) < TOLERANCE for size in HOLE_SIZES):
            raise ValueError("Hole size must be 4, 5 or 6 mm.")


def renamed(params: dict) -> dict:
    """Maps option names saved by older versions to the shared names. Newer names win."""
    params = dict(params)
    for old, new in LEGACY_NAMES.items():
        if old in params:
            params.setdefault(new, params[old])
            del params[old]
    return params


def validate_corners(corners: str, radius: float) -> None:
    if corners not in CORNERS:
        raise ValueError("Unknown corners.")
    if not 0.0 <= radius <= MAX_CORNER_RADIUS:
        raise ValueError(f"Corner radius must be 0 to {MAX_CORNER_RADIUS:g} mm.")
    if abs(radius / CORNER_STEP - round(radius / CORNER_STEP)) > TOLERANCE:
        raise ValueError(f"Corner radius must be a multiple of {CORNER_STEP:g} mm.")


def cornered_rectangle(width: float, height: float, corners: str, radius: float) -> manifold3d.CrossSection:
    """A width x height rectangle at the origin with round, chamfered or sharp corners."""
    radius = min(radius, width / 2, height / 2)
    if corners == SHARP or radius <= 0:
        points = [(0.0, 0.0), (width, 0.0), (width, height), (0.0, height)]
    elif corners == CHAMFER:
        points = [(radius, 0.0), (width - radius, 0.0), (width, radius), (width, height - radius), (width - radius, height), (radius, height),
                  (0.0, height - radius), (0.0, radius)]
    else:
        points = []
        for cx, cy, start in ((width - radius, radius, -math.pi / 2), (width - radius, height - radius, 0.0), (radius, height - radius, math.pi / 2),
                              (radius, radius, math.pi)):
            points += [(cx + radius * math.cos(start + math.pi / 2 * i / 8), cy + radius * math.sin(start + math.pi / 2 * i / 8)) for i in range(9)]
    return manifold3d.CrossSection([points])


def attach(body: manifold3d.CrossSection, options: KeyringOptions) -> tuple:
    """Returns (outline, holes): the body with its keyring added, and the holes to cut from it."""
    if options.keyring == NONE:
        return body, manifold3d.CrossSection()
    to_local, from_local = _frames(body, options.position)
    piece, holes = _left_keyring(to_local(body), options.keyring, options.hole_size / 2)
    return body + from_local(piece), from_local(holes)


def _frames(body: manifold3d.CrossSection, position: str) -> tuple:
    """Maps the body so the keyring side is on the left (min x), and back."""
    if position == RIGHT:
        low_x, _, high_x, _ = body.bounds()
        flip = lambda part: part.mirror((1.0, 0.0)).translate((low_x + high_x, 0.0))  # noqa: E731
        return flip, flip
    if position == TOP:
        return (lambda part: part.rotate(90.0)), (lambda part: part.rotate(-90.0))
    return (lambda part: part), (lambda part: part)


def _left_keyring(body: manifold3d.CrossSection, keyring: str, radius: float) -> tuple:
    low_x, low_y, high_x, high_y = body.bounds()
    middle = (low_y + high_y) / 2
    span = min(high_y - low_y, MAX_SPAN)
    if keyring == TAB:
        tab_radius = radius + HOLE_WALL
        center = (low_x - tab_radius + TAB_OVERLAP, middle)
        return _disk(center, tab_radius), _disk(center, radius)
    if keyring == LOOP:
        length = HOLE_WALL + 2 * radius + LOOP_GAP
        loop = _box(low_x - length, middle - span / 2, length + TAB_OVERLAP, span, min(2.0, span / 2))
        opening = _box(low_x - length + HOLE_WALL, middle - span / 2 + HOLE_WALL, 2 * radius, span - 2 * HOLE_WALL, min(1.5, radius))
        return loop, opening
    if keyring == SLOT:
        length = HOLE_WALL + 2 * radius + LOOP_GAP
        strip = _box(low_x - length, middle - span / 2, length + TAB_OVERLAP, span, min(2.0, span / 2))
        slot = _box(low_x - length + HOLE_WALL, middle - span / 2 + HOLE_WALL, 2 * radius, span - 2 * HOLE_WALL, radius)
        return strip, slot
    if keyring == POINT:
        strip = _box(low_x, low_y, TAB_OVERLAP, high_y - low_y, 0.0)
        point = manifold3d.CrossSection.batch_hull([strip, _disk((low_x - POINT_EXTENSION + POINT_TIP_RADIUS, middle), POINT_TIP_RADIUS)])
        start = (low_x - POINT_EXTENSION + POINT_TIP_RADIUS, middle)
        return point, _fit(point + body, lambda x, y: _disk((x, y), radius), start, middle)
    return _grown_end(body, keyring, radius)


def _grown_end(body: manifold3d.CrossSection, keyring: str, radius: float) -> tuple:
    """Hole inside, hole in the corner and slot inside: the body's own end moves out to make room."""
    low_x, low_y, high_x, high_y = body.bounds()
    middle = (low_y + high_y) / 2
    if keyring == INNER_SLOT:
        extension = 2 * HOLE_WALL + 2 * radius
    else:
        extension = HOLE_WALL + 2 * radius + (CORNER_GAP if keyring == CORNER_HOLE else INNER_GAP)
    end_band = body ^ _box(low_x, low_y - 1.0, (high_x - low_x) / 2, high_y - low_y + 2.0, 0.0)
    piece = manifold3d.CrossSection.batch_hull([end_band, end_band.translate((-extension, 0.0))])
    grown = piece + body
    end = low_x - extension
    if keyring == INNER_SLOT:
        length = high_y - low_y - 2 * HOLE_WALL
        make = lambda x, y: _box(x - radius, y - length / 2, 2 * radius, length, radius)  # noqa: E731
        start = (end + HOLE_WALL + radius, middle)
    else:
        make = lambda x, y: _disk((x, y), radius)  # noqa: E731
        start = (end + HOLE_WALL + radius, high_y - HOLE_WALL - radius if keyring == CORNER_HOLE else middle)
    return piece, _fit(grown, make, start, middle)


def _fit(shape: manifold3d.CrossSection, make, start: tuple, middle: float) -> manifold3d.CrossSection:
    """Moves a hole from `start` toward the middle line, then inward, until HOLE_WALL of `shape` surrounds it."""
    x, y = start
    for _ in range(SEARCH_LIMIT):
        hole = make(x, y)
        if (hole.offset(HOLE_WALL, manifold3d.JoinType.Round, 2.0, CIRCLE_SEGMENTS) - shape).area() < EMPTY_AREA:
            return hole
        if abs(y - middle) > SEARCH_STEP:
            y += SEARCH_STEP if y < middle else -SEARCH_STEP
        else:
            y, x = middle, x + SEARCH_STEP
    return make(x, middle)


def _disk(center: tuple, radius: float) -> manifold3d.CrossSection:
    return manifold3d.CrossSection.circle(radius, CIRCLE_SEGMENTS).translate(center)


def _box(x: float, y: float, width: float, height: float, radius: float) -> manifold3d.CrossSection:
    return cornered_rectangle(width, height, ROUND if radius > 0 else SHARP, radius).translate((x, y))
