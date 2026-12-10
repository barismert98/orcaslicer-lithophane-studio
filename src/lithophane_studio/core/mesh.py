"""A closed triangle mesh from a thickness field, and its checks and export.

Every triangle uses lattice vertices, so the mesh is closed by construction and `check` confirms it.
The flat back merges long runs of cells into column strips, since a plane needs no detail.
"""
from __future__ import annotations

import math
import struct
import zipfile
from dataclasses import dataclass

from . import relief
from .field import Field, is_boundary_vertex

EPSILON_AREA = 1e-12
STL_HEADER = b"Lithophane Studio".ljust(80, b"\0")
STL_RECORD = struct.Struct("<12fH")
MODEL_NAMESPACE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
    "</Types>"
)
RELATIONSHIPS = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
    "</Relationships>"
)


@dataclass
class Mesh:
    vertices: list
    triangles: list
    planar_flips: int = 0  # front triangles turned over by moving the boundary onto the outline

    def bounds(self) -> tuple:
        columns = list(zip(*self.vertices))
        return tuple(min(axis) for axis in columns), tuple(max(axis) for axis in columns)


@dataclass(frozen=True)
class Report:
    closed: bool
    oriented: bool
    euler: int
    volume: float
    degenerate: int
    flipped: int


def _line_vertex(field: Field, column: int, row: int) -> int:
    """The lattice vertex of a line; on a cylinder the last column is the first."""
    return field.index(0 if field.wraps and column == field.columns - 1 else column, row)


def _boundary_flags(field: Field) -> bytearray:
    flags = bytearray(len(field.used))
    for row in range(field.rows):
        for column in range(field.columns):
            vertex = field.index(column, row)
            if field.used[vertex] and is_boundary_vertex(field, column, row):
                flags[vertex] = 1
    return flags


def _touches_boundary(field: Field, boundary: bytearray, column: int, row: int) -> bool:
    return any(boundary[field.index(column + side, row + up)] for side in (0, 1) for up in (0, 1))


def _is_mergeable_back(field: Field, boundary: bytearray, column: int, row: int) -> bool:
    """Cells on the silhouette stay separate, because their corners sit on a curve, not a line."""
    if not field.cell(column, row) or _touches_boundary(field, boundary, column, row):
        return False
    return all(field.back[field.index(column + side, row + up)] == 0.0 for side in (0, 1) for up in (0, 1))


def _back_runs(field: Field, boundary: bytearray) -> list:
    runs = []
    for column in range(field.columns - 1):
        row = 0
        while row < field.rows - 1:
            if _is_mergeable_back(field, boundary, column, row):
                start = row
                while row < field.rows - 1 and _is_mergeable_back(field, boundary, column, row):
                    row += 1
                runs.append((column, start, row))
            else:
                row += 1
    return runs


def _needed_rows(field: Field, boundary: bytearray, runs: list) -> list:
    """Which rows each lattice line must keep so that neighboring faces share their corners."""
    needed = [set() for _ in range(field.columns)]
    for column, start, stop in runs:
        for line in (column, column + 1):
            needed[line].update((start, stop))
    for row in range(field.rows - 1):
        for column in range(field.columns - 1):
            if field.cell(column, row) and not _is_mergeable_back(field, boundary, column, row):
                for line in (column, column + 1):
                    needed[line].update((row, row + 1))
    if field.wraps:
        needed[0] |= needed[-1]
        needed[-1] = needed[0]
    return needed


def _strip_triangles(field: Field, column: int, left: list, right: list) -> list:
    """Zips a column strip's two sides together, seen from behind."""
    triangles = []
    at_left, at_right = 0, 0
    while at_left < len(left) - 1 or at_right < len(right) - 1:
        advance_left = at_right == len(right) - 1 or (at_left < len(left) - 1 and left[at_left + 1] <= right[at_right + 1])
        low_left = _line_vertex(field, column, left[at_left])
        low_right = _line_vertex(field, column + 1, right[at_right])
        if advance_left:
            at_left += 1
            triangles.append((low_left, _line_vertex(field, column, left[at_left]), low_right))
        else:
            at_right += 1
            triangles.append((low_left, _line_vertex(field, column + 1, right[at_right]), low_right))
    return triangles


def _planar_area(field: Field, triangle: tuple) -> float:
    a, b, c = triangle
    ys = field.ys
    xa, xb, xc = _unwrapped_xs(field, triangle)
    return (xb - xa) * (ys[c] - ys[a]) - (xc - xa) * (ys[b] - ys[a])


def _unwrapped_xs(field: Field, triangle: tuple) -> tuple:
    """On a cylinder the last column reuses the first column's vertices, which sit a whole turn back."""
    xs = [field.xs[vertex] for vertex in triangle]
    if not field.wraps:
        return tuple(xs)
    turn = field.xs[field.index(field.columns - 1, 0)] - field.xs[0]
    furthest = max(xs)
    return tuple(x + turn if furthest - x > turn / 2 else x for x in xs)


def _split_quad(field: Field, a: int, b: int, c: int, d: int, on_boundary: bool) -> tuple:
    """Two triangles for a counter-clockwise quad.

    A cell on the silhouette can have three corners on the outline, which would make a flat
    triangle, so it splits through its inside corner; other cells split along the flatter diagonal.
    """
    first, second = ((a, b, c), (a, c, d)), ((a, b, d), (b, c, d))
    if on_boundary:
        return max(first, second, key=lambda pair: min(_planar_area(field, t) for t in pair))
    front = field.front
    return first if abs(front[a] - front[c]) <= abs(front[b] - front[d]) else second


def _cell_corners(field: Field, column: int, row: int) -> tuple:
    return _line_vertex(field, column, row), _line_vertex(field, column + 1, row), _line_vertex(field, column + 1, row + 1), _line_vertex(field, column, row + 1)


def back_faces(field: Field, boundary: bytearray | None = None) -> list:
    boundary = _boundary_flags(field) if boundary is None else boundary
    runs = _back_runs(field, boundary)
    needed = _needed_rows(field, boundary, runs)
    triangles = []
    for column, start, stop in runs:
        left = sorted(row for row in needed[column] if start <= row <= stop)
        right = sorted(row for row in needed[column + 1] if start <= row <= stop)
        triangles.extend(_strip_triangles(field, column, left, right))
    for row in range(field.rows - 1):
        for column in range(field.columns - 1):
            if field.cell(column, row) and not _is_mergeable_back(field, boundary, column, row):
                for a, b, c in _split_quad(field, *_cell_corners(field, column, row), True):
                    triangles.append((a, c, b))
    return triangles


def back_triangle_count(field: Field) -> int:
    return len(back_faces(field))


def _position_builder(field: Field, design: relief.Design):
    """A function from lattice x and depth to the print's (x, y) in the form's bend."""
    if design.form == relief.FLAT_PANEL:
        return lambda x, depth: (x, depth)
    span = field.xs[field.index(field.columns - 1, 0)] - field.xs[0]
    radius = relief.arc_radius(design, span)
    center = (field.xs[0] + field.xs[field.index(field.columns - 1, 0)]) / 2

    def bent(x: float, depth: float) -> tuple:
        angle = (x - center) / radius
        reach = radius - depth
        return reach * math.sin(angle), radius - reach * math.cos(angle)

    return bent


def _front_faces(field: Field, boundary: bytearray) -> tuple:
    triangles, flips = [], 0
    for row in range(field.rows - 1):
        for column in range(field.columns - 1):
            if field.cell(column, row):
                corners = _cell_corners(field, column, row)
                for triangle in _split_quad(field, *corners, _touches_boundary(field, boundary, column, row)):
                    triangles.append(triangle)
                    flips += _planar_area(field, triangle) < 0
    return triangles, flips


def _wall_edges(field: Field) -> list:
    """Each cell edge with no cell on its other side, in the front face's direction."""
    edges = []
    last_column, last_row = field.columns - 2, field.rows - 2
    for row in range(field.rows - 1):
        for column in range(field.columns - 1):
            if not field.cell(column, row):
                continue
            a, b = _line_vertex(field, column, row), _line_vertex(field, column + 1, row)
            c, d = _line_vertex(field, column + 1, row + 1), _line_vertex(field, column, row + 1)
            if row == 0 or not field.cell(column, row - 1):
                edges.append((a, b))
            if row == last_row or not field.cell(column, row + 1):
                edges.append((c, d))
            if column == last_column and not field.wraps or column != last_column and not field.cell(column + 1, row):
                edges.append((b, c))
            if column == 0 and not field.wraps or column != 0 and not field.cell(column - 1, row):
                edges.append((d, a))
    return edges


def build_mesh(field: Field, design: relief.Design) -> Mesh:
    position = _position_builder(field, design)
    lowest = min(field.ys[v] for v in range(len(field.ys)) if field.used[v])
    boundary = _boundary_flags(field)
    front_triangles, flips = _front_faces(field, boundary)
    back_triangles = back_faces(field, boundary)
    walls = _wall_edges(field)
    front_ids, back_ids, vertices = {}, {}, []

    def place(vertex: int, depth: float) -> tuple:
        x, y = position(field.xs[vertex], depth)
        z = field.ys[vertex] - lowest
        return (x, z, -y) if design.orientation == relief.FLAT_PRINT else (x, y, z)

    relief_direction = 1.0 if design.relief_inside else -1.0

    def front_id(vertex: int) -> int:
        if vertex not in front_ids:
            front_ids[vertex] = len(vertices)
            vertices.append(place(vertex, relief_direction * field.front[vertex]))
        return front_ids[vertex]

    def back_id(vertex: int) -> int:
        if vertex not in back_ids:
            back_ids[vertex] = len(vertices)
            vertices.append(place(vertex, -relief_direction * field.back[vertex]))
        return back_ids[vertex]

    triangles = [(front_id(a), front_id(b), front_id(c)) for a, b, c in front_triangles]
    triangles.extend((back_id(a), back_id(b), back_id(c)) for a, b, c in back_triangles)
    for a, b in walls:
        top_a, top_b, bottom_a, bottom_b = front_id(a), front_id(b), back_id(a), back_id(b)
        triangles.append((top_b, top_a, bottom_a))
        triangles.append((top_b, bottom_a, bottom_b))
    if design.relief_inside:
        # turning the relief to the other side mirrors the solid, so every face must be turned back
        triangles = [(a, c, b) for a, b, c in triangles]
    return Mesh(vertices, triangles, flips)


def check(mesh: Mesh) -> Report:
    """Whether each edge is shared by exactly two triangles running opposite ways, and other checks."""
    forward, backward = {}, {}
    volume, degenerate = 0.0, 0
    vertices = mesh.vertices
    for a, b, c in mesh.triangles:
        for start, end in ((a, b), (b, c), (c, a)):
            if start < end:
                forward[(start, end)] = forward.get((start, end), 0) + 1
            else:
                backward[(end, start)] = backward.get((end, start), 0) + 1
        ax, ay, az = vertices[a]
        bx, by, bz = vertices[b]
        cx, cy, cz = vertices[c]
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        degenerate += nx * nx + ny * ny + nz * nz < EPSILON_AREA
        volume += (ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)) / 6
    edges = set(forward) | set(backward)
    closed = all(forward.get(edge, 0) + backward.get(edge, 0) == 2 for edge in edges)
    oriented = all(forward.get(edge, 0) == 1 and backward.get(edge, 0) == 1 for edge in edges)
    referenced = {index for triangle in mesh.triangles for index in triangle}
    return Report(closed, oriented, len(referenced) - len(edges) + len(mesh.triangles), volume, degenerate, mesh.planar_flips)


def write_stl(mesh: Mesh, stream) -> None:
    stream.write(STL_HEADER)
    stream.write(struct.pack("<I", len(mesh.triangles)))
    vertices = mesh.vertices
    for a, b, c in mesh.triangles:
        ax, ay, az = vertices[a]
        bx, by, bz = vertices[b]
        cx, cy, cz = vertices[c]
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        stream.write(STL_RECORD.pack(nx / length, ny / length, nz / length, ax, ay, az, bx, by, bz, cx, cy, cz, 0))


def model_xml(mesh: Mesh, name: str, metadata: str = "", transform: str = "") -> str:
    vertices = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in mesh.vertices)
    triangles = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.triangles)
    placement = f' transform="{transform}"' if transform else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{MODEL_NAMESPACE}">{metadata}'
        f'<resources><object id="1" type="model" name="{name}"><mesh>'
        f"<vertices>{vertices}</vertices><triangles>{triangles}</triangles>"
        "</mesh></object></resources>"
        f'<build><item objectid="1"{placement}/></build></model>'
    )


def write_3mf(mesh: Mesh, stream, name: str) -> None:
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", CONTENT_TYPES)
        archive.writestr("_rels/.rels", RELATIONSHIPS)
        archive.writestr("3D/3dmodel.model", model_xml(mesh, name))
