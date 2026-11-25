import pytest
from hypothesis import given
from hypothesis import strategies as st

from cityscape.grid import TileGrid, square_around


@st.composite
def grids_with_tile(draw):
    """A grid with integer-valued parameters (so edges are exact floats) and one of its tiles."""
    grid = TileGrid(
        origin_e=float(draw(st.integers(-1_000_000, 1_000_000))),
        origin_n=float(draw(st.integers(-1_000_000, 6_000_000))),
        tile_m=float(draw(st.integers(1, 500))),
        cols=draw(st.integers(1, 20)),
        rows=draw(st.integers(1, 20)),
    )
    col = draw(st.integers(0, grid.cols - 1))
    row = draw(st.integers(0, grid.rows - 1))
    return grid, col, row


# 0.0 puts the point on the tile's west/south edge, which it shares with its neighbor.
fractions = st.sampled_from([0.0, 0.25, 0.5, 0.75])


@given(grids_with_tile())
def test_bounds_are_tile_sized_squares_counted_from_the_south_west_corner(grid_tile):
    grid, col, row = grid_tile
    e_min = grid.origin_e + col * grid.tile_m
    n_min = grid.origin_n + row * grid.tile_m
    assert grid.bounds(col, row) == (e_min, n_min, e_min + grid.tile_m, n_min + grid.tile_m)


@given(grids_with_tile(), fractions, fractions)
def test_tile_at_finds_the_tile_whose_bounds_contain_the_point(grid_tile, frac_e, frac_n):
    grid, col, row = grid_tile
    e_min, n_min, _, _ = grid.bounds(col, row)
    point = (e_min + frac_e * grid.tile_m, n_min + frac_n * grid.tile_m)
    assert grid.tile_at(*point) == (col, row)


@pytest.mark.parametrize(
    ("e", "n"),
    [
        (130.0, 215.0),  # on the east outer edge
        (115.0, 220.0),  # on the north outer edge
        (99.9, 215.0),
        (115.0, 199.9),
    ],
)
def test_tile_at_rejects_points_outside_the_grid(e, n):
    grid = TileGrid(origin_e=100.0, origin_n=200.0, tile_m=10.0, cols=3, rows=2)
    with pytest.raises(ValueError):  # noqa: PT011
        grid.tile_at(e, n)


@pytest.mark.parametrize(("col", "row"), [(3, 0), (0, 2), (-1, 0), (0, -1)])
def test_bounds_rejects_tiles_outside_the_grid(col, row):
    grid = TileGrid(origin_e=100.0, origin_n=200.0, tile_m=10.0, cols=3, rows=2)
    with pytest.raises(IndexError):
        grid.bounds(col, row)


@given(
    st.floats(-1_000_000, 1_000_000),
    st.floats(-1_000_000, 6_000_000),
    st.integers(1, 5000),
)
def test_square_around_is_a_whole_meter_square_centered_on_the_point(e, n, size_m):
    bounds = square_around(e, n, size_m)
    e_min, n_min, e_max, n_max = bounds
    assert all(type(value) is int for value in bounds)
    assert (e_max - e_min, n_max - n_min) == (size_m, size_m)
    # Whole-meter edges put the center of an odd-sized square on a half meter.
    assert abs((e_min + e_max) / 2 - e) <= 0.5
    assert abs((n_min + n_max) / 2 - n) <= 0.5
