"""A model file for the plate, with the lithophane's print settings attached to the object.

It holds no project settings, so OrcaSlicer takes the geometry and the object's own options
and keeps the user's presets, including the plate and filament they have chosen.
"""
from __future__ import annotations

import io
import zipfile

from .mesh import Mesh

HEADER = '<?xml version="1.0" encoding="UTF-8"?>\n'
OBJECTS_PATH = "/3D/Objects/lithophane.model"
NAMESPACES = (
    'unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
    'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
    'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"'
)
ROOT_OBJECT, MESH_OBJECT = 2, 1
BAMBU_APPLICATION = "BambuStudio-02.08.01.55"  # the format version OrcaSlicer reads object settings from


def _uuid(number: int) -> str:
    return f"{number:08x}-71ab-4f12-8c3e-2f6e8a1d90b7"


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def _mesh_model(mesh: Mesh) -> str:
    vertices = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in mesh.vertices)
    triangles = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.triangles)
    return (
        f'{HEADER}<model {NAMESPACES}><metadata name="BambuStudio:3mfVersion">1</metadata><resources>'
        f'<object id="{MESH_OBJECT}" p:UUID="{_uuid(MESH_OBJECT)}" type="model"><mesh><vertices>{vertices}</vertices><triangles>{triangles}</triangles></mesh></object>'
        "</resources><build/></model>\n"
    )


def _root_model(mesh: Mesh, position: tuple, app_version: str) -> str:
    low, high = mesh.bounds()
    shift_x, shift_y = position[0] - (low[0] + high[0]) / 2, position[1] - (low[1] + high[1]) / 2
    return (
        f"{HEADER}<model {NAMESPACES}>"
        f'<metadata name="Application">{BAMBU_APPLICATION}</metadata>'
        f'<metadata name="OrcaSlicer">{_escape(app_version)}</metadata>'
        '<metadata name="BambuStudio:3mfVersion">1</metadata>'
        f'<resources><object id="{ROOT_OBJECT}" p:UUID="{_uuid(ROOT_OBJECT)}" type="model"><components>'
        f'<component p:path="{OBJECTS_PATH}" objectid="{MESH_OBJECT}" p:UUID="{_uuid(11)}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
        f'</components></object></resources><build p:UUID="{_uuid(20)}">'
        f'<item objectid="{ROOT_OBJECT}" p:UUID="{_uuid(21)}" transform="1 0 0 0 1 0 0 0 1 {shift_x:.3f} {shift_y:.3f} 0" printable="1"/>'
        "</build></model>\n"
    )


def _object_settings(name: str, settings: dict) -> str:
    lines = "".join(f'<metadata key="{key}" value="{_escape(value)}"/>' for key, value in settings.items())
    part = f'<part id="{MESH_OBJECT}" subtype="normal_part"><metadata key="name" value="{_escape(name)}"/></part>'
    return f'{HEADER}<config><object id="{ROOT_OBJECT}"><metadata key="name" value="{_escape(name)}"/>{lines}{part}</object></config>\n'


def project_bytes(mesh: Mesh, name: str, settings: dict, position: tuple, app_version: str) -> bytes:
    """`settings` holds text values; `position` is the bed point the object is centered on."""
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
        "3D/3dmodel.model": _root_model(mesh, position, app_version),
        "3D/_rels/3dmodel.model.rels": (
            f'{HEADER}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Target="{OBJECTS_PATH}" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>\n'
        ),
        OBJECTS_PATH[1:]: _mesh_model(mesh),
        "Metadata/model_settings.config": _object_settings(name, settings),
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, content in files.items():
            archive.writestr(path, content)
    return buffer.getvalue()
