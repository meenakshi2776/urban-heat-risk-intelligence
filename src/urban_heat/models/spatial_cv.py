"""Spatial cross-validation. Neighbouring cells have alike temperatures (Moran's I about 0.74), so a random split lets a model
'see' the neighbours of every test cell. Here whole blocks of land are held out, and training cells close to the held-out
blocks are dropped as a buffer."""
import numpy as np
from scipy.ndimage import binary_dilation


def block_ids(row, col, block_cells):
    """One integer per square block of `block_cells` x `block_cells` cells."""
    br, bc = np.asarray(row) // block_cells, np.asarray(col) // block_cells
    return br * (bc.max() + 1) + bc


def assign_folds(blocks, n_folds=5, seed=0):
    """Give each block to a fold, trying to balance the number of cells per fold (largest blocks first)."""
    ids, counts = np.unique(blocks, return_counts=True)
    rng = np.random.default_rng(seed)
    order = np.lexsort((rng.random(len(ids)), -counts))
    load = np.zeros(n_folds)
    fold_of = {}
    for i in order:
        f = int(np.argmin(load))
        fold_of[ids[i]] = f
        load[f] += counts[i]
    return np.array([fold_of[b] for b in blocks])


def split(row, col, folds, buffer_cells):
    """Yield (train_index, test_index) for each fold. Training cells within `buffer_cells` of any test cell are removed."""
    row, col, folds = np.asarray(row), np.asarray(col), np.asarray(folds)
    r0, c0 = row.min(), col.min()
    shape = (row.max() - r0 + 1, col.max() - c0 + 1)
    for f in np.unique(folds):
        test = folds == f
        grid = np.zeros(shape, bool)
        grid[row[test] - r0, col[test] - c0] = True
        near = binary_dilation(grid, structure=np.ones((3, 3), bool), iterations=buffer_cells)[row - r0, col - c0]
        yield np.where(~test & ~near)[0], np.where(test)[0]


def random_split(n, n_folds=5, seed=0):
    """Ordinary random folds, only used to show how much they overstate accuracy."""
    rng = np.random.default_rng(seed)
    f = rng.permutation(n) % n_folds
    for k in range(n_folds):
        yield np.where(f != k)[0], np.where(f == k)[0]
