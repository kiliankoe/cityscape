import zipfile
from xml.etree import ElementTree as ET

import manifold3d

from cityscape.threemf import write_3mf

NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}


def test_write_3mf_stores_the_bodies_as_parts_of_one_object(tmp_path):
    cube = manifold3d.Manifold.cube([2, 3, 4])
    path = tmp_path / "tile.3mf"

    write_3mf(path, "tile", {"land": cube, "water": cube.translate([5, 0, 0])})

    with zipfile.ZipFile(path) as archive:
        assert {"[Content_Types].xml", "_rels/.rels"} <= set(archive.namelist())
        model = ET.fromstring(archive.read("3D/3dmodel.model"))  # noqa: S314
    assert model.get("unit") == "millimeter"
    meshes = {
        o.get("name"): o
        for o in model.iterfind(".//m:object", NS)
        if o.find("m:mesh", NS) is not None
    }
    assert set(meshes) == {"land", "water"}
    assert len(meshes["land"].findall(".//m:vertex", NS)) == 8
    assert len(meshes["land"].findall(".//m:triangle", NS)) == 12
    assert max(float(v.get("x")) for v in meshes["water"].iterfind(".//m:vertex", NS)) == 7.0
    # The slicer places one item, whose components are the two bodies.
    (item,) = model.findall("m:build/m:item", NS)
    parent = model.find(f".//m:object[@id='{item.get('objectid')}']", NS)
    part_ids = {c.get("objectid") for c in parent.iterfind("m:components/m:component", NS)}
    assert part_ids == {o.get("id") for o in meshes.values()}
