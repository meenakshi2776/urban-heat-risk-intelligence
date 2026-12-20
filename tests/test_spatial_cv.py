import numpy as np
from urban_heat.models import spatial_cv as cv


def grid(h=40, w=40):
    r, c = np.divmod(np.arange(h * w), w)
    return r, c


def test_blocks_hold_whole_squares():
    r, c = grid()
    b = cv.block_ids(r, c, 10)
    assert len(np.unique(b)) == 16
    assert len(set(b[(r < 10) & (c < 10)])) == 1


def test_every_block_in_one_fold_and_folds_balanced():
    r, c = grid()
    b = cv.block_ids(r, c, 10)
    f = cv.assign_folds(b, 4)
    for blk in np.unique(b):
        assert len(set(f[b == blk])) == 1
    assert np.bincount(f).min() == np.bincount(f).max() == 400


def test_train_never_touches_test_and_buffer_is_respected():
    r, c = grid()
    f = cv.assign_folds(cv.block_ids(r, c, 10), 4)
    for tr, te in cv.split(r, c, f, buffer_cells=3):
        assert not set(tr) & set(te)
        # every training cell is more than 3 cells (Chebyshev) from every test cell
        d = np.maximum(np.abs(r[tr][:, None] - r[te][None, :]), np.abs(c[tr][:, None] - c[te][None, :])).min(axis=1)
        assert d.min() > 3


def test_every_cell_is_tested_exactly_once():
    r, c = grid()
    f = cv.assign_folds(cv.block_ids(r, c, 10), 5)
    seen = np.concatenate([te for _, te in cv.split(r, c, f, 2)])
    assert sorted(seen) == list(range(len(r)))


def test_random_split_covers_all_once():
    seen = np.concatenate([te for _, te in cv.random_split(103, 5)])
    assert sorted(seen) == list(range(103))


def test_run_models_feature_sets_exclude_satellite_greenness_in_b():
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
    import pandas as pd, run_models as rm
    cols = ["nb1km_tree_cover", "nb1km_ndvi_winter", "nb3km_ndvi_monsoon", "dist_pop_centre_m"]
    fs = rm.feature_sets(pd.DataFrame(), "winter", cols)
    assert "ndvi_winter" in fs["A_with_satellite_greenness"] and "nb1km_ndvi_winter" in fs["A_with_satellite_greenness"]
    assert "nb3km_ndvi_monsoon" not in fs["A_with_satellite_greenness"]
    assert not any("ndvi" in c for c in fs["B_without_satellite_greenness"])
    assert "dist_pop_centre_m" not in fs["C_B_without_distance_to_centre"]
