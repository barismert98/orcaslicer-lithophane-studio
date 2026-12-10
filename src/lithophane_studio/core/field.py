"""The lattice a lithophane is built on: which cells exist and each vertex's thickness.

Coordinates are centered on the art, with y up the picture. The lattice is regular so every cell
shares its corners, which is what keeps the mesh closed. Vertices on the outer edge are then moved
onto the true outline, so curved edges are smooth without changing how anything is connected.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

from .shape import Outline, closest_on_segment

SNAP_DISTANCE_CELLS = 1.5  # a boundary vertex is never further than this from the true outline
SNAP_TOLERANCE = 1e-4  # mm; closer than this, two snapped vertices would be one point
INSIDE_TOLERANCE = 1e-6


@dataclass
class Field:
    columns: int  # lattice lines across
    rows: int  # lattice lines up; row 0 is the bottom of the print
    column_spacing: float
    row_spacing: float
    wraps: bool  # the last column is the first one again, for a full cylinder
    xs: list
    ys: list
    front: list  # mm of plastic toward the viewer
    back: list  # mm of plastic away from the viewer
    cells: bytearray  # whether each lattice cell exists
    used: bytearray  # whether each vertex belongs to a cell
    art: bytearray  # whether each vertex shows the picture
    foot: bytearray  # whether each vertex belongs to the printing foot

    def index(self, column: int, row: int) -> int:
        return row * self.columns + column

    def x(self, vertex: int) -> float:
        return self.xs[vertex]

    def y(self, vertex: int) -> float:
        return self.ys[vertex]

    def cell(self, column: int, row: int) -> bool:
        return bool(self.cells[row * (self.columns - 1) + column])


class Domain:
    """The print's silhouette: a union of outlines, less any holes given as lists of points."""

    def __init__(self, outlines: list, holes: tuple = ()) -> None:
        self.outlines = outlines
        self.holes = holes

    def contains(self, x: float, y: float, clearance: float = 0.0) -> bool:
        return not any(_inside_polygon(hole, x, y) for hole in self.holes) and any(outline.contains(x, y, clearance) for outline in self.outlines)

    def extents(self) -> tuple:
        lefts, rights, bottoms, tops = zip(*(outline.bounds() for outline in self.outlines))
        return min(lefts), max(rights), min(bottoms), max(tops)

    def nearest_boundary(self, x: float, y: float) -> tuple:
        """The closest point on the silhouette; edges buried inside another outline do not count."""
        best, best_distance = (x, y), math.inf
        for owner in self.outlines:
            others = [other for other in self.outlines if other is not owner]
            point = owner.nearest_boundary(x, y, lambda p: any(other.contains(*p, INSIDE_TOLERANCE) for other in others))
            if point is not None and math.hypot(point[0] - x, point[1] - y) < best_distance:
                best, best_distance = point, math.hypot(point[0] - x, point[1] - y)
        for hole in self.holes:
            for a, b in zip(hole, hole[1:] + hole[:1]):
                point = closest_on_segment(x, y, a, b)
                distance = math.hypot(point[0] - x, point[1] - y)
                if distance < best_distance:
                    best, best_distance = point, distance
        return best


def _inside_polygon(points: list, x: float, y: float) -> bool:
    inside = False
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) / (by - ay) * (bx - ax):
            inside = not inside
    return inside


def rectangle(left: float, right: float, bottom: float, top: float) -> Outline:
    return Outline([(left, bottom), (right, bottom), (right, top), (left, top)])


def _lattice_lines(low: float, high: float, pitch: float) -> list:
    count = max(2, math.ceil((high - low) / pitch - 1e-9) + 1)
    return [low + (high - low) * k / (count - 1) for k in range(count)]


def make_field(domain: Domain, pitch: float, wraps: bool = False) -> Field:
    left, right, bottom, top = domain.extents()
    xs, ys = _lattice_lines(left, right, pitch), _lattice_lines(bottom, top, pitch)
    columns, rows = len(xs), len(ys)
    total = columns * rows
    cells = bytearray((columns - 1) * (rows - 1))
    for row in range(rows - 1):
        center_y = (ys[row] + ys[row + 1]) / 2
        for column in range(columns - 1):
            if domain.contains((xs[column] + xs[column + 1]) / 2, center_y):
                cells[row * (columns - 1) + column] = 1
    _close_diagonal_contacts(cells, columns - 1, rows - 1)
    _keep_largest_part(cells, columns - 1, rows - 1)
    field = Field(
        columns, rows, xs[1] - xs[0], ys[1] - ys[0], wraps,
        [x for _ in ys for x in xs], [y for y in ys for _ in xs],
        [0.0] * total, [0.0] * total, cells, bytearray(total), bytearray(total), bytearray(total),
    )
    _mark_used(field)
    if not wraps:
        _snap_boundary(field, domain, pitch)
    return field


def _close_diagonal_contacts(cells: bytearray, across: int, up: int) -> None:
    """Two cells touching only at a corner would make a vertex shared by two sheets; fill one."""
    changed = True
    while changed:
        changed = False
        for row in range(up - 1):
            for column in range(across - 1):
                a, b = row * across + column, row * across + column + 1
                c, d = (row + 1) * across + column, (row + 1) * across + column + 1
                if (cells[a] and cells[d] and not cells[b] and not cells[c]) or (cells[b] and cells[c] and not cells[a] and not cells[d]):
                    cells[b if not cells[b] else a] = 1
                    changed = True


def _keep_largest_part(cells: bytearray, across: int, up: int) -> None:
    labels = [0] * len(cells)
    sizes = {}
    for start, present in enumerate(cells):
        if present and not labels[start]:
            label = len(sizes) + 1
            labels[start] = label
            queue, size = deque([start]), 0
            while queue:
                at = queue.popleft()
                size += 1
                for neighbor in _neighbors(at, across, up):
                    if cells[neighbor] and not labels[neighbor]:
                        labels[neighbor] = label
                        queue.append(neighbor)
            sizes[label] = size
    if len(sizes) > 1:
        keep = max(sizes, key=sizes.get)
        for at, label in enumerate(labels):
            if label != keep:
                cells[at] = 0


def _neighbors(at: int, across: int, up: int) -> list:
    row, column = divmod(at, across)
    found = []
    if column:
        found.append(at - 1)
    if column < across - 1:
        found.append(at + 1)
    if row:
        found.append(at - across)
    if row < up - 1:
        found.append(at + across)
    return found


def _mark_used(field: Field) -> None:
    across = field.columns - 1
    for row in range(field.rows - 1):
        for column in range(across):
            if field.cells[row * across + column]:
                base = field.index(column, row)
                field.used[base] = field.used[base + 1] = 1
                field.used[base + field.columns] = field.used[base + field.columns + 1] = 1


def is_boundary_vertex(field: Field, column: int, row: int) -> bool:
    """Whether fewer than all four cells around this lattice vertex exist."""
    for up in (row - 1, row):
        for side in (column - 1, column):
            if field.wraps and side < 0:
                side = field.columns - 2
            if field.wraps and side >= field.columns - 1:
                side = 0
            if not (0 <= side < field.columns - 1 and 0 <= up < field.rows - 1) or not field.cell(side, up):
                return True
    return False


def _snap_boundary(field: Field, domain: Domain, pitch: float) -> None:
    limit = SNAP_DISTANCE_CELLS * pitch
    taken = set()
    for row in range(field.rows):
        for column in range(field.columns):
            vertex = field.index(column, row)
            if not field.used[vertex] or not is_boundary_vertex(field, column, row):
                continue
            x, y = field.xs[vertex], field.ys[vertex]
            target = domain.nearest_boundary(x, y)
            key = (round(target[0] / SNAP_TOLERANCE), round(target[1] / SNAP_TOLERANCE))
            if key not in taken and math.hypot(target[0] - x, target[1] - y) <= limit:
                taken.add(key)
                field.xs[vertex], field.ys[vertex] = target
