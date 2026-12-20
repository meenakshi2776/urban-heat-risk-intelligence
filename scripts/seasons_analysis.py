"""Phase 5b: compare the four seasons. Writes data/processed/seasons_numbers.json and cells_seasons.parquet"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from urban_heat.analysis import eda
from urban_heat.processing import seasons

H, W = 225, 234
YEARS = list(range(2019, 2027))
ORDER = ["winter", "pre_monsoon", "monsoon", "post_monsoon"]
t = pd.read_parquet(ROOT / "data/processed/cells.parquet")
ins = t.in_boundary.to_numpy().reshape(H, W)
grid = lambda c: t[c].to_numpy().reshape(H, W)
pop, built, tree, crop, grass = grid("pop_2026"), grid("lc_built_up"), grid("lc_tree_cover"), grid("lc_cropland"), grid("lc_grassland")
dense_built, open_land = built > .75, built < .1

data, audit = {s: {} for s in ORDER}, []
for s in ORDER:
    for y in YEARS:
        if s == "pre_monsoon":
            lst, ndvi, obs = grid(f"lst_{y}"), grid(f"ndvi_{y}"), grid(f"obs_{y}")
            ok = np.isfinite(lst)
            ndates = len(np.load(ROOT / f"data/raw/landsat_years/cells_{y}.npz")["dates"])
        else:
            z = np.load(ROOT / f"data/raw/seasons/cells_{s}_{y}.npz")
            ok = (z["land_share"] >= .5) & np.isfinite(z["lst"])
            lst, ndvi, obs = np.where(ok, z["lst"], np.nan), np.where(ok, z["ndvi"], np.nan), np.where(ok, z["observations"], np.nan)
            ndates = len(z["dates"])
        valid_pct = float((ok & ins).sum() / ins.sum() * 100)
        obs_med = float(np.nanmedian(obs[ins]))
        keep = seasons.usable(valid_pct, obs_med)
        audit.append({"season": s, "year": y, "dates": ndates, "valid_pct": round(valid_pct, 1), "obs_median": round(obs_med, 1), "kept": bool(keep)})
        if keep:
            data[s][y] = (lst, ndvi)
A = pd.DataFrame(audit)
N = {"audit": audit, "years_kept": {s: sorted(data[s]) for s in ORDER}}

rows, rel_maps, ndvi_maps = [], {}, {}
for s in ORDER:
    rel = []
    for y, (lst, ndvi) in data[s].items():
        v = np.isfinite(lst) & ins
        med = float(np.nanmedian(lst[ins]))
        rel.append(lst - med)
        use = v & np.isfinite(ndvi)
        pw = float(np.average(lst[v], weights=pop[v])) if pop[v].sum() > 0 else np.nan
        rows.append({"season": s, "year": y, "median_lst": med, "iqr": float(np.nanpercentile(lst[ins], 75) - np.nanpercentile(lst[ins], 25)),
                     "median_ndvi": float(np.nanmedian(ndvi[ins])),
                     "built_minus_open": eda.group_contrast(lst, dense_built & ins, open_land & ins),
                     "tree_minus_open": eda.group_contrast(lst, (tree > .5) & ins, open_land & ins),
                     "people_minus_area_mean": pw - float(np.nanmean(lst[ins])),
                     "r_ndvi_lst": float(np.corrcoef(ndvi[use], lst[use])[0, 1]),
                     "r_ndvi_lst_open": float(np.corrcoef(ndvi[use & open_land], lst[use & open_land])[0, 1]),
                     "r_ndvi_lst_built": float(np.corrcoef(ndvi[use & dense_built], lst[use & dense_built])[0, 1])})
    stack = np.stack(rel)
    m = np.nanmean(stack, axis=0); m[np.isfinite(stack).sum(axis=0) < 3] = np.nan
    rel_maps[s] = m
    ndvi_maps[s] = np.nanmean(np.stack([n for _, n in data[s].values()]), axis=0)
R = pd.DataFrame(rows)
R.to_csv(ROOT / "data/processed/season_year_summary.csv", index=False)
N["by_season_median_over_years"] = {s: {c: round(float(g[c].median()), 2) for c in R.columns if c not in ("season", "year")} for s, g in R.groupby("season")}
N["by_season_range_over_years"] = {s: {c: [round(float(g[c].min()), 2), round(float(g[c].max()), 2)] for c in ("median_lst", "built_minus_open", "r_ndvi_lst_open", "r_ndvi_lst_built", "people_minus_area_mean")} for s, g in R.groupby("season")}

# do the same places stay warm across seasons? and where do people sit within each season's pattern?
ok_all = np.all([np.isfinite(rel_maps[s]) for s in ORDER], axis=0) & ins
N["cells_in_all_four_season_maps"] = int(ok_all.sum())
N["season_map_correlation"] = {f"{a} vs {b}": round(float(np.corrcoef(rel_maps[a][ok_all], rel_maps[b][ok_all])[0, 1]), 2) for i, a in enumerate(ORDER) for b in ORDER[i + 1:]}
dom = np.select([built >= np.maximum.reduce([crop, grass, tree, 1 - built - crop - grass - tree]) , tree >= np.maximum.reduce([built, crop, grass]), crop >= grass], ["built_up", "tree_cover", "cropland"], "grassland")
N["median_relative_lst_by_dominant_class"] = {s: {c: round(float(np.nanmedian(rel_maps[s][ok_all & (dom == c)])), 2) for c in ["built_up", "tree_cover", "cropland", "grassland"]} for s in ORDER}
p = pop[ok_all]
N["people_in_comparison_cells_2026"] = round(float(p.sum()))
N["share_of_people_in_hottest_fifth_of_cells"] = {}
N["mean_relative_lst_people_weighted"] = {}
for s in ORDER:
    v = rel_maps[s][ok_all]
    N["share_of_people_in_hottest_fifth_of_cells"][s] = round(float(p[v >= np.percentile(v, 80)].sum() / p.sum() * 100), 1)
    N["mean_relative_lst_people_weighted"][s] = round(float(np.average(v, weights=p)), 2)
N["median_ndvi_open_land_vs_built_up"] = {s: {"open_land": round(float(np.nanmedian(ndvi_maps[s][ins & open_land])), 3), "built_up": round(float(np.nanmedian(ndvi_maps[s][ins & dense_built])), 3)} for s in ORDER}
N["cells_open_land_and_built_up_over_75"] = {"open_land": int((ins & open_land).sum()), "built_up": int((ins & dense_built).sum())}
N["mean_ndvi"] = {s: round(float(np.nanmean(ndvi_maps[s][ins])), 3) for s in ORDER}

out = pd.DataFrame({"cell_id": t.cell_id})
for s in ORDER:
    out[f"lst_rel_{s}"] = rel_maps[s].ravel(); out[f"ndvi_{s}"] = ndvi_maps[s].ravel()
out.to_parquet(ROOT / "data/processed/cells_seasons.parquet", index=False)
json.dump(N, open(ROOT / "data/processed/seasons_numbers.json", "w"), indent=1, default=float)
print(A.pivot(index="year", columns="season", values="kept").astype(int).to_string())
print(R.groupby("season")[["median_lst", "iqr", "median_ndvi", "built_minus_open", "tree_minus_open", "people_minus_area_mean", "r_ndvi_lst", "r_ndvi_lst_open", "r_ndvi_lst_built"]].median().reindex(ORDER).round(2).to_string())
print(json.dumps({k: N[k] for k in ["by_season_range_over_years", "cells_in_all_four_season_maps", "season_map_correlation", "median_relative_lst_by_dominant_class", "share_of_people_in_hottest_fifth_of_cells", "mean_relative_lst_people_weighted", "mean_ndvi", "median_ndvi_open_land_vs_built_up", "cells_open_land_and_built_up_over_75"]}, indent=1, default=float))
