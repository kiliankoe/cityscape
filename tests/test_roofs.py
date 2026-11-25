import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from cityscape.roofs import rasterize_roofs, read_roof_polygons


def surface(kind: str, *polygons: str) -> str:
    members = "".join(f"<gml:surfaceMember>{p}</gml:surfaceMember>" for p in polygons)
    return (
        f"<bldg:boundedBy><bldg:{kind}><bldg:lod2MultiSurface><gml:MultiSurface>{members}"
        f"</gml:MultiSurface></bldg:lod2MultiSurface></bldg:{kind}></bldg:boundedBy>"
    )


def polygon(exterior: str, interior: str | None = None) -> str:
    def ring(pos_list: str) -> str:
        return f"<gml:LinearRing><gml:posList>{pos_list}</gml:posList></gml:LinearRing>"

    hole = f"<gml:interior>{ring(interior)}</gml:interior>" if interior else ""
    return f"<gml:Polygon><gml:exterior>{ring(exterior)}</gml:exterior>{hole}</gml:Polygon>"


def test_read_roof_polygons_yields_the_rings_of_roof_faces_only(tmp_path):
    # A gable roof with two faces, one of them with a hole, plus a wall and the ground surface.
    roof = surface(
        "RoofSurface",
        polygon(
            "10 20 8  14 20 8\n  14 23 11 10 23 11 10 20 8",
            interior="11 21 9 11 22 10 13 22 10 11 21 9",
        ),
        polygon("10 26 8 10 23 11 14 23 11 14 26 8 10 26 8"),
    )
    wall = surface("WallSurface", polygon("10 20 0 14 20 0 14 20 8 10 20 8 10 20 0"))
    ground = surface("GroundSurface", polygon("10 20 0 10 26 0 14 26 0 14 20 0 10 20 0"))
    path = tmp_path / "building.gml"
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<core:CityModel xmlns:core="http://www.opengis.net/citygml/1.0"'
        ' xmlns:gml="http://www.opengis.net/gml"'
        ' xmlns:bldg="http://www.opengis.net/citygml/building/1.0">'
        f'<core:cityObjectMember><bldg:Building gml:id="b1">{wall}{roof}{ground}'
        "</bldg:Building></core:cityObjectMember></core:CityModel>"
    )

    polygons = sorted(
        ([ring.tolist() for ring in polygon] for polygon in read_roof_polygons(path)),
        key=lambda polygon: polygon[0],
    )

    assert polygons == [
        [
            [[10, 20, 8], [14, 20, 8], [14, 23, 11], [10, 23, 11], [10, 20, 8]],
            [[11, 21, 9], [11, 22, 10], [13, 22, 10], [11, 21, 9]],
        ],
        [[[10, 26, 8], [10, 23, 11], [14, 23, 11], [14, 26, 8], [10, 26, 8]]],
    ]


@given(
    shape=st.tuples(st.integers(1, 12), st.integers(1, 12)),
    cell=st.sampled_from([0.5, 1.0, 2.0]),
    origin=st.sampled_from([(0.0, 0.0), (411000.5, 5655000.5)]),
    plane=st.tuples(st.floats(50, 300), st.floats(-2, 2), st.floats(-2, 2)),
    ring_variant=st.tuples(st.booleans(), st.booleans()),
)
def test_rasterizing_a_sloped_roof_reproduces_its_plane(shape, cell, origin, plane, ring_variant):
    height, width = shape
    e_min, n_max = origin
    base, slope_e, slope_n = plane
    closed, clockwise = ring_variant

    def roof_height(e, n):
        return base + slope_e * (e - e_min) + slope_n * (n - n_max)

    # One rectangular roof that extends well beyond the raster on all sides.
    e0, e1 = e_min - 2 * cell, e_min + (width + 1) * cell
    n0, n1 = n_max - (height + 1) * cell, n_max + 2 * cell
    corners = [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]
    if clockwise:
        corners.reverse()
    if closed:
        corners.append(corners[0])
    ring = np.array([(e, n, roof_height(e, n)) for e, n in corners])

    out = rasterize_roofs([[ring]], e_min, n_max, width, height, cell)

    center = roof_height(
        e_min + np.arange(width)[None, :] * cell, n_max - np.arange(height)[:, None] * cell
    )
    range_over_cell = (abs(slope_e) + abs(slope_n)) * cell / 2
    assert out.shape == (height, width)
    assert (np.abs(out - center) <= range_over_cell + 1e-3).all()  # also fails on NaN
    # The highest point of the plane within a cell is never below its center.
    assert (out >= center - 1e-3).all()


def test_concave_roof_covers_only_its_own_footprint():
    # An L: a wide bar in the south and a tall bar in the west, with a notch in the north-east.
    ring = np.array(
        [
            (101.2, 201.2, 50.0),
            (107.8, 201.2, 50.0),
            (107.8, 204.8, 50.0),
            (104.8, 204.8, 50.0),
            (104.8, 207.8, 50.0),
            (101.2, 207.8, 50.0),
        ]
    )
    e = 100.0 + np.arange(10)[None, :]
    n = 209.0 - np.arange(10)[:, None]

    def centers_inside_l(margin):
        """Cell centers at least `margin` inside the L (negative: up to that far outside)."""
        west_east = (e > 101.2 + margin) & (e < 107.8 - margin)
        south_north = (n > 201.2 + margin) & (n < 207.8 - margin)
        notch = (e > 104.8 - margin) & (n > 204.8 - margin)
        return west_east & south_north & ~notch

    out = rasterize_roofs([[ring]], 100.0, 209.0, 10, 10)

    # Cells that straddle the outline may go either way.
    assert (out[centers_inside_l(0.5)] == 50.0).all()
    assert np.isnan(out[~centers_inside_l(-0.5)]).all()


@pytest.mark.parametrize("high_first", [True, False])
def test_highest_roof_wins_and_vertical_polygons_are_ignored(high_first):
    def flat(e0, n0, e1, n1, h):
        return np.array([(e0, n0, h), (e1, n0, h), (e1, n1, h), (e0, n1, h)])

    low = flat(-1.0, -1.0, 6.0, 6.0, 10.0)
    high = flat(1.3, 0.3, 3.7, 2.7, 20.0)
    wall = np.array([(0.0, 4.2, 0.0), (5.0, 4.2, 0.0), (5.0, 4.2, 99.0), (0.0, 4.2, 99.0)])
    polygons = [[high], [wall], [low]] if high_first else [[low], [wall], [high]]

    out = rasterize_roofs(iter(polygons), 0.0, 5.0, 6, 6)

    # Cell centers are at E = col and N = 5 - row.
    assert (out[3:5, 2:4] == 20.0).all()
    clear_of_high = np.ones((6, 6), dtype=bool)
    clear_of_high[2:6, 1:5] = False
    assert (out[clear_of_high] == 10.0).all()


def test_a_hole_in_a_roof_face_stays_open():
    # A flat roof around a courtyard.
    roof = np.array([(0.0, 0.0, 30.0), (9.0, 0.0, 30.0), (9.0, 9.0, 30.0), (0.0, 9.0, 30.0)])
    courtyard = np.array([(2.6, 2.6, 30.0), (2.6, 6.4, 30.0), (6.4, 6.4, 30.0), (6.4, 2.6, 30.0)])

    out = rasterize_roofs([[roof, courtyard]], 0.0, 9.0, 10, 10)

    assert np.isnan(out[3:7, 3:7]).all()
    assert (out[1:9, 1:3] == 30.0).all()
