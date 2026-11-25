import manifold3d
import numpy as np
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st
from hypothesis.extra.numpy import array_shapes, arrays

from cityscape.solid import heightfield_solid, to_print_mm

# Manifold stores vertices as float32.
MESH_TOLERANCE = 1e-3

print_rasters = arrays(
    float,
    array_shapes(min_dims=2, max_dims=2, min_side=2, max_side=8),
    elements=st.floats(0.5, 30.0, width=32),
)
cell_sizes = st.sampled_from([0.25, 0.5, 2.0])


def vertices(solid: manifold3d.Manifold) -> np.ndarray:
    return np.asarray(solid.to_mesh().vert_properties)[:, :3]


def test_to_print_mm_known_values():
    # 10 m above the datum at 1:1000 are 10 mm, on top of a 2 mm base.
    assert to_print_mm(np.array([[110.0]]), 1000.0, 100.0, 2.0) == pytest.approx(12.0)
    with pytest.raises(ValueError):  # noqa: PT011
        to_print_mm(np.array([[110.0, 100.0]]), 1000.0, 100.0, 0.0)


@settings(max_examples=50, deadline=None)
@given(print_rasters, cell_sizes)
def test_heightfield_solid_is_the_closed_volume_under_the_raster(z_mm, cell_mm):
    rows, cols = z_mm.shape

    solid = heightfield_solid(z_mm, cell_mm)

    assert solid.status() == manifold3d.Error.NoError
    assert solid.bounding_box() == pytest.approx(
        (0, 0, 0, (cols - 1) * cell_mm, (rows - 1) * cell_mm, z_mm.max()), abs=MESH_TOLERANCE
    )

    # The volume under a grid square depends on which diagonal splits it.
    nw, ne, sw, se = z_mm[:-1, :-1], z_mm[:-1, 1:], z_mm[1:, :-1], z_mm[1:, 1:]
    split_nw_se = (2 * (nw + se) + ne + sw) * cell_mm**2 / 6
    split_ne_sw = (2 * (ne + sw) + nw + se) * cell_mm**2 / 6
    slack = 1e-4 * split_nw_se.sum()
    assert np.minimum(split_nw_se, split_ne_sw).sum() - slack <= solid.volume()
    assert solid.volume() <= np.maximum(split_nw_se, split_ne_sw).sum() + slack


@settings(max_examples=50, deadline=None)
@given(print_rasters, cell_sizes, st.data())
def test_neighboring_solids_share_the_profile_of_their_common_edge(z_mm, cell_mm, data):
    assume(z_mm.shape[1] >= 3)
    seam = data.draw(st.integers(1, z_mm.shape[1] - 2))

    def edge_profile(solid, x):
        verts = vertices(solid)
        on_edge = np.isclose(verts[:, 0], x, atol=MESH_TOLERANCE) & (verts[:, 2] > MESH_TOLERANCE)
        return np.unique(verts[on_edge, 1:], axis=0)

    west = heightfield_solid(z_mm[:, : seam + 1], cell_mm)
    east = heightfield_solid(z_mm[:, seam:], cell_mm)

    np.testing.assert_array_equal(edge_profile(west, seam * cell_mm), edge_profile(east, 0.0))


@pytest.mark.parametrize(
    "z_mm",
    [
        np.array([[1.0, 1.0], [1.0, 0.0]]),
        np.ones((1, 5)),
        np.ones((5, 1)),
    ],
)
def test_heightfield_solid_rejects_unprintable_rasters(z_mm):
    with pytest.raises(ValueError, match=r"area|underside"):
        heightfield_solid(z_mm, 0.5)
