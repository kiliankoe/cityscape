"""Combine terrain, surface model, roofs and water into one height raster."""

import numpy as np
from scipy import ndimage

# Both "no data" markers of the city's GeoTIFFs: 0 and 3.4e38.
_MAX_VALID = 1e30


def fill_missing(a: np.ndarray) -> np.ndarray:
    """Return a copy in which missing cells take the value of the nearest valid cell."""
    missing = ~((a > 0) & (a <= _MAX_VALID))
    if missing.all():
        msg = "raster has no valid cell"
        raise ValueError(msg)
    nearest = ndimage.distance_transform_edt(missing, return_distances=False, return_indices=True)
    return a[tuple(nearest)]


def bridge_mask(water: np.ndarray, raised: np.ndarray, min_region_cells: int = 500) -> np.ndarray:
    """Mark raised groups of water cells that separate two large regions of open water."""
    regions, region_count = ndimage.label(water & ~raised)
    region_sizes = ndimage.sum_labels(np.ones_like(regions), regions, range(region_count + 1))
    large = region_sizes >= min_region_cells
    large[0] = False
    # Small regions join the groups around them, so that the water between two bridges close
    # to each other does not keep each of them from reaching both sides.
    groups, group_count = ndimage.label(water & ~large[regions])

    # Collect which large regions each group touches, looking at the four neighbors.
    touching = set()
    for group_part, region_part in (
        (groups[:, :-1], regions[:, 1:]),
        (groups[:, 1:], regions[:, :-1]),
        (groups[:-1, :], regions[1:, :]),
        (groups[1:, :], regions[:-1, :]),
    ):
        pairs = (group_part > 0) & large[region_part]
        touching.update(zip(group_part[pairs].tolist(), region_part[pairs].tolist(), strict=True))
    regions_per_group = np.bincount([group for group, _ in touching], minlength=group_count + 1)
    return (regions_per_group >= 2)[groups] & raised


def river_mask(
    line: np.ndarray, dgm: np.ndarray, *, reach_cells: float = 25, tolerance: float = 0.5
) -> np.ndarray:
    """Return the water area of a river from its center line.

    The terrain model is flat on water, so the area is the terrain near the line that lies at
    the height of the line there and is connected to the line.
    """
    distance, nearest = ndimage.distance_transform_edt(~line, return_indices=True)
    # The heights of the line a few cells up and down the river, so that the drop at a weir
    # does not cut the river in two.
    lowest = ndimage.minimum_filter(np.where(line, dgm, np.inf), size=11)[tuple(nearest)]
    highest = ndimage.maximum_filter(np.where(line, dgm, -np.inf), size=11)[tuple(nearest)]
    level = (dgm > lowest - tolerance) & (dgm < highest + tolerance)
    areas, _ = ndimage.label(level & (distance <= reach_cells))
    connected = np.isin(areas, np.unique(areas[line]))
    # The opening drops what is too narrow to print.
    return ndimage.binary_opening(connected, structure=np.ones((3, 3)))


def combine(  # noqa: PLR0913
    dgm: np.ndarray,
    dom: np.ndarray,
    roofs: np.ndarray,
    water: np.ndarray,
    *,
    min_object_height: float = 2.0,
    objects_within: np.ndarray | None = None,
) -> np.ndarray:
    """Return terrain with roofs, with trees and other objects, and with bridges over water.

    `objects_within` limits the objects on land to a mask, for example to the surroundings
    of bridges for a surface without trees.
    """
    building = ~np.isnan(roofs)
    raised = dom - dgm > min_object_height
    allowed = True if objects_within is None else objects_within
    # The opening drops poles and single noisy cells.
    objects = ndimage.binary_opening(
        raised & ~building & ~water & allowed, structure=np.ones((2, 2))
    )
    from_dom = objects | bridge_mask(water, raised)
    # The median removes vehicles and masts on bridges and noise in tree crowns.
    smoothed = np.maximum(ndimage.median_filter(dom, size=3, mode="nearest"), dgm)
    out = np.where(from_dom, smoothed, dgm)
    return np.where(building, np.fmax(roofs, dgm), out)
