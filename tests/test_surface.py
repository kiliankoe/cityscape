import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra.numpy import array_shapes, arrays

from cityscape.surface import bridge_mask, combine, fill_missing, river_mask

raster_shapes = array_shapes(min_dims=2, max_dims=2, min_side=1, max_side=12)
missing_values = st.sampled_from([np.nan, 0.0, -3.0, 1e31, np.inf])


@given(st.data())
def test_fill_missing_copies_the_nearest_valid_cell(data):
    shape = data.draw(raster_shapes)
    missing = data.draw(arrays(bool, shape).filter(lambda m: not m.all()))
    # Every valid cell has its own value, so the result tells which cell a value came from.
    a = np.arange(1.0, missing.size + 1).reshape(shape)
    a[missing] = data.draw(arrays(float, int(missing.sum()), elements=missing_values))
    original = a.copy()

    out = fill_missing(a)

    np.testing.assert_array_equal(a, original)
    np.testing.assert_array_equal(out[~missing], original[~missing])
    valid_cells = np.argwhere(~missing)
    for r, c in np.argwhere(missing):
        distance = np.hypot(valid_cells[:, 0] - r, valid_cells[:, 1] - c)
        nearest = valid_cells[np.isclose(distance, distance.min())]
        assert out[r, c] in original[nearest[:, 0], nearest[:, 1]]


def test_fill_missing_rejects_a_raster_without_valid_cells():
    with pytest.raises(ValueError):  # noqa: PT011
        fill_missing(np.array([[np.nan, 0.0], [-1.0, 1e31]]))


@pytest.mark.parametrize(("min_region_cells", "is_bridge"), [(20, True), (25, False)])
def test_bridge_mask_marks_only_groups_that_separate_two_large_water_regions(
    min_region_cells, is_bridge
):
    # A river from west to east, crossed by a bridge that continues on both banks. The bridge
    # leaves 24 water cells in the west, where a ship lies, and 25 in the east.
    water = np.zeros((9, 11), dtype=bool)
    water[2:7, :] = True
    raised = np.zeros((9, 11), dtype=bool)
    raised[:, 5] = True
    raised[4, 2] = True

    expected = np.zeros((9, 11), dtype=bool)
    expected[2:7, 5] = is_bridge
    np.testing.assert_array_equal(bridge_mask(water, raised, min_region_cells), expected)


def test_bridge_mask_marks_parallel_bridges_with_a_narrow_gap_between_them():
    # Two bridges side by side enclose a strip of water that is too small to count as a region.
    water = np.zeros((30, 40), dtype=bool)
    water[5:25, :] = True
    raised = np.zeros((30, 40), dtype=bool)
    raised[:, 15:18] = True
    raised[:, 20:23] = True

    np.testing.assert_array_equal(bridge_mask(water, raised, 100), water & raised)


@st.composite
def layers(draw):
    shape = draw(raster_shapes)
    dgm = draw(arrays(float, shape, elements=st.floats(100, 120)))
    objects = draw(arrays(float, shape, elements=st.sampled_from([0.0, 0.5, 1.9, 2.5, 8.0, 20.0])))
    roof_heights = st.sampled_from([np.nan, np.nan, 90.0, 115.0, 140.0])
    roofs = draw(arrays(float, shape, elements=roof_heights))
    water = draw(arrays(bool, shape))
    return dgm, dgm + objects, roofs, water


@given(layers())
def test_combine_applies_the_rule_of_each_cell_class(layer_stack):
    dgm, dom, roofs, water = layer_stack

    out = combine(dgm, dom, roofs, water)

    assert out.shape == dgm.shape
    assert (out >= dgm).all()  # also fails on NaN
    building = ~np.isnan(roofs)
    np.testing.assert_array_equal(out[building], np.maximum(roofs, dgm)[building])
    # The rasters are too small for a bridge, so all water is terrain.
    raised = dom - dgm > 2.0
    terrain = ~building & (water | ~raised)
    np.testing.assert_array_equal(out[terrain], dgm[terrain])
    # Objects are smoothed within their surroundings, or dropped to the terrain as noise.
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(dom, 3, mode="edge"), (7, 7))
    in_local_range = (out >= windows.min(axis=(2, 3)) - 0.05) & (
        out <= windows.max(axis=(2, 3)) + 0.05
    )
    objects = ~building & ~water & raised
    assert (in_local_range | (out == dgm))[objects].all()


@pytest.mark.parametrize(
    ("object_height", "options", "kept"),
    [
        (10.0, {}, True),
        (1.5, {}, False),
        (1.5, {"min_object_height": 1.0}, True),
    ],
)
def test_combine_keeps_objects_above_the_minimum_height(object_height, options, kept):
    dgm = np.full((15, 15), 100.0)
    dom = dgm.copy()
    dom[3:12, 3:12] += object_height
    nothing = np.zeros((15, 15), dtype=bool)

    out = combine(dgm, dom, np.full((15, 15), np.nan), nothing, **options)

    # The center is far enough from the object's rim for light smoothing to leave it alone.
    assert out[7, 7] == pytest.approx(100.0 + object_height if kept else 100.0, abs=0.01)
    assert (out[~(dom > dgm)] == 100.0).all()


def test_combine_drops_single_cells_and_smooths_spikes():
    dgm = np.full((15, 15), 100.0)
    dom = dgm.copy()
    dom[2, 2] = 106.0  # a pole
    dom[6:12, 6:12] = 110.0  # a tree
    dom[8, 8] = 125.0  # a spike in its crown
    nothing = np.zeros((15, 15), dtype=bool)

    out = combine(dgm, dom, np.full((15, 15), np.nan), nothing)

    assert out[2, 2] == 100.0
    assert out[8, 8] == 110.0


def test_combine_keeps_bridges_over_water_but_not_ships():
    shape = (40, 60)
    dgm = np.full(shape, 100.0)
    dom = dgm + 0.5
    water = np.zeros(shape, dtype=bool)
    water[5:35, :] = True  # a river from west to east
    bridge = np.zeros(shape, dtype=bool)
    bridge[:, 28:32] = True  # leaves 840 water cells on either side
    dom[bridge] = 108.0
    dom[18:20, 10:13] = 105.0  # a ship

    out = combine(dgm, dom, np.full(shape, np.nan), water)

    assert (out[water & bridge] == 108.0).all()
    assert (out[water & ~bridge] == 100.0).all()


def test_combine_restricts_only_objects_on_land_to_objects_within():
    shape = (60, 60)
    dgm = np.full(shape, 100.0)
    dom = dgm + 0.5
    water = np.zeros(shape, dtype=bool)
    water[25:55, :] = True  # a river from west to east
    bridge = np.zeros(shape, dtype=bool)
    bridge[:, 28:32] = True  # continues on both banks, leaves 840 water cells on either side
    dom[bridge] = 108.0
    dom[5:11, 5:11] = 110.0  # a tree
    dom[5:11, 45:51] = 112.0  # a bridge on land
    roofs = np.full(shape, np.nan)
    roofs[15:20, 10:15] = 120.0
    within = np.zeros(shape, dtype=bool)
    within[3:13, 43:53] = True  # around the bridge on land only

    out = combine(dgm, dom, roofs, water, objects_within=within)

    building = ~np.isnan(roofs)
    # The rim of the bridge on land is subject to smoothing.
    assert (out[6:10, 46:50] == 112.0).all()
    assert (out[building] == 120.0).all()
    assert (out[water & bridge] == 108.0).all()
    assert (out[~within & ~building & ~(water & bridge)] == 100.0).all()


def test_river_mask_follows_the_water_level_up_to_the_banks_and_the_reach():
    # A river from west to east whose water level falls by 2 m. All low ground lies at the water
    # level of its column, everything else 1 m above it.
    shape = (50, 40)
    level = np.broadcast_to(100.0 - 0.05 * np.arange(40), shape)
    line = np.zeros(shape, dtype=bool)
    line[20, :] = True
    low = np.zeros(shape, dtype=bool)
    low[15:45, :] = True  # the river, with a basin in the south that extends beyond the reach
    low[7:12, 16:25] = True  # a pond behind a dike
    low[9:15, 32:34] = True  # a ditch into the river, too narrow to print
    dgm = np.where(low, level, level + 1.0)

    river = np.zeros(shape, dtype=bool)
    river[15:34, :] = True
    np.testing.assert_array_equal(river_mask(line, dgm, reach_cells=13.5), river)

    # A tolerance above the bank height leaves the reach as the only limit.
    in_reach = np.zeros(shape, dtype=bool)
    in_reach[7:34, :] = True
    np.testing.assert_array_equal(river_mask(line, dgm, reach_cells=13.5, tolerance=1.5), in_reach)


def test_river_mask_continues_across_a_weir():
    # A river from west to east, 7 cells wide between banks, that drops by 1.2 m at a weir.
    line = np.zeros((21, 40), dtype=bool)
    line[10, :] = True
    river = np.zeros((21, 40), dtype=bool)
    river[7:14, :] = True
    dgm = np.where(river, np.where(np.arange(40) < 20, 101.2, 100.0), 104.0)

    np.testing.assert_array_equal(river_mask(line, dgm), river)


def test_river_mask_is_empty_without_a_line():
    mask = river_mask(np.zeros((6, 8), dtype=bool), np.full((6, 8), 100.0))

    np.testing.assert_array_equal(mask, np.zeros((6, 8), dtype=bool))
