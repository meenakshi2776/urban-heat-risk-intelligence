"""Phase 6 (part 1): features from layers we already hold -> data/processed/features.parquet"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from urban_heat.features import neighbourhood as nb

H, W = 225, 234
RADII = {"1km": 3, "3km": 10}                      # window radius in 300 m cells (about 1 km and 3 km)
t = pd.read_parquet(ROOT / "data/processed/cells.parquet")
s = pd.read_parquet(ROOT / "data/processed/cells_seasons.parquet")
summary = pd.read_parquet(ROOT / "data/processed/cell_summary.parquet")
g = lambda frame, c: frame[c].to_numpy().reshape(H, W).astype("float64")
inside = t.in_boundary.to_numpy().reshape(H, W)
f = {"cell_id": t.cell_id.to_numpy()}

# surroundings of static layers (land cover 2021, population 2026) at two scales
static = {"built_up": g(t, "lc_built_up"), "tree_cover": g(t, "lc_tree_cover"), "cropland": g(t, "lc_cropland"),
          "bare_sparse": g(t, "lc_bare_sparse"), "water": g(t, "lc_water"), "pop_density": g(t, "pop_density_2026")}
for name, grid in static.items():
    for label, r in RADII.items():
        f[f"nb{label}_{name}"] = nb.focal_mean(grid, r).ravel()
# surroundings of greenness, one per season (and the multi-year spring mean used in the EDA)
for season in ["winter", "pre_monsoon", "monsoon", "post_monsoon"]:
    ndvi = g(s, f"ndvi_{season}")
    f[f"nb1km_ndvi_{season}"] = nb.focal_mean(ndvi, RADII["1km"]).ravel()
    f[f"nb3km_ndvi_{season}"] = nb.focal_mean(ndvi, RADII["3km"]).ravel()

# terrain: height compared with the surroundings (valley or ridge), and roughness
elev = g(t, "elev_mean")
f["elev_above_3km_mean"] = (elev - nb.focal_mean(elev, RADII["3km"])).ravel()

# distances in metres (upper bounds near the edge of the download rectangle)
f["dist_water_m"] = nb.distance_to(g(t, "lc_water") > 0.3).ravel()
f["dist_trees_m"] = nb.distance_to(g(t, "lc_tree_cover") > 0.5).ravel()
f["dist_dense_built_m"] = nb.distance_to(g(t, "lc_built_up") > 0.75).ravel()
row, col = nb.weighted_centre(g(t, "pop_2026"), inside)
f["dist_pop_centre_m"] = nb.distance_from_point((H, W), row, col).ravel()
cx, cy = t.x_utm.to_numpy().reshape(H, W)[int(round(row)), int(round(col))], t.y_utm.to_numpy().reshape(H, W)[int(round(row)), int(round(col))]
meta = {"pop_centre_cell": [round(row, 1), round(col, 1)], "pop_centre_utm": [float(cx), float(cy)]}

F = pd.DataFrame(f)
F = F.astype({c: "float32" for c in F.columns if c != "cell_id"})
F.to_parquet(ROOT / "data/processed/features.parquet", index=False)
b = t.in_boundary.to_numpy()
meta["columns"] = [c for c in F.columns if c != "cell_id"]
meta["missing_pct_inside_boundary"] = {c: round(float(F.loc[b, c].isna().mean() * 100), 2) for c in meta["columns"] if F.loc[b, c].isna().any()}
meta["ranges_inside_boundary"] = {c: [round(float(F.loc[b, c].min()), 3), round(float(np.nanmedian(F.loc[b, c])), 3), round(float(F.loc[b, c].max()), 3)]
                                  for c in ["nb1km_built_up", "nb3km_built_up", "dist_water_m", "dist_trees_m", "dist_dense_built_m", "dist_pop_centre_m", "elev_above_3km_mean"]}
# does each feature say something about spring temperature? (a check, not a model)
rel = pd.read_parquet(ROOT / "data/processed/cells_seasons.parquet")
J = F.merge(rel[["cell_id", "lst_rel_pre_monsoon", "lst_rel_monsoon"]], on="cell_id")
J = J[b & J.lst_rel_pre_monsoon.notna().to_numpy()]
meta["correlation_with_lst_rel"] = {c: {"pre_monsoon": round(float(J[c].corr(J.lst_rel_pre_monsoon)), 2), "monsoon": round(float(J[c].corr(J.lst_rel_monsoon)), 2)} for c in meta["columns"] if J[c].notna().sum() > 100}
json.dump(meta, open(ROOT / "data/processed/features_report.json", "w"), indent=1)
print(F.shape); print(json.dumps({k: meta[k] for k in ["pop_centre_cell", "missing_pct_inside_boundary", "ranges_inside_boundary"]}, indent=1))
print(pd.DataFrame(meta["correlation_with_lst_rel"]).T.sort_values("pre_monsoon").to_string())
