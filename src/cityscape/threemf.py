"""Write solids as a 3MF file."""

import zipfile
from pathlib import Path
from typing import IO

import manifold3d
import numpy as np

_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels"'
    ' ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="model"'
    ' ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
    "</Types>"
)
_RELS = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Target="/3D/3dmodel.model" Id="rel0"'
    ' Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
    "</Relationships>"
)
_MODEL_HEAD = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<model unit="millimeter" xml:lang="en-US"'
    ' xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'
)


def write_3mf(path: Path, name: str, bodies: dict[str, manifold3d.Manifold]) -> None:
    """Write the bodies as the parts of one object, so that a slicer keeps them together."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _CONTENT_TYPES)
        archive.writestr("_rels/.rels", _RELS)
        with archive.open("3D/3dmodel.model", "w") as model:
            _write_model(model, name, bodies)


def _write_model(model: IO[bytes], name: str, bodies: dict[str, manifold3d.Manifold]) -> None:
    model.write(_MODEL_HEAD.encode())
    for object_id, (body_name, solid) in enumerate(bodies.items(), start=1):
        if solid.status() != manifold3d.Error.NoError or solid.is_empty():
            msg = f"{body_name} is not a valid solid: {solid.status()}"
            raise ValueError(msg)
        mesh = solid.to_mesh()
        vertices = np.asarray(mesh.vert_properties)[:, :3].tolist()
        model.write(f'<object id="{object_id}" name="{body_name}" type="model"><mesh>'.encode())
        # Four decimals are 0.1 micrometers.
        model.write(b"<vertices>")
        model.write(
            "".join(
                f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in vertices
            ).encode()
        )
        model.write(b"</vertices><triangles>")
        model.write(
            "".join(
                f'<triangle v1="{a}" v2="{b}" v3="{c}"/>'
                for a, b, c in np.asarray(mesh.tri_verts).tolist()
            ).encode()
        )
        model.write(b"</triangles></mesh></object>")
    parent_id = len(bodies) + 1
    components = "".join(f'<component objectid="{i}"/>' for i in range(1, parent_id))
    model.write(
        f'<object id="{parent_id}" name="{name}" type="model">'
        f"<components>{components}</components></object></resources>"
        f'<build><item objectid="{parent_id}"/></build></model>'.encode()
    )
