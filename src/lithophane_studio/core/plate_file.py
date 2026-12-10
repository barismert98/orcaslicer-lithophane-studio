"""A model file for the plate, with the lithophane's print settings attached to the object.

It holds no project settings, so OrcaSlicer takes the geometry and the object's own options
and keeps the user's presets, including the plate and filament they have chosen. A color print
is one object made of several parts, each set to print with its own filament.
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass

from .mesh import Mesh

HEADER = '<?xml version="1.0" encoding="UTF-8"?>\n'
OBJECTS_PATH = "/3D/Objects/lithophane.model"
NAMESPACES = (
    'unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
    'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
    'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"'
)
FIRST_MESH_OBJECT = 1
COMPONENT_UUID_BASE, BUILD_UUID, ITEM_UUID = 100, 20, 21
BAMBU_APPLICATION = "BambuStudio-02.08.01.55"  # the format version OrcaSlicer reads object settings from


def _uuid(number: int) -> str:
    return f"{number:08x}-71ab-4f12-8c3e-2f6e8a1d90b7"


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


@dataclass(frozen=True)
class Part:
    """One solid of an object, printed with the filament in `slot` (1 is the first)."""

    name: str
    mesh: Mesh
    slot: int


def _mesh_object(number: int, mesh: Mesh) -> str:
    vertices = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in mesh.vertices)
    triangles = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.triangles)
    return f'<object id="{number}" p:UUID="{_uuid(number)}" type="model"><mesh><vertices>{vertices}</vertices><triangles>{triangles}</triangles></mesh></object>'


def _mesh_model(parts: list) -> str:
    objects = "".join(_mesh_object(FIRST_MESH_OBJECT + k, part.mesh) for k, part in enumerate(parts))
    return f'{HEADER}<model {NAMESPACES}><metadata name="BambuStudio:3mfVersion">1</metadata><resources>{objects}</resources><build/></model>\n'


def _bounds(parts: list) -> tuple:
    boxes = [part.mesh.bounds() for part in parts]
    low = [min(box[0][k] for box in boxes) for k in range(3)]
    high = [max(box[1][k] for box in boxes) for k in range(3)]
    return low, high


def _root_model(parts: list, position: tuple, app_version: str) -> str:
    low, high = _bounds(parts)
    shift_x, shift_y = position[0] - (low[0] + high[0]) / 2, position[1] - (low[1] + high[1]) / 2
    root = FIRST_MESH_OBJECT + len(parts)
    components = "".join(
        f'<component p:path="{OBJECTS_PATH}" objectid="{FIRST_MESH_OBJECT + k}" p:UUID="{_uuid(COMPONENT_UUID_BASE + k)}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
        for k in range(len(parts))
    )
    return (
        f"{HEADER}<model {NAMESPACES}>"
        f'<metadata name="Application">{BAMBU_APPLICATION}</metadata>'
        f'<metadata name="OrcaSlicer">{_escape(app_version)}</metadata>'
        '<metadata name="BambuStudio:3mfVersion">1</metadata>'
        f'<resources><object id="{root}" p:UUID="{_uuid(root)}" type="model"><components>{components}'
        f'</components></object></resources><build p:UUID="{_uuid(BUILD_UUID)}">'
        f'<item objectid="{root}" p:UUID="{_uuid(ITEM_UUID)}" transform="1 0 0 0 1 0 0 0 1 {shift_x:.3f} {shift_y:.3f} 0" printable="1"/>'
        "</build></model>\n"
    )


def _object_settings(name: str, settings: dict, parts: list) -> str:
    lines = "".join(f'<metadata key="{key}" value="{_escape(value)}"/>' for key, value in settings.items())
    first_slot = f'<metadata key="extruder" value="{parts[0].slot}"/>' if len(parts) > 1 else ""
    part_blocks = "".join(
        f'<part id="{FIRST_MESH_OBJECT + k}" subtype="normal_part"><metadata key="name" value="{_escape(part.name)}"/>'
        + (f'<metadata key="extruder" value="{part.slot}"/>' if len(parts) > 1 else "")
        + "</part>"
        for k, part in enumerate(parts)
    )
    root = FIRST_MESH_OBJECT + len(parts)
    return f'{HEADER}<config><object id="{root}"><metadata key="name" value="{_escape(name)}"/>{first_slot}{lines}{part_blocks}</object></config>\n'


def project_bytes(mesh: Mesh, name: str, settings: dict, position: tuple, app_version: str) -> bytes:
    """`settings` holds text values; `position` is the bed point the object is centered on."""
    return project_bytes_parts([Part(name, mesh, 1)], name, settings, position, app_version)


def project_bytes_parts(parts: list, name: str, settings: dict, position: tuple, app_version: str) -> bytes:
    """One object made of `parts`, each printed with its own filament slot when there are several."""
    if not parts:
        raise ValueError("an object needs at least one part")
    files = {
        "[Content_Types].xml": (
            f'{HEADER}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>\n'
        ),
        "_rels/.rels": (
            f'{HEADER}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>\n'
        ),
        "3D/3dmodel.model": _root_model(parts, position, app_version),
        "3D/_rels/3dmodel.model.rels": (
            f'{HEADER}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Target="{OBJECTS_PATH}" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>\n'
        ),
        OBJECTS_PATH[1:]: _mesh_model(parts),
        "Metadata/model_settings.config": _object_settings(name, settings, parts),
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, content in files.items():
            archive.writestr(path, content)
    return buffer.getvalue()
