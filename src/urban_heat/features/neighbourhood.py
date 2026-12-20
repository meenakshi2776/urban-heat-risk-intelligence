"""Features that describe a cell's surroundings. All work on (rows, cols) grids of 300 m cells."""
import numpy as np
from scipy import ndimage

CELL = 300


def disk(radius_cells):
    """Round window: 1 for cells within radius_cells of the centre."""
    n = np.arange(-radius_cells, radius_cells + 1)
    return ((n[:, None] ** 2 + n[None, :] ** 2) <= radius_cells**2).astype("float64")


def focal_mean(grid, radius_cells):
    """Average over a round window, ignoring empty (NaN) cells. Cells with no valid neighbour stay NaN.
    Near the edge of the grid the window simply uses fewer cells."""
    kernel = disk(radius_cells)
    valid = np.isfinite(grid)
    total = ndimage.convolve(np.where(valid, grid, 0.0), kernel, mode="constant", cval=0.0)
    count = ndimage.convolve(valid.astype("float64"), kernel, mode="constant", cval=0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0, total / count, np.nan)


def distance_to(mask):
    """Metres from each cell centre to the nearest centre of a cell where mask is True.
    NaN everywhere if nothing is True. Features outside the grid are unknown, so cells far from the
    nearest feature inside the grid are an upper bound for the true distance."""
    if not mask.any():
        return np.full(mask.shape, np.nan)
    return ndimage.distance_transform_edt(~mask) * CELL


def weighted_centre(weights, inside):
    """Row and column of the weighted centre of the cells flagged `inside`."""
    w = np.where(inside & np.isfinite(weights), weights, 0.0)
    rows, cols = np.indices(w.shape)
    return (rows * w).sum() / w.sum(), (cols * w).sum() / w.sum()


def distance_from_point(shape, row, col):
    rows, cols = np.indices(shape)
    return np.hypot(rows - row, cols - col) * CELL
