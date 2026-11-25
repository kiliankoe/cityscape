"""The city-wide grid of print tiles."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class TileGrid:
    """Square tiles in map coordinates, counted from the south-west corner."""

    origin_e: float
    origin_n: float
    tile_m: float
    cols: int
    rows: int

    def bounds(self, col: int, row: int) -> tuple[float, float, float, float]:
        """Return (e_min, n_min, e_max, n_max) of a tile."""
        if not (0 <= col < self.cols and 0 <= row < self.rows):
            msg = f"tile x{col} y{row} is outside the {self.cols} x {self.rows} grid"
            raise IndexError(msg)
        e_min = self.origin_e + col * self.tile_m
        n_min = self.origin_n + row * self.tile_m
        return e_min, n_min, e_min + self.tile_m, n_min + self.tile_m

    def tile_at(self, e: float, n: float) -> tuple[int, int]:
        """Return (col, row) of the tile that contains a point."""
        col = math.floor((e - self.origin_e) / self.tile_m)
        row = math.floor((n - self.origin_n) / self.tile_m)
        if not (0 <= col < self.cols and 0 <= row < self.rows):
            msg = f"E {e}, N {n} is outside the grid"
            raise ValueError(msg)
        return col, row


def square_around(e: float, n: float, size_m: int) -> tuple[int, int, int, int]:
    """Return (e_min, n_min, e_max, n_max) of a square on whole meters centered on a point."""
    e_min, n_min = round(e - size_m / 2), round(n - size_m / 2)
    return e_min, n_min, e_min + size_m, n_min + size_m
