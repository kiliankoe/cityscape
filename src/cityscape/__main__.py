"""Build print tiles of Dresden as 3MF files."""

import argparse
import re
import time
from pathlib import Path

import rasterio.warp

from cityscape.grid import square_around
from cityscape.threemf import write_3mf
from cityscape.tile import GRID, SCALE, build_tile

_TILE_RANGE = (
    f"x0 to x{GRID.cols - 1} from west to east, y0 to y{GRID.rows - 1} from south to north"
)


def main() -> None:
    """Build the tiles named on the command line."""
    parser = argparse.ArgumentParser(prog="python -m cityscape", description=__doc__)
    parser.add_argument("tiles", nargs="*", type=_tile, help=f"tiles such as x3y2: {_TILE_RANGE}")
    parser.add_argument("--all", action="store_true", help="all tiles of the grid")
    parser.add_argument(
        "--at",
        action="append",
        default=[],
        type=_tile_at,
        metavar="LAT,LON",
        help="the tile that contains this coordinate, for example 51.0519,13.7416; repeatable",
    )
    parser.add_argument(
        "--center",
        action="append",
        default=[],
        type=_lat_lon,
        metavar="LAT,LON",
        help="a square test piece centered on this coordinate, independent of the grid; repeatable",
    )
    parser.add_argument(
        "--size",
        type=int,
        choices=range(10, 201),
        default=100,
        metavar="MM",
        help="edge length of the --center pieces in millimeters, 10 to 200 (default: %(default)s)",
    )
    parser.add_argument(
        "--one-color",
        action="store_true",
        help="write a single body with recessed water for tiles that contain water, "
        "in place of the land with a separate water inlay",
    )
    parser.add_argument(
        "--no-trees",
        action="store_true",
        help="terrain, buildings and bridges only: leave out trees and whatever else stands "
        "on the ground, such as stalls and cranes; "
        "the files get the suffix _notrees",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/dresden"),
        help="directory with the city's downloads, see README (default: %(default)s)",
    )
    parser.add_argument(
        "--out", type=Path, default=Path("out"), help="output directory (default: %(default)s)"
    )
    args = parser.parse_args()

    every = [(col, row) for row in range(GRID.rows) for col in range(GRID.cols)] * args.all
    tiles = args.tiles + args.at + every
    areas = {f"tile_x{col}y{row}": GRID.bounds(col, row) for col, row in tiles}
    for lat, lon, e, n in args.center:
        # Five decimals resolve about 1 m, which is what the edges snap to.
        name = f"tile_{lat:.5f}_{lon:.5f}_{args.size}mm"
        areas[name] = square_around(e, n, round(args.size * SCALE / 1000))
    if not areas:
        parser.error("name at least one tile, a --center coordinate or --all")
    args.out.mkdir(parents=True, exist_ok=True)
    for area, bounds in areas.items():
        start = time.monotonic()
        name = area if not args.no_trees else f"{area}_notrees"
        try:
            tile = build_tile(bounds, args.data, trees=not args.no_trees)
        except OSError as error:
            parser.exit(1, f"cannot read the data under {args.data}: {error}\n")
        except ValueError as error:
            parser.exit(1, f"cannot build {name}, is it inside the city? {error}\n")
        if args.one_color or tile.land is None or tile.water is None:
            path = args.out / f"{name}.3mf"
            write_3mf(path, name, {name: tile.plain})
        else:
            path = args.out / f"{name}_water.3mf"
            write_3mf(path, name, {f"{name}_land": tile.land, f"{name}_water": tile.water})
        x0, y0, _, x1, y1, z1 = tile.plain.bounding_box()
        print(  # noqa: T201
            f"{path}: "
            f"{x1 - x0:.1f} x {y1 - y0:.1f} x {z1:.1f} mm, {tile.plain.volume() / 1000:.0f} cm³, "
            f"{tile.plain.num_tri()} triangles, {time.monotonic() - start:.0f} s"
        )


def _tile(name: str) -> tuple[int, int]:
    match = re.fullmatch(r"x(\d+)y(\d+)", name.lower())
    if match is None or not (int(match[1]) < GRID.cols and int(match[2]) < GRID.rows):
        msg = f"{name!r} is not a tile of the grid: {_TILE_RANGE}"
        raise argparse.ArgumentTypeError(msg)
    return int(match[1]), int(match[2])


def _lat_lon(lat_lon: str) -> tuple[float, float, float, float]:
    """Return latitude and longitude with their easting and northing."""
    try:
        lat, lon = (float(part) for part in lat_lon.split(","))
    except ValueError:
        msg = f"{lat_lon!r} is not a coordinate: give latitude,longitude such as 51.0519,13.7416"
        raise argparse.ArgumentTypeError(msg) from None
    (e,), (n,) = rasterio.warp.transform("EPSG:4326", "EPSG:25833", [lon], [lat])
    return lat, lon, e, n


def _tile_at(lat_lon: str) -> tuple[int, int]:
    _, _, e, n = _lat_lon(lat_lon)
    try:
        return GRID.tile_at(e, n)
    except ValueError:
        (w, e), (s, n) = rasterio.warp.transform(
            "EPSG:25833",
            "EPSG:4326",
            [GRID.origin_e, GRID.origin_e + GRID.cols * GRID.tile_m],
            [GRID.origin_n, GRID.origin_n + GRID.rows * GRID.tile_m],
        )
        msg = (
            f"{lat_lon!r} is not a coordinate inside the grid: give latitude,longitude "
            f"between about {s:.3f},{w:.3f} and {n:.3f},{e:.3f}"
        )
        raise argparse.ArgumentTypeError(msg) from None


if __name__ == "__main__":
    main()
