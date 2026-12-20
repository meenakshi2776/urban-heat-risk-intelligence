import numpy as np
import pandas as pd

from urban_heat.analysis import eda


def test_block_bootstrap_interval_is_wider_than_cell_level_and_contains_r():
    rng = np.random.default_rng(0)
    n = 4000
    block = np.repeat(np.arange(40), n // 40)
    shared = np.repeat(rng.normal(size=40), n // 40)          # whole blocks move together
    x = shared + rng.normal(size=n) * 0.5
    y = 0.5 * shared + rng.normal(size=n)
    r, (low, high) = eda.block_bootstrap_r(x, y, block, n=500)
    assert low < r < high
    assert abs(r - np.corrcoef(x, y)[0, 1]) < 1e-9
    assert high - low > 0.1                                   # a naive per-cell interval would be about 0.05


def test_morans_i_high_for_smooth_low_for_noise():
    yy, xx = np.mgrid[:60, :60]
    smooth = np.sin(xx / 10) + np.cos(yy / 10)
    noise = np.random.default_rng(1).normal(size=(60, 60))
    assert eda.morans_i(smooth) > 0.9 and abs(eda.morans_i(noise)) < 0.1


def test_lag_correlation_decays():
    yy, xx = np.mgrid[:80, :80]
    grid = np.sin(xx / 6) * np.cos(yy / 6)
    lags = eda.lag_correlation(grid, [1, 5, 15])
    assert lags[1] > lags[5] > lags[15]


def test_relative_lst_removes_year_level():
    t = pd.DataFrame({"in_boundary": [True] * 4})
    for y in eda.YEARS:
        t[f"lst_{y}"] = np.array([0, 1, 2, 3.0]) + y        # a different level each year
    _, mean = eda.relative_lst(t)
    assert np.allclose(mean, [-1.5, -0.5, 0.5, 1.5])


def test_residual_and_population_groups():
    x = np.arange(100.0)
    y = 3 * x + 2
    assert np.allclose(eda.residual(y, x[:, None])[np.isfinite(y)], 0, atol=1e-8)
    g = eda.weighted_quantile_groups(x, np.ones(100), 10)
    assert g.min() == 1 and g.max() == 10 and (np.bincount(g)[1:] == 10).all()


def test_group_contrast_and_too_few_cells():
    v = np.concatenate([np.full(50, 10.0), np.full(50, 4.0)])
    a = np.arange(100) < 50
    assert eda.group_contrast(v, a, ~a) == 6.0
    assert np.isnan(eda.group_contrast(v, a, np.arange(100) < 10))
