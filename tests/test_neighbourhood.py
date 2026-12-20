import numpy as np

from urban_heat.features import neighbourhood as nb


def test_disk_is_symmetric_and_has_the_right_size():
    k = nb.disk(3)
    assert k.shape == (7, 7) and k[3, 3] == 1 and k[0, 0] == 0
    assert np.array_equal(k, k.T) and np.array_equal(k, k[::-1, ::-1])


def test_focal_mean_ignores_missing_cells_and_edges():
    g = np.full((9, 9), 2.0)
    g[4, 4] = np.nan
    out = nb.focal_mean(g, 2)
    assert np.allclose(out[np.isfinite(out)], 2.0)          # missing cell does not drag the average down
    assert np.isfinite(out[4, 4])                           # but the cell itself still gets a neighbourhood value
    assert np.isnan(nb.focal_mean(np.full((5, 5), np.nan), 1)).all()


def test_focal_mean_blurs_a_single_spike_correctly():
    g = np.zeros((11, 11)); g[5, 5] = 13.0
    assert abs(nb.focal_mean(g, 1)[5, 5] - 13 / 5) < 1e-9   # radius 1 disk has 5 cells


def test_distance_in_metres():
    m = np.zeros((5, 5), bool); m[2, 2] = True
    d = nb.distance_to(m)
    assert d[2, 2] == 0 and d[2, 4] == 600 and abs(d[0, 0] - 300 * 8**.5) < 1e-9
    assert np.isnan(nb.distance_to(np.zeros((3, 3), bool))).all()


def test_weighted_centre():
    w = np.zeros((5, 5)); w[1, 1] = 1; w[3, 3] = 1
    assert nb.weighted_centre(w, np.ones((5, 5), bool)) == (2.0, 2.0)
    assert nb.distance_from_point((3, 3), 1, 1)[1, 1] == 0
