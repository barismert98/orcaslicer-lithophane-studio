"""Keychain frame shapes, which unlike the family's six may be concave.

An outline is one or more overlapping polygons. The frame around it is every point within the
frame width of those polygons, so a notch or a gap between points needs no special handling.
"""
from __future__ import annotations

import math
from bisect import bisect_right

HEART, STAR, FLOWER, CLOUD, DROP, SHIELD, BONE, PAW = "heart", "star", "flower", "cloud", "drop", "shield", "bone", "paw"
KEYCHAIN_SHAPES = (HEART, STAR, FLOWER, CLOUD, DROP, SHIELD, BONE, PAW)

CURVE_STEPS = 96
CIRCLE_STEPS = 48
STAR_POINTS = 5
STAR_INNER_SHARE = 0.46  # how far in the notches between the points reach
FLOWER_PETALS = 6
FLOWER_DEPTH = 0.26  # share of the radius the petals bulge by
ICON_SIZE = 14


def _circle(center_x: float, center_y: float, radius_x: float, radius_y: float = None) -> list:
    radius_y = radius_x if radius_y is None else radius_y
    steps = [2 * math.pi * k / CIRCLE_STEPS for k in range(CIRCLE_STEPS)]
    return [(center_x + radius_x * math.cos(angle), center_y + radius_y * math.sin(angle)) for angle in steps]


def _rectangle(left: float, right: float, bottom: float, top: float) -> list:
    return [(left, bottom), (right, bottom), (right, top), (left, top)]


def _heart() -> list:
    steps = [2 * math.pi * k / CURVE_STEPS for k in range(CURVE_STEPS)]
    return [[(16 * math.sin(t) ** 3, 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) for t in steps]]


def _star() -> list:
    points = []
    for k in range(2 * STAR_POINTS):
        radius = 1.0 if k % 2 == 0 else STAR_INNER_SHARE
        angle = math.pi / 2 + math.pi * k / STAR_POINTS
        points.append((radius * math.cos(angle), radius * math.sin(angle)))
    return [points]


def _flower() -> list:
    steps = [2 * math.pi * k / CURVE_STEPS for k in range(CURVE_STEPS)]
    return [[((1 + FLOWER_DEPTH * math.cos(FLOWER_PETALS * t)) * math.cos(t), (1 + FLOWER_DEPTH * math.cos(FLOWER_PETALS * t)) * math.sin(t)) for t in steps]]


def _cloud() -> list:
    return [_circle(-1.15, -0.05, 0.75), _circle(0.0, 0.42, 1.05), _circle(1.2, -0.08, 0.72), _rectangle(-1.15, 1.2, -0.8, 0.0)]


def _drop() -> list:
    steps = [2 * math.pi * k / CURVE_STEPS for k in range(CURVE_STEPS)]
    return [[(1.2 * math.sin(t) * math.sin(t / 2), math.cos(t)) for t in steps]]


def _shield() -> list:
    side_steps = 24
    right = [(1 - (k / side_steps) ** 2.4, 0.45 - 1.75 * k / side_steps) for k in range(side_steps + 1)]
    return [[(-1.0, 1.0), (1.0, 1.0), *right, *[(-x, y) for x, y in reversed(right[:-1])]]]


def _bone() -> list:
    return [_rectangle(-1.15, 1.15, -0.3, 0.3), _circle(-1.15, 0.32, 0.44), _circle(-1.15, -0.32, 0.44), _circle(1.15, 0.32, 0.44), _circle(1.15, -0.32, 0.44)]


def _paw() -> list:
    return [_circle(0.0, -0.3, 1.02, 0.88), _circle(-0.98, 0.18, 0.42, 0.56), _circle(0.98, 0.18, 0.42, 0.56), _circle(-0.4, 0.82, 0.4, 0.56), _circle(0.4, 0.82, 0.4, 0.56)]


_BUILDERS = {HEART: _heart, STAR: _star, FLOWER: _flower, CLOUD: _cloud, DROP: _drop, SHIELD: _shield, BONE: _bone, PAW: _paw}


def _raw_bounds(pieces: list) -> tuple:
    xs = [x for piece in pieces for x, _ in piece]
    ys = [y for piece in pieces for _, y in piece]
    return min(xs), max(xs), min(ys), max(ys)


def height_share(name: str) -> float:
    """The shape's height as a share of its width; these shapes have one size."""
    left, right, bottom, top = _raw_bounds(_BUILDERS[name]())
    return (top - bottom) / (right - left)


def _closest_on_segment(x: float, y: float, a: tuple, b: tuple) -> tuple:
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    share = min(max(((x - a[0]) * dx + (y - a[1]) * dy) / length, 0.0), 1.0) if length else 0.0
    return a[0] + dx * share, a[1] + dy * share


class Silhouette:
    """A possibly concave outline made of overlapping polygons, with a frame of `margin` around it."""

    def __init__(self, pieces: list, margin: float = 0.0) -> None:
        self.pieces = pieces
        self.margin = margin
        self._edges = [(a, b, index) for index, piece in enumerate(pieces) for a, b in zip(piece, piece[1:] + piece[:1])]
        self._crossings = {}  # the same few rows are asked about many times
        self._bucket_size = max(margin, 1.0)
        self._buckets = self._fill_buckets() if margin > 0 else {}

    def _bucket_range(self, low: float, high: float) -> range:
        return range(math.floor(low / self._bucket_size), math.floor(high / self._bucket_size) + 1)

    def _fill_buckets(self) -> dict:
        """Which edges can be within the margin of each square, so most points check only a few."""
        buckets = {}
        for edge in self._edges:
            (ax, ay), (bx, by), _index = edge
            for column in self._bucket_range(min(ax, bx) - self.margin, max(ax, bx) + self.margin):
                for row in self._bucket_range(min(ay, by) - self.margin, max(ay, by) + self.margin):
                    buckets.setdefault((column, row), []).append(edge)
        return buckets

    def segments(self) -> list:
        return [(a, b) for a, b, _index in self._edges]

    def bounds(self) -> tuple:
        left, right, bottom, top = _raw_bounds(self.pieces)
        return left - self.margin, right + self.margin, bottom - self.margin, top + self.margin

    @property
    def width(self) -> float:
        left, right, _bottom, _top = self.bounds()
        return right - left

    @property
    def height(self) -> float:
        _left, _right, bottom, top = self.bounds()
        return top - bottom

    def _row_crossings(self, y: float) -> list:
        if y not in self._crossings:
            self._crossings[y] = [
                sorted(a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in zip(piece, piece[1:] + piece[:1]) if (a[1] > y) != (b[1] > y))
                for piece in self.pieces
            ]
        return self._crossings[y]

    def _inside(self, x: float, y: float, skip_piece: int = -1) -> bool:
        return any(bisect_right(crossings, x) % 2 == 1 for index, crossings in enumerate(self._row_crossings(y)) if index != skip_piece)

    def nearest_distance(self, x: float, y: float, edges: list = None) -> float:
        return min((math.hypot(point[0] - x, point[1] - y) for point in (_closest_on_segment(x, y, a, b) for a, b, _index in (self._edges if edges is None else edges))), default=math.inf)

    def contains(self, x: float, y: float, clearance: float = 0.0) -> bool:
        """Whether the point is at least `clearance` inside the outline and its frame."""
        inside = self._inside(x, y)
        reach = self.margin - clearance
        if inside and reach >= 0:
            return True
        if not inside and reach <= 0:
            return False
        if clearance == 0.0:
            nearby = self._buckets.get((math.floor(x / self._bucket_size), math.floor(y / self._bucket_size)), [])
            return self.nearest_distance(x, y, nearby) <= reach
        distance = self.nearest_distance(x, y)
        return distance + reach >= 0 if inside else distance <= reach

    def nearest_boundary(self, x: float, y: float, rejected):
        """The closest point on the outer edge, or None; edges buried inside another piece do not count."""
        best, best_distance = None, math.inf
        for a, b, index in self._edges:
            point = _closest_on_segment(x, y, a, b)
            distance = math.hypot(point[0] - x, point[1] - y)
            if distance >= best_distance or self._inside(*point, skip_piece=index):
                continue
            candidate = self._off_the_edge(x, y, point, distance)
            if not rejected(candidate):
                best, best_distance = candidate, distance
        return best

    def _off_the_edge(self, x: float, y: float, point: tuple, distance: float) -> tuple:
        if self.margin <= 0 or distance == 0 or self._inside(x, y):
            return point
        return point[0] + (x - point[0]) * self.margin / distance, point[1] + (y - point[1]) * self.margin / distance


def silhouette(name: str, width: float, height: float, margin: float = 0.0) -> Silhouette:
    """The named shape, centered, filling `width` by `height`, with a frame of `margin`."""
    pieces = _BUILDERS[name]()
    left, right, bottom, top = _raw_bounds(pieces)
    center_x, center_y = (left + right) / 2, (bottom + top) / 2
    scale_x, scale_y = width / (right - left), height / (top - bottom)
    return Silhouette([[((x - center_x) * scale_x, (y - center_y) * scale_y) for x, y in piece] for piece in pieces], margin)


def icon_polygons(name: str) -> str:
    """SVG polygons of the shape in an ICON_SIZE square, for the tab's shape buttons."""
    pieces = _BUILDERS[name]()
    left, right, bottom, top = _raw_bounds(pieces)
    scale = (ICON_SIZE - 2) / max(right - left, top - bottom)
    center_x, center_y = (left + right) / 2, (bottom + top) / 2
    middle = ICON_SIZE / 2
    drawn = []
    for piece in pieces:
        points = " ".join(f"{middle + (x - center_x) * scale:.1f},{middle - (y - center_y) * scale:.1f}" for x, y in piece)
        drawn.append(f'<polygon points="{points}"/>')
    return "".join(drawn)
