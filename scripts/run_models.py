"""Phase 7: train and evaluate temperature models with spatial cross-validation.
Writes data/processed/model_results.json and model_oof.parquet. Takes about 10-20 minutes on 2 cores."""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor
from urban_heat.models import spatial_cv as cv, evaluate as ev

SEASONS = ["pre_monsoon", "monsoon", "winter", "post_monsoon"]
BLOCK, BUFFER = 40, 10          # 12 km blocks; drop training cells within 3 km of a held-out block
OWN_LC = ["lc_tree_cover", "lc_shrubland", "lc_grassland", "lc_cropland", "lc_built_up", "lc_bare_sparse", "lc_water", "lc_wetland"]
OWN_OTHER = ["elev_mean", "elev_std", "pop_density_2026"]


def models():
    return {"linear_regression": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LinearRegression()),
            "random_forest": make_pipeline(SimpleImputer(strategy="median"), RandomForestRegressor(150, min_samples_leaf=5, max_features=0.5, n_jobs=2, random_state=0)),
            "gradient_boosting": make_pipeline(SimpleImputer(strategy="median"), GradientBoostingRegressor(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.8, random_state=0)),
            "xgboost": XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.7, n_jobs=2, random_state=0)}


def feature_sets(d, season, feat_cols):
    nd = f"ndvi_{season}"
    sat = [nd] + [c for c in feat_cols if c.startswith(("nb1km_ndvi_", "nb3km_ndvi_")) and c.endswith(season)]
    other_ndvi = [c for c in feat_cols if "_ndvi_" in c and c not in sat]
    base = [c for c in feat_cols if "_ndvi_" not in c] + OWN_LC + OWN_OTHER
    return {"A_with_satellite_greenness": base + sat,
            "B_without_satellite_greenness": base,
            "C_B_without_distance_to_centre": [c for c in base if c != "dist_pop_centre_m"]}


def main():
    c = pd.read_parquet(ROOT / "data/processed/cells.parquet", columns=["cell_id", "in_boundary", "row", "col"] + OWN_LC + OWN_OTHER)
    s = pd.read_parquet(ROOT / "data/processed/cells_seasons.parquet")
    f = pd.read_parquet(ROOT / "data/processed/features.parquet")
    feat_cols = [x for x in f.columns if x != "cell_id"]
    d = c.merge(s, on="cell_id").merge(f, on="cell_id")
    d = d[d.in_boundary].reset_index(drop=True)
    folds = cv.assign_folds(cv.block_ids(d.row, d.col, BLOCK), 5)
    splits = list(cv.split(d.row, d.col, folds, BUFFER))
    print("cells", len(d), "fold sizes", np.bincount(folds), "train sizes", [len(a) for a, _ in splits], flush=True)
    R, oof_out = {}, pd.DataFrame({"cell_id": d.cell_id})
    t0 = time.time()
    for season in SEASONS:
        y_all = d[f"lst_rel_{season}"].to_numpy()
        ok = np.isfinite(y_all)
        for fs_name, cols in feature_sets(d, season, feat_cols).items():
            X = d[cols].to_numpy(dtype=float)
            for mname in list(models()) + ["mean_baseline"]:
                oof = np.full(len(d), np.nan)
                per_fold = []
                for k, (tr, te) in enumerate(splits):
                    tr, te = tr[ok[tr]], te[ok[te]]
                    if mname == "mean_baseline":
                        p = np.full(len(te), y_all[tr].mean())
                    else:
                        m = models()[mname]; m.fit(X[tr], y_all[tr]); p = m.predict(X[te])
                    oof[te] = p
                    per_fold.append({**ev.regression_metrics(y_all[te], p), **ev.hot_metrics(y_all[tr], y_all[te], p)})
                pooled = {**ev.regression_metrics(y_all[ok], oof[ok])}
                hot = [ev.hot_metrics(y_all[splits[k][0]][ok[splits[k][0]]], y_all[splits[k][1]][ok[splits[k][1]]], oof[splits[k][1]][ok[splits[k][1]]]) for k in range(5)]
                R[f"{season}|{fs_name}|{mname}"] = {"pooled": pooled, "per_fold": per_fold,
                                                   "hot_mean": {k: float(np.nanmean([h[k] for h in hot])) for k in hot[0]},
                                                   "r2_fold_min": float(min(p["r2"] for p in per_fold)), "r2_fold_max": float(max(p["r2"] for p in per_fold))}
                oof_out[f"{season}|{fs_name}|{mname}"] = oof.astype("float32")
                print(f"{time.time()-t0:6.0f}s {season:12s} {fs_name[:1]} {mname:18s} R2={pooled['r2']:.3f} MAE={pooled['mae']:.3f}", flush=True)
        # how much do random splits overstate accuracy? (headline set B only)
        X = d[feature_sets(d, season, feat_cols)["B_without_satellite_greenness"]].to_numpy(dtype=float)
        for mname in ("random_forest", "xgboost"):
            oof = np.full(len(d), np.nan)
            for tr, te in cv.random_split(len(d), 5):
                tr, te = tr[ok[tr]], te[ok[te]]
                m = models()[mname]; m.fit(X[tr], y_all[tr]); oof[te] = m.predict(X[te])
            R[f"{season}|RANDOM_SPLIT_B|{mname}"] = {"pooled": ev.regression_metrics(y_all[ok], oof[ok])}
            print(f"{time.time()-t0:6.0f}s {season} random split {mname} R2={R[f'{season}|RANDOM_SPLIT_B|{mname}']['pooled']['r2']:.3f}", flush=True)
    R["_meta"] = {"n_cells": int(len(d)), "block_cells": BLOCK, "block_km": BLOCK * 0.3, "buffer_km": BUFFER * 0.3, "n_folds": 5,
                  "fold_sizes": np.bincount(folds).tolist(), "n_features": {k: len(v) for k, v in feature_sets(d, SEASONS[0], feat_cols).items()}}
    json.dump(R, open(ROOT / "data/processed/model_results.json", "w"), indent=1)
    oof_out.to_parquet(ROOT / "data/processed/model_oof.parquet")
    print("done", flush=True)


if __name__ == "__main__":
    main()
