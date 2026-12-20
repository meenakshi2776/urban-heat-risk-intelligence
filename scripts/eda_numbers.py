"""Phase 5: compute every number quoted in docs/phase5_eda.md. Writes data/processed/eda_numbers.json"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from urban_heat.analysis import eda

H, W = 225, 234
t = pd.read_parquet(ROOT / "data/processed/cells.parquet")
raw = ROOT / "data/raw/landsat_years"
rel, t["lst_rel"] = eda.relative_lst(t)
t["ndvi_mean"] = t[[f"ndvi_{y}" for y in eda.YEARS]].mean(axis=1)
t.loc[t[[f"ndvi_{y}" for y in eda.YEARS]].notna().sum(axis=1) < 10, "ndvi_mean"] = np.nan
t["block"] = (t.row // 17) * 100 + (t.col // 17)          # 17 cells = 5.1 km
t["lc_other"] = 1 - t[["lc_built_up", "lc_cropland", "lc_grassland", "lc_tree_cover"]].sum(axis=1)
b = t[t.in_boundary & t.lst_rel.notna() & t.ndvi_mean.notna()].copy()
N = {"cells_used": int(len(b))}

# distribution
raw_mean = b[[f"lst_{y}" for y in eda.YEARS]].mean(axis=1)
N["lst_rel_percentiles_1_10_50_90_99"] = np.nanpercentile(b.lst_rel, [1, 10, 50, 90, 99]).round(2).tolist()
N["ndvi_percentiles_1_10_50_90_99"] = np.nanpercentile(b.ndvi_mean, [1, 10, 50, 90, 99]).round(3).tolist()
N["lst_2026_percentiles_1_50_99"] = np.nanpercentile(t[t.in_boundary].lst_2026, [1, 50, 99]).round(1).tolist()

# year by year, with the dates actually observed
yrs = []
for y in eda.YEARS:
    d = pd.to_datetime(np.load(raw / f"cells_{y}.npz")["dates"])
    v = t[t.in_boundary][f"lst_{y}"]
    yrs.append({"year": y, "median": round(v.median(), 2), "p25": round(v.quantile(.25), 2), "p75": round(v.quantile(.75), 2),
                "dates": len(d), "mean_day_of_year": round(float(np.mean(d.dayofyear)), 1)})
Y = pd.DataFrame(yrs); N["years"] = yrs
N["r_year_median_vs_mean_date"] = round(float(Y["median"].corr(Y.mean_day_of_year)), 2)

# temperature and vegetation
x, y = b.ndvi_mean.to_numpy(), b.lst_rel.to_numpy()
r, ci = eda.block_bootstrap_r(x, y, b.block.to_numpy(), n=2000)
N["ndvi_vs_lst_rel"] = {"pearson": round(r, 3), "ci95_block_bootstrap": [round(c, 3) for c in ci],
                        "spearman": round(float(b.ndvi_mean.corr(b.lst_rel, method="spearman")), 3),
                        "blocks": int(b.block.nunique())}
N["per_year_r_ndvi_lst"] = {int(yy): round(float(t[t.in_boundary][f"ndvi_{yy}"].corr(t[t.in_boundary][f"lst_{yy}"])), 2) for yy in eda.YEARS}
ctrl = b[["elev_mean", "elev_std", "lc_built_up", "lc_cropland", "lc_tree_cover", "lc_bare_sparse"]].to_numpy()
rx, ry = eda.residual(x, ctrl), eda.residual(y, ctrl)
ok = np.isfinite(rx) & np.isfinite(ry)
N["partial_r_ndvi_lst_after_elev_and_landcover"] = round(float(np.corrcoef(rx[ok], ry[ok])[0, 1]), 3)
N["r_lst_vs"] = {c: round(float(b.lst_rel.corr(b[c])), 3) for c in ["elev_mean", "elev_std", "lc_built_up", "lc_cropland", "lc_tree_cover", "lc_grassland", "lc_bare_sparse", "pop_density_2026"]}
bins = pd.cut(b.ndvi_mean, [-1, .15, .2, .25, .3, .35, .4, .45, .5, 1])
N["lst_rel_by_ndvi_bin"] = {str(k): {"n": int(len(g)), "median": round(g.lst_rel.median(), 2), "p10": round(g.lst_rel.quantile(.1), 2), "p90": round(g.lst_rel.quantile(.9), 2)} for k, g in b.groupby(bins, observed=True)}
dom = b[["lc_built_up", "lc_cropland", "lc_grassland", "lc_tree_cover", "lc_other"]].idxmax(axis=1).str[3:]
N["by_dominant_class"] = {k: {"cells": int(len(g)), "lst_rel_median": round(g.lst_rel.median(), 2), "ndvi_median": round(g.ndvi_mean.median(), 3),
                              "pop_density_median": round(g.pop_density_2026.median())} for k, g in b.groupby(dom)}
bu = pd.cut(b.lc_built_up, [-.01, .05, .25, .5, .75, 1.01], labels=["<5%", "5-25%", "25-50%", "50-75%", ">75%"])
N["by_built_up_share"] = {str(k): {"cells": int(len(g)), "ndvi_median": round(g.ndvi_mean.median(), 3), "lst_rel_median": round(g.lst_rel.median(), 2),
                                   "pop_density_median": round(g.pop_density_2026.median())} for k, g in b.groupby(bu, observed=True)}

# how robust is the vegetation-temperature link?
N["ndvi_lst_ci_by_block_size_km"] = {}
for size in (17, 34, 68):
    blk = ((b.row // size) * 1000 + (b.col // size)).to_numpy()
    rr, cc = eda.block_bootstrap_r(x, y, blk, n=2000)
    N["ndvi_lst_ci_by_block_size_km"][f"{size * .3:.1f}"] = {"r": round(rr, 3), "ci95": [round(c, 3) for c in cc], "blocks": int(len(np.unique(blk)))}
bu_, op_ = b[b.lc_built_up > .75], b[b.lc_built_up < .1]
N["r_within_built_up_over_75pct"] = {"r": round(float(bu_.ndvi_mean.corr(bu_.lst_rel)), 2), "cells": int(len(bu_))}
N["r_within_open_land_under_10pct"] = {"r": round(float(op_.ndvi_mean.corr(op_.lst_rel)), 2), "cells": int(len(op_))}
green = b[b.ndvi_mean > .5]
top = green.groupby([green.row // 20, green.col // 20]).size().idxmax()
in_top = (b.row // 20 == top[0]) & (b.col // 20 == top[1])
rest, rest_open = b[~in_top], b[~in_top & (b.lc_built_up < .1)]
N["greenest_cluster"] = {"share_of_ndvi_over_0.5_cells_pct": round(float(in_top[green.index].mean() * 100)),
                         "r_overall_without_it": round(float(rest.ndvi_mean.corr(rest.lst_rel)), 2),
                         "r_open_land_without_it": round(float(rest_open.ndvi_mean.corr(rest_open.lst_rel)), 2)}
og = op_.groupby(pd.cut(op_.ndvi_mean, [0, .25, .3, .35, .4, .5, 1]), observed=True).lst_rel.median()
N["open_land_median_lst_rel_by_ndvi"] = {str(k): round(float(v), 2) for k, v in og.items()}
bg = bu_.groupby(pd.cut(bu_.ndvi_mean, [0, .2, .25, .3, 1]), observed=True).lst_rel.median()
N["built_up_median_lst_rel_by_ndvi"] = {str(k): round(float(v), 2) for k, v in bg.items()}
N["year_iqr_range_c"] = [round(min(r["p75"] - r["p25"] for r in yrs), 1), round(max(r["p75"] - r["p25"] for r in yrs), 1)]
N["year_median_range_c"] = [round(Y["median"].min(), 1), round(Y["median"].max(), 1)]

# people and heat
p = b.pop_2026.to_numpy()
N["people_in_analysed_cells_2026"] = round(float(p.sum()))
N["mean_lst_rel_area_weighted"] = round(float(b.lst_rel.mean()), 2)
N["mean_lst_rel_people_weighted"] = round(float(np.average(b.lst_rel, weights=p)), 2)
N["mean_ndvi_area_weighted"] = round(float(b.ndvi_mean.mean()), 3)
N["mean_ndvi_people_weighted"] = round(float(np.average(b.ndvi_mean, weights=p)), 3)
b["heat_group"] = eda.weighted_quantile_groups(b.lst_rel.to_numpy(), p, 10)
b["ndvi_group"] = eda.weighted_quantile_groups(b.ndvi_mean.to_numpy(), p, 10)
N["people_share_by_heat_decile_equal_people"] = {int(k): round(float(g.pop_2026.sum() / p.sum() * 100), 1) for k, g in b.groupby("heat_group")}
N["lst_rel_range_by_people_decile"] = {int(k): [round(g.lst_rel.min(), 2), round(g.lst_rel.max(), 2)] for k, g in b.groupby("heat_group")}
N["ndvi_range_by_people_decile"] = {int(k): [round(g.ndvi_mean.min(), 3), round(g.ndvi_mean.max(), 3)] for k, g in b.groupby("ndvi_group")}
hot, low = b.lst_rel >= b.lst_rel.quantile(.8), b.ndvi_mean <= b.ndvi_mean.quantile(.2)
N["share_cells_hot_quintile"] = 20.0
N["people_share_in_hottest_cell_quintile"] = round(float(b[hot].pop_2026.sum() / p.sum() * 100), 1)
N["people_share_in_lowest_ndvi_cell_quintile"] = round(float(b[low].pop_2026.sum() / p.sum() * 100), 1)
N["people_share_in_both"] = round(float(b[hot & low].pop_2026.sum() / p.sum() * 100), 1)
dense = b.pop_density_2026 >= 10000
N["dense_cells_ge_10000_per_km2"] = {"cells": int(dense.sum()), "people_share": round(float(b[dense].pop_2026.sum() / p.sum() * 100), 1),
                                     "lst_rel_median": round(b[dense].lst_rel.median(), 2), "ndvi_median": round(b[dense].ndvi_mean.median(), 3),
                                     "share_with_ndvi_below_0.25": round(float((b[dense].ndvi_mean < .25).mean() * 100), 1)}

# persistence of hot spots
ann = pd.DataFrame({yy: rel[yy] >= rel[yy][t.in_boundary].quantile(.9) for yy in eda.YEARS})
cnt = ann.sum(axis=1)
valid_n = rel.notna().sum(axis=1)
t["hot_years"] = cnt
pers = t.in_boundary & (cnt >= 10) & (valid_n >= 10)
N["persistent_hotspots"] = {"cells": int(pers.sum()), "area_km2": round(pers.sum() * .09, 1), "share_of_boundary_pct": round(float(pers.sum() / t.in_boundary.sum() * 100), 1),
                            "people_2026": round(float(t[pers].pop_2026.sum())), "ndvi_median": round(t[pers].ndvi_mean.median() if 'ndvi_mean' in t else 0, 3),
                            "built_up_mean": round(float(t[pers].lc_built_up.mean()), 3), "bare_sparse_mean": round(float(t[pers].lc_bare_sparse.mean()), 3),
                            "cropland_mean": round(float(t[pers].lc_cropland.mean()), 3), "grassland_mean": round(float(t[pers].lc_grassland.mean()), 3),
                            "pop_density_median": round(float(t[pers].pop_density_2026.median())), "elev_mean": round(float(t[pers].elev_mean.mean()))}
pairs = [rel[a][t.in_boundary].corr(rel[c][t.in_boundary]) for i, a in enumerate(eda.YEARS) for c in eda.YEARS[i + 1:]]
N["year_to_year_r_of_relative_lst"] = [round(min(pairs), 2), round(float(np.median(pairs)), 2), round(max(pairs), 2)]

# spatial autocorrelation (whole download rectangle, so the grid is complete)
g_lst = np.where(t.in_boundary, t.lst_rel, np.nan).reshape(H, W)
g_ndvi = np.where(t.in_boundary, t.ndvi_mean, np.nan).reshape(H, W)
N["morans_i"] = {"lst_rel": round(eda.morans_i(g_lst), 3), "ndvi": round(eda.morans_i(g_ndvi), 3)}
full = t.lst_rel.to_numpy().reshape(H, W)
lags = [1, 2, 3, 5, 8, 12, 17, 25, 35, 50]
N["lag_correlation_whole_rectangle"] = {f"{l * .3:.1f} km": round(v, 2) for l, v in eda.lag_correlation(full, lags).items()}
json.dump(N, open(ROOT / "data/processed/eda_numbers.json", "w"), indent=1, default=float)
t[["cell_id", "lst_rel", "ndvi_mean", "hot_years"]].to_parquet(ROOT / "data/processed/cell_summary.parquet", index=False)
print(json.dumps(N, indent=1, default=float))
