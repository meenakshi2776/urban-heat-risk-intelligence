"""Pack the small set of files the web app needs into app_data/ (committed; the big raw and interim data are not).
Run after build_vulnerability.py and model_explain.py."""
import json, shutil
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
P, OUT = ROOT / "data/processed", ROOT / "app_data"
OUT.mkdir(exist_ok=True)
SEASONS = ["pre_monsoon", "monsoon", "winter", "post_monsoon"]
AREA_CELLS = 8                      # neighbourhood-scale areas: 8 x 8 cells = 2.4 km squares

c = pd.read_parquet(P / "cells.parquet", columns=["cell_id", "in_boundary", "row", "col", "lat", "lon", "pop_2026", "pop_density_2026", "lc_tree_cover", "lc_built_up",
                    "lc_grassland", "lc_cropland", "lc_water", "lc_bare_sparse", "elev_mean"])
s = pd.read_parquet(P / "cells_seasons.parquet"); v = pd.read_parquet(P / "vulnerability.parquet").drop(columns=["row", "col", "in_boundary"])
f = pd.read_parquet(P / "features.parquet", columns=["cell_id", "dist_any_park_m", "dist_park_m", "dist_health_m", "dist_civic_m", "nb1km_tree_cover", "nb1km_built_up"])
oof = pd.read_parquet(P / "model_oof.parquet")
d = c.merge(s, on="cell_id").merge(v, on="cell_id").merge(f, on="cell_id")
d = d.merge(oof[["cell_id"] + [f"{k}|B_without_satellite_greenness|xgboost" for k in SEASONS]].rename(columns={f"{k}|B_without_satellite_greenness|xgboost": f"pred_{k}" for k in SEASONS}), on="cell_id", how="left")
d = d[d.in_boundary].drop(columns="in_boundary").reset_index(drop=True)
d = d.rename(columns={"pop_2026": "people", "pop_density_2026": "people_per_km2", "lc_tree_cover": "tree_share", "lc_built_up": "built_share", "lc_grassland": "grass_share",
                      "lc_cropland": "crop_share", "lc_water": "water_share", "lc_bare_sparse": "bare_share"})
# in how many seasons is a cell in the top class
d["n_top_seasons"] = sum((d[f"class_{k}"] == 5).astype(int) for k in SEASONS)
d["area_id"] = "R" + (d.row // AREA_CELLS).astype(str).str.zfill(2) + "C" + (d.col // AREA_CELLS).astype(str).str.zfill(2)
for col in d.columns:
    if d[col].dtype == "float64": d[col] = d[col].astype("float32")
d.to_parquet(OUT / "cells.parquet", index=False)
print("cells", d.shape, round((OUT / "cells.parquet").stat().st_size / 1e6, 1), "MB")

for name in ["eda_numbers", "seasons_numbers", "model_results", "shap_results", "vulnerability_report", "osm_report", "features_report"]:
    shutil.copy(P / f"{name}.json", OUT / f"{name}.json")
shutil.copy(ROOT / "data/raw/osm/osm_info.json", OUT / "osm_info.json")
shutil.copy(P / "boundary_approx.geojson", OUT / "boundary_approx.geojson")
json.dump({"built_on": date.today().isoformat(), "area_cells": AREA_CELLS, "cell_m": 300, "n_cells": int(len(d)), "people": float(d.people.sum())}, open(OUT / "meta.json", "w"), indent=1)
print(sorted(p.name for p in OUT.iterdir()), round(sum(p.stat().st_size for p in OUT.iterdir()) / 1e6, 1), "MB total")
