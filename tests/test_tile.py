import json

import manifold3d
import numpy as np
import pytest
import rasterio.transform
import rasterio.warp

from cityscape.tile import CLEARANCE_MM, WATER_INLAY_MM, near_bridge, tile_solids


def test_water_inlay_fills_its_pocket_and_tiles_leave_a_gap():
    # A flat tile of 30 x 30 mm with a pond well inside it.
    z_mm = np.full((31, 31), 6.0)
    pond = np.zeros((31, 31), dtype=bool)
    pond[10:20, 12:22] = True

    tile = tile_solids(z_mm, pond, 1.0)

    for solid in (tile.plain, tile.land, tile.water):
        assert solid.status() == manifold3d.Error.NoError
    x0, y0, _, x1, y1, _ = tile.land.bounding_box()
    assert (x0, y0, x1, y1) == pytest.approx(
        (CLEARANCE_MM, CLEARANCE_MM, 30 - CLEARANCE_MM, 30 - CLEARANCE_MM), abs=1e-4
    )
    # The inlay spans the pond, with ramps of one cell around the 9 x 9 mm of full depth.
    assert tile.water.bounding_box()[5] == pytest.approx(6.0, abs=1e-4)
    assert 81 * WATER_INLAY_MM * 0.99 < tile.water.volume() < 121 * WATER_INLAY_MM
    assert (tile.land ^ tile.water).volume() < 0.01
    assert tile.land.volume() + tile.water.volume() > tile.plain.volume()


def test_tile_without_water_has_one_body():
    tile = tile_solids(np.full((5, 5), 4.0), np.zeros((5, 5), dtype=bool), 1.0)

    assert tile.land is None
    assert tile.water is None
    assert tile.plain.volume() == pytest.approx((4 - 2 * CLEARANCE_MM) ** 2 * 4.0, rel=1e-4)


def test_near_bridge_marks_a_strip_along_road_and_rail_bridges_only(tmp_path):
    # Cell centers at E 411000 + col, N 5656100 - row. Three west-east lines of 60 m.
    def way(row, **tags):
        lon, lat = rasterio.warp.transform(
            "EPSG:25833", "EPSG:4326", [411020, 411080], [5656100 - row] * 2
        )
        nodes = [{"lat": la, "lon": lo} for lo, la in zip(lon, lat, strict=True)]
        return {"type": "way", "tags": {"bridge": "yes", **tags}, "geometry": nodes}

    ways = [way(50, highway="primary"), way(120, highway="path"), way(160, railway="razed")]
    path = tmp_path / "osm_bridges.json"
    path.write_text(json.dumps({"elements": ways}))
    transform = rasterio.transform.from_origin(410999.5, 5656100.5, 1, 1)

    near = near_bridge(path, transform, 100, 200)

    assert near[42:59, 20:81].all()
    assert not near[:38].any()
    assert not near[62:].any()
    assert not near[:, :8].any()
