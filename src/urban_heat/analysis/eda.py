"""Exploratory statistics on the 300 m cell table. Every function takes plain arrays."""
import numpy as np
import pandas as pd

YEARS = list(range(2014, 2027))


def relative_lst(table, min_years=10):
    """Each cell's temperature minus that year's median over boundary cells, averaged over years.
    This removes the effect of which dates happened to be observed in a year."""
    inside = table[table.in_boundary]
    rel = pd.DataFrame({y: table[f"lst_{y}"] - inside[f"lst_{y}"].median() for y in YEARS})
    mean = rel.mean(axis=1)
    mean[rel.notna().sum(axis=1) < min_years] = np.nan
    return rel, mean


def block_bootstrap_r(x, y, block, n=2000, seed=0):
    """Pearson r with a 95 percent interval, resampling whole spatial blocks (not single cells).
    Neighbouring cells are alike, so resampling cells one at a time would give an interval far too narrow."""
    ok = np.isfinite(x) & np.isfinite(y)
    df = pd.DataFrame({"b": block[ok], "n": 1, "sx": x[ok], "sy": y[ok],
                       "sxx": x[ok] ** 2, "syy": y[ok] ** 2, "sxy": x[ok] * y[ok]})
    g = df.groupby("b").sum().to_numpy()

    def r_from(s):
        n_, sx, sy, sxx, syy, sxy = s
        cov = sxy / n_ - sx * sy / n_**2
        return cov / np.sqrt((sxx / n_ - (sx / n_) ** 2) * (syy / n_ - (sy / n_) ** 2))

    rng = np.random.default_rng(seed)
    draws = [r_from(g[rng.integers(0, len(g), len(g))].sum(axis=0)) for _ in range(n)]
    return r_from(g.sum(axis=0)), tuple(np.percentile(draws, [2.5, 97.5]))


def morans_i(grid):
    """Moran's I with neighbours sharing an edge (rook). NaN cells are ignored."""
    z = grid - np.nanmean(grid)
    valid = np.isfinite(z)
    z0 = np.where(valid, z, 0.0)
    num = w = 0.0
    for a, b, va, vb in [(z0[:, :-1], z0[:, 1:], valid[:, :-1], valid[:, 1:]),
                         (z0[:-1], z0[1:], valid[:-1], valid[1:])]:
        both = va & vb
        num += 2 * (a * b)[both].sum()
        w += 2 * both.sum()
    return (valid.sum() / w) * num / (z0**2).sum()


def lag_correlation(grid, lags):
    """Correlation between cells that are `lag` cells apart (along rows and columns)."""
    out = {}
    for lag in lags:
        pairs = []
        for a, b in [(grid[:, :-lag], grid[:, lag:]), (grid[:-lag], grid[lag:])]:
            ok = np.isfinite(a) & np.isfinite(b)
            pairs.append(np.column_stack([a[ok], b[ok]]))
        p = np.vstack(pairs)
        out[lag] = float(np.corrcoef(p[:, 0], p[:, 1])[0, 1])
    return out


def residual(y, controls):
    """Part of y not explained by a straight-line fit on the controls."""
    ok = np.isfinite(y) & np.all(np.isfinite(controls), axis=1)
    design = np.column_stack([np.ones(ok.sum()), controls[ok]])
    beta, *_ = np.linalg.lstsq(design, y[ok], rcond=None)
    out = np.full(len(y), np.nan)
    out[ok] = y[ok] - design @ beta
    return out


def weighted_quantile_groups(values, weights, groups=10):
    """Assign each value to an equal-population group (1 = lowest), weighting by people."""
    ok = np.isfinite(values)
    order = np.argsort(values[ok])
    w = weights[ok][order]
    before = (np.cumsum(w) - w) / w.sum()          # share of people in lower-valued cells
    grp = np.empty(ok.sum(), int)
    grp[order] = np.minimum((before * groups).astype(int), groups - 1) + 1
    out = np.zeros(len(values), int)
    out[ok] = grp
    return out


def group_contrast(values, mask_a, mask_b):
    """Median of group A minus median of group B, from the same set of cells and dates."""
    a, b = values[mask_a & np.isfinite(values)], values[mask_b & np.isfinite(values)]
    if len(a) < 30 or len(b) < 30:
        return np.nan
    return float(np.median(a) - np.median(b))
