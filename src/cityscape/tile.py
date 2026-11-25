"""Build one print tile from the city's data."""

import json
import math
from dataclasses import dataclass
from itertools import chain
from pathlib import Path

import manifold3d
import numpy as np
import rasterio
import rasterio.features
import rasterio.transform
import rasterio.warp
import rasterio.windows
from scipy import ndimage

from cityscape.grid import TileGrid
from cityscape.roofs import rasterize_roofs, read_roof_polygons
from cityscape.solid import heightfield_solid, to_print_mm
from cityscape.surface import combine, fill_missing, river_mask

GRID = TileGrid(origin_e=406000, origin_n=5652500, tile_m=1500, cols=8, rows=6)
SCALE = 7500
# One datum and base for all tiles, so that neighbors meet at the same height.
# The lowest terrain in the grid is 101 m.
DATUM_M = 100.0
BASE_MM = 3.0
# Depth of the step that sets water apart in a single-color print.
WATER_RECESS_MM = 0.4
# Thickness of the separate water body for a two-color print.
WATER_INLAY_MM = 1.2
# Gap left on each side so that printing tolerances do not push the grid apart.
CLEARANCE_MM = 0.1
# Deviation allowed when merging near-coplanar triangles, far below a print layer.
SIMPLIFY_MM = 0.01

# Context around the tile for the filters and for telling bridges from ships.
_MARGIN_M = 300
# Half the width of the strip along a bridge line in which a surface without trees takes the
# surface model. Wide bridges are mapped as several lines, one per carriageway or track.
_BRIDGE_REACH_M = 10
_FOREST_WAYS = frozenset({"path", "track", "steps"})
# Rivers besides the Elbe that are wide enough to print as water, by the start of their name.
_RIVERS = ("Vereinigte Weißeritz",)
_SHEET_M = 2000
_CELL_M = 1.0


@dataclass(frozen=True)
class Tile:
    """The solids of one tile, in print millimeters."""

    plain: manifold3d.Manifold
    """Single body with water recessed."""
    land: manifold3d.Manifold | None
    """Body with a pocket for the water inlay, None for a tile without water."""
    water: manifold3d.Manifold | None
    """The water inlay that fills the pocket."""


Bounds = tuple[float, float, float, float]
"""(e_min, n_min, e_max, n_max) in whole meters of EPSG:25833."""


def build_tile(bounds: Bounds, data: Path, *, trees: bool = True) -> Tile:
    """Build the solids of an area from the downloads under `data`.

    Without `trees`, the surface model is used for bridges only.
    """
    z_mm, open_water = tile_surface(bounds, data, trees=trees)
    return tile_solids(z_mm, open_water, _CELL_M * 1000 / SCALE)


def tile_solids(z_mm: np.ndarray, open_water: np.ndarray, cell_mm: float) -> Tile:
    """Build the solids of a tile from its print heights and its mask of open water."""
    size_x, size_y = (z_mm.shape[1] - 1) * cell_mm, (z_mm.shape[0] - 1) * cell_mm

    def finish(solid: manifold3d.Manifold) -> manifold3d.Manifold:
        # Shrinking by a fraction of a percent keeps the edge profiles of neighbors identical,
        # which cutting the sides off would not.
        shrunk = solid.scale([1 - 2 * CLEARANCE_MM / size_x, 1 - 2 * CLEARANCE_MM / size_y, 1])
        return shrunk.translate([CLEARANCE_MM, CLEARANCE_MM, 0]).simplify(SIMPLIFY_MM)

    plain = finish(heightfield_solid(z_mm - WATER_RECESS_MM * open_water, cell_mm))
    if not open_water.any():
        return Tile(plain, None, None)
    land = heightfield_solid(z_mm - WATER_INLAY_MM * open_water, cell_mm)
    # Subtract before simplifying: the two solids then differ in the water cells only.
    inlay = heightfield_solid(z_mm, cell_mm) - land
    return Tile(plain, finish(land), finish(inlay))


def tile_surface(
    bounds: Bounds, data: Path, *, trees: bool = True
) -> tuple[np.ndarray, np.ndarray]:
    """Return the print heights of an area in millimeters and its mask of open water."""
    e_min, n_min, e_max, n_max = bounds
    west, south = e_min - _MARGIN_M, n_min - _MARGIN_M
    east, north = e_max + _MARGIN_M, n_max + _MARGIN_M
    # Cell centers lie on whole meters, so the window includes both edges of the tile.
    width = round((east - west) / _CELL_M) + 1
    height = round((north - south) / _CELL_M) + 1
    transform = rasterio.transform.from_origin(
        west - _CELL_M / 2, north + _CELL_M / 2, _CELL_M, _CELL_M
    )

    dgm = _read_raster(data / "dgm1/DGM1.tif", transform, width, height)
    dom = _read_raster(data / "dom1/DOM1.tif", transform, width, height)
    sheets = _sheets(data / "lod2/citygml", west, south, east, north)
    polygons = chain.from_iterable(read_roof_polygons(sheet) for sheet in sheets)
    roofs = rasterize_roofs(polygons, west, north, width, height, _CELL_M)
    water = _water_mask(data / "vector", transform, width, height)
    water |= river_mask(_river_lines(data / "vector/streams.json", transform, width, height), dgm)

    bridges = (
        None if trees else near_bridge(data / "vector/osm_bridges.json", transform, width, height)
    )

    surface = combine(dgm, dom, roofs, water, objects_within=bridges)
    # Water that stayed at terrain height carries no bridge. The opening drops slivers that
    # are too narrow to print, such as the gaps between the decks of a bridge.
    open_water = ndimage.binary_opening(
        water & (surface == dgm) & np.isnan(roofs), structure=np.ones((3, 3))
    )

    margin = round(_MARGIN_M / _CELL_M)
    crop = (slice(margin, -margin), slice(margin, -margin))
    return to_print_mm(surface[crop], SCALE, DATUM_M, BASE_MM), open_water[crop]


def _read_raster(path: Path, transform: rasterio.Affine, width: int, height: int) -> np.ndarray:
    with rasterio.open(path) as source:
        bounds = rasterio.transform.array_bounds(height, width, transform)
        window = rasterio.windows.from_bounds(*bounds, source.transform)
        a = source.read(1, window=window, boundless=True, fill_value=0).astype(float)
    if a.shape != (height, width):
        msg = f"{path} is not a 1 m raster on whole meters"
        raise ValueError(msg)
    return fill_missing(a)


def _sheets(directory: Path, west: float, south: float, east: float, north: float) -> list[Path]:
    """Return the LoD2 sheets that overlap the area. Sheets without buildings have no file."""
    if not directory.is_dir():
        raise FileNotFoundError(directory)
    km = _SHEET_M // 1000
    easts = range(math.floor(west / _SHEET_M) * km, math.ceil(east / _SHEET_M) * km, km)
    norths = range(math.floor(south / _SHEET_M) * km, math.ceil(north / _SHEET_M) * km, km)
    candidates = (directory / f"LoD2_33_{e}_{n}_2_SN_dd.gml" for e in easts for n in norths)
    return [path for path in candidates if path.exists()]


def _water_mask(directory: Path, transform: rasterio.Affine, width: int, height: int) -> np.ndarray:
    shapes = [
        feature["geometry"]
        for name in ("elbe.json", "standing_water.json")
        for feature in json.loads((directory / name).read_text())["features"]
    ]
    return rasterio.features.rasterize(shapes, (height, width), transform=transform).astype(bool)


def _river_lines(path: Path, transform: rasterio.Affine, width: int, height: int) -> np.ndarray:
    """Rasterize the center lines of the rivers in the city's layer of streams."""
    lines = [
        feature["geometry"]
        for feature in json.loads(path.read_text())["features"]
        # Piped sections have no water surface.
        if feature["properties"]["gewna"].startswith(_RIVERS)
        and feature["properties"]["rohr_erl"] != "verrohrt"
    ]
    return rasterio.features.rasterize(lines, (height, width), transform=transform).astype(bool)


def near_bridge(path: Path, transform: rasterio.Affine, width: int, height: int) -> np.ndarray:
    """Mark the cells along the bridge lines of an Overpass answer from OpenStreetMap."""
    lines = []
    for way in json.loads(path.read_text())["elements"]:
        tags = way["tags"]
        # Footbridges in the woods lie below the 2 m threshold, so the strip around them
        # would only pick up the canopy. Razed bridges no longer exist.
        if tags.get("highway") in _FOREST_WAYS or "razed" in (tags["bridge"], tags.get("railway")):
            continue
        lon, lat = zip(*((node["lon"], node["lat"]) for node in way["geometry"]), strict=True)
        e, n = rasterio.warp.transform("EPSG:4326", "EPSG:25833", lon, lat)
        lines.append({"type": "LineString", "coordinates": list(zip(e, n, strict=True))})
    on_line = rasterio.features.rasterize(lines, (height, width), transform=transform)
    return ndimage.distance_transform_edt(on_line == 0) <= _BRIDGE_REACH_M / _CELL_M
