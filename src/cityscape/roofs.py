"""Roof faces of a CityGML LoD2 model as a height raster."""

from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path

import numpy as np
from lxml import etree

_GML = "{http://www.opengis.net/gml}"
_BLDG = "{http://www.opengis.net/citygml/building/1.0}"

# Sample points per cell and axis. A roof counts for a cell if it covers one of them.
_SUBSAMPLES = 2

Polygon = Sequence[np.ndarray]
"""The rings of a face as (n, 3) arrays of E, N, H: the exterior first, then any holes."""


def read_roof_polygons(path: Path) -> Iterator[Polygon]:
    """Yield every roof face of a CityGML 1.0 file."""
    for _, surface in etree.iterparse(path, tag=_BLDG + "RoofSurface"):
        for polygon in surface.iter(_GML + "Polygon"):
            # The exterior comes first in document order.
            yield [
                np.array(pos_list.text.split(), dtype=float).reshape(-1, 3)
                for pos_list in polygon.iter(_GML + "posList")
            ]
        surface.clear()


def rasterize_roofs(  # noqa: PLR0913, PLR0917
    polygons: Iterable[Polygon],
    e_min: float,
    n_max: float,
    width: int,
    height: int,
    cell: float = 1.0,
) -> np.ndarray:
    """Return the highest roof height per cell, NaN where no roof covers the cell.

    Cell [r, c] has its center at (e_min + c * cell, n_max - r * cell).
    """
    sub = np.full((height * _SUBSAMPLES, width * _SUBSAMPLES), -np.inf)
    for polygon in polygons:
        # Subsample coordinates: x to the east, y to the south, sample i at i + 0.5.
        # Shifting to the raster origin first keeps precision at UTM magnitudes.
        rings = [
            (
                (ring[:, 0] - e_min) / cell * _SUBSAMPLES + _SUBSAMPLES / 2,
                (n_max - ring[:, 1]) / cell * _SUBSAMPLES + _SUBSAMPLES / 2,
            )
            for ring in polygon
        ]
        x, y = rings[0]
        exterior = polygon[0]
        c0, c1 = max(0, int(np.floor(x.min()))), min(sub.shape[1], int(np.ceil(x.max())))
        r0, r1 = max(0, int(np.floor(y.min()))), min(sub.shape[0], int(np.ceil(y.max())))
        if c0 >= c1 or r0 >= r1:
            continue
        plane = _plane(x, y, exterior[:, 2] - exterior[0, 2])
        if plane is None:
            continue
        slope_x, slope_y = plane
        px = np.arange(c0, c1)[None, :] + 0.5
        py = np.arange(r0, r1)[:, None] + 0.5
        roof = exterior[0, 2] + slope_x * (px - x[0]) + slope_y * (py - y[0])
        # Even-odd over all rings: a point inside a hole is inside two rings.
        inside = np.zeros(roof.shape, dtype=bool)
        for ring_x, ring_y in rings:
            inside ^= _inside(ring_x, ring_y, px, py)
        block = sub[r0:r1, c0:c1]
        np.maximum(block, np.where(inside, roof, -np.inf), out=block)
    cells = sub.reshape(height, _SUBSAMPLES, width, _SUBSAMPLES).max(axis=(1, 3))
    return np.where(np.isfinite(cells), cells, np.nan)


def _plane(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> tuple[float, float] | None:
    """Return dz/dx and dz/dy of the ring's plane, None for a vertical or degenerate ring."""
    xn, yn, zn = np.roll(x, -1), np.roll(y, -1), np.roll(z, -1)
    # Newell's method gives the normal of a polygon that is only approximately planar.
    normal_x = ((y - yn) * (z + zn)).sum()
    normal_y = ((z - zn) * (x + xn)).sum()
    normal_z = ((x - xn) * (y + yn)).sum()
    if abs(normal_z) < 1e-9 * max(abs(normal_x), abs(normal_y), 1.0):
        return None
    return -normal_x / normal_z, -normal_y / normal_z


def _inside(x: np.ndarray, y: np.ndarray, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    """Even-odd test of the points (px, py) against the ring (x, y)."""
    inside = np.zeros((py.shape[0], px.shape[1]), dtype=bool)
    for x1, y1, x2, y2 in zip(x, y, np.roll(x, -1), np.roll(y, -1), strict=True):
        if y1 == y2:
            continue
        crosses = (y1 > py) != (y2 > py)
        x_cross = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
        inside ^= crosses & (px < x_cross)
    return inside
