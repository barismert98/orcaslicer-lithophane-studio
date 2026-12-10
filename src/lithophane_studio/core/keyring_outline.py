"""The print's outline with the shared keyring options and frame corners, through the vendored keyring module."""
from __future__ import annotations

import math

import manifold3d

from . import keychain, keyring, shape

CORNERED_SHAPES = (shape.SQUARE, shape.RECTANGLE)
# Keyring holes sit at least CORNER_GAP outside the body, so a frame this wide keeps HOLE_WALL to the picture.
MIN_KEYRING_FRAME = keyring.HOLE_WALL - keyring.CORNER_GAP
ROUND_SEGMENTS = 48
# How far a round corner of radius r reaches in along the diagonal, as a share of r: 1 - 1/sqrt(2).
ROUND_CORNER_REACH = 1 - 1 / math.sqrt(2)


def corner_radius_kept(corners: str, radius: float, frame: float) -> float:
    """The largest corner that stays inside the frame, so the picture's own corners are never cut."""
    if corners == keyring.SHARP:
        return 0.0
    room = frame / ROUND_CORNER_REACH if corners == keyring.ROUND else 2 * frame
    return min(radius, room)


def has_corners(name: str) -> bool:
    return name in CORNERED_SHAPES


def cornered_outline(width: float, height: float, corners: str, radius: float) -> shape.Outline:
    """A centered rectangle with the chosen corners, as a convex outline the lattice can use."""
    section = keyring.cornered_rectangle(width, height, corners, radius).translate((-width / 2, -height / 2))
    (points,) = section.to_polygons()
    return shape.Outline([(float(x), float(y)) for x, y in points])


def section(outline) -> manifold3d.CrossSection:
    """An outline or a keychain silhouette as a cross-section, for cutting other shapes to it."""
    return _section(outline)


def _section(outline) -> manifold3d.CrossSection:
    if isinstance(outline, keychain.Silhouette):
        pieces = [manifold3d.CrossSection([_counter_clockwise(piece)]) for piece in outline.pieces]
        joined = manifold3d.CrossSection.batch_boolean(pieces, manifold3d.OpType.Add) if len(pieces) > 1 else pieces[0]
        return joined.offset(outline.margin, manifold3d.JoinType.Round, 2.0, ROUND_SEGMENTS) if outline.margin > 0 else joined
    return manifold3d.CrossSection([_counter_clockwise(list(outline.points))])


def _counter_clockwise(points: list) -> list:
    area = sum(ax * by - bx * ay for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]))
    return list(points) if area > 0 else list(reversed(points))


def _polygons(section: manifold3d.CrossSection) -> list:
    return [[(float(x), float(y)) for x, y in polygon] for polygon in section.to_polygons()]


def with_keyring(outline, options: keyring.KeyringOptions) -> tuple:
    """The frame outline grown by its keyring, as a silhouette, and the holes, as lists of points."""
    body = _section(outline)
    grown, holes = keyring.attach(body, options)
    if _is_split(grown):
        grown = grown + _notch_fill(body, grown - body, options.position)
    contours = _polygons(grown)
    if any(_signed_area(contour) < 0 for contour in contours):
        raise ValueError("The keyring left a gap in the frame. Try a wider frame or another keyring.")
    return keychain.Silhouette(contours), [_counter_clockwise(hole) for hole in _polygons(holes)]


def _is_split(section: manifold3d.CrossSection) -> bool:
    contours = _polygons(section)
    return len(contours) > 1 or any(_signed_area(contour) < 0 for contour in contours)


def _notch_fill(body: manifold3d.CrossSection, piece: manifold3d.CrossSection, position: str) -> manifold3d.CrossSection:
    """Fills the notch under a keyring piece, such as between a heart's two lobes, so the piece joins the body.

    The shared module grows a tab or a loop from the body's bounding box, which on a concave end leaves it
    hanging over the notch. The fill is the hull of the body's half on that side, kept to the piece's width.
    """
    left, bottom, right, top = body.bounds()
    piece_left, piece_bottom, piece_right, piece_top = piece.bounds()
    middle_x, middle_y = (left + right) / 2, (bottom + top) / 2
    if position == keyring.TOP:
        half = _box(left, middle_y, right, top)
        strip = _box(piece_left, middle_y, piece_right, piece_top)
    elif position == keyring.LEFT:
        half = _box(left, bottom, middle_x, top)
        strip = _box(piece_left, piece_bottom, middle_x, piece_top)
    else:
        half = _box(middle_x, bottom, right, top)
        strip = _box(middle_x, piece_bottom, piece_right, piece_top)
    return (body ^ half).hull() ^ strip


def _box(left: float, bottom: float, right: float, top: float) -> manifold3d.CrossSection:
    return manifold3d.CrossSection.square((right - left, top - bottom)).translate((left, bottom))


def _signed_area(points: list) -> float:
    return sum(ax * by - bx * ay for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1])) / 2
