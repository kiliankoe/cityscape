"""Closed solids from height rasters."""

import manifold3d
import numpy as np


def to_print_mm(height_m: np.ndarray, scale: float, datum_m: float, base_mm: float) -> np.ndarray:
    """Convert heights in meters to print heights in millimeters above the tile's underside."""
    z_mm = (height_m - datum_m) * 1000 / scale + base_mm
    if z_mm.min() <= 0:
        msg = f"lowest point is {z_mm.min():.2f} mm, the datum is too high or the base too thin"
        raise ValueError(msg)
    return z_mm


def heightfield_solid(z_mm: np.ndarray, cell_mm: float) -> manifold3d.Manifold:
    """Return the solid between z = 0 and the raster, with x to the east and y to the north."""
    rows, cols = z_mm.shape
    if rows < 2 or cols < 2:
        msg = f"raster of {rows} x {cols} cells has no area"
        raise ValueError(msg)
    if z_mm.min() <= 0:
        msg = "raster reaches the underside of the solid"
        raise ValueError(msg)

    index = np.arange(rows * cols).reshape(rows, cols)
    r, c = np.indices(z_mm.shape)
    top = np.column_stack([c.ravel() * cell_mm, (rows - 1 - r.ravel()) * cell_mm, z_mm.ravel()])
    nw, ne = index[:-1, :-1].ravel(), index[:-1, 1:].ravel()
    sw, se = index[1:, :-1].ravel(), index[1:, 1:].ravel()
    top_faces = np.concatenate([np.column_stack([nw, sw, se]), np.column_stack([nw, se, ne])])

    # The outline, counterclockwise seen from above, starting in the south-west.
    ring = np.concatenate([index[-1, :-1], index[:0:-1, -1], index[0, :0:-1], index[:-1, 0]])
    bottom = top[ring] * (1, 1, 0)
    center = np.array([[(cols - 1) * cell_mm / 2, (rows - 1) * cell_mm / 2, 0]])
    below = rows * cols + np.arange(len(ring))
    ring_next, below_next = np.roll(ring, -1), np.roll(below, -1)
    side_faces = np.concatenate(
        [
            np.column_stack([below, below_next, ring_next]),
            np.column_stack([below, ring_next, ring]),
        ]
    )
    center_index = np.full(len(ring), rows * cols + len(ring))
    bottom_faces = np.column_stack([center_index, below_next, below])

    mesh = manifold3d.Mesh(
        vert_properties=np.concatenate([top, bottom, center]).astype(np.float32),
        tri_verts=np.concatenate([top_faces, side_faces, bottom_faces]).astype(np.uint32),
    )
    return manifold3d.Manifold(mesh)
