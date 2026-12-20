"""SHAP importances and Phase 7 figures. Run after scripts/run_models.py."""
import json, sys
from pathlib import Path
import matplotlib
import matplotlib.pyplot as plt
import numpy as np, pandas as pd, shap
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from xgboost import XGBRegressor
from urban_heat.visualisation import figures as F
import run_models as RM

F.style()
H, W = 225, 234
SEASONS = RM.SEASONS
NAMES = {"winter": "Winter", "pre_monsoon": "Pre-monsoon", "monsoon": "Monsoon", "post_monsoon": "Post-monsoon"}
c = pd.read_parquet(ROOT / "data/processed/cells.parquet", columns=["cell_id", "in_boundary", "row", "col"] + RM.OWN_LC + RM.OWN_OTHER)
s = pd.read_parquet(ROOT / "data/processed/cells_seasons.parquet"); f = pd.read_parquet(ROOT / "data/processed/features.parquet")
d = c.merge(s, on="cell_id").merge(f, on="cell_id"); d = d[d.in_boundary].reset_index(drop=True)
feat_cols = [x for x in f.columns if x != "cell_id"]
R = json.load(open(ROOT / "data/processed/model_results.json")); oof = pd.read_parquet(ROOT / "data/processed/model_oof.parquet")

# ---- SHAP: one XGBoost per season and feature set, fitted on all cells (explains the model, it is not a test score)
rng = np.random.default_rng(0)
S = {}
for season in SEASONS:
    y = d[f"lst_rel_{season}"].to_numpy(); ok = np.isfinite(y)
    for fs in ["A_with_satellite_greenness", "B_without_satellite_greenness"]:
        cols = RM.feature_sets(d, season, feat_cols)[fs]
        X = d.loc[ok, cols]
        m = XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.7, n_jobs=2, random_state=0).fit(X, y[ok])
        idx = rng.choice(len(X), 3000, replace=False)
        sv = shap.TreeExplainer(m).shap_values(X.iloc[idx])
        imp = pd.Series(np.abs(sv).mean(axis=0), index=cols).sort_values(ascending=False)
        # direction: correlation of the feature value with its SHAP value
        direction = {k: float(np.corrcoef(X.iloc[idx][k].fillna(X[k].median()), sv[:, i])[0, 1]) for i, k in enumerate(cols) if X.iloc[idx][k].nunique() > 1}
        S[f"{season}|{fs}"] = {"mean_abs_shap": imp.head(15).round(4).to_dict(), "direction_corr": {k: round(direction.get(k, 0), 2) for k in imp.head(15).index}}
        if season == "pre_monsoon" and fs.startswith("B"):
            np.save(ROOT / "data/processed/shap_pre_monsoon_B.npy", sv); X.iloc[idx].to_parquet(ROOT / "data/processed/shap_pre_monsoon_B_X.parquet")
json.dump(S, open(ROOT / "data/processed/shap_results.json", "w"), indent=1)
print({k: list(v["mean_abs_shap"])[:5] for k, v in S.items()})

# ---- Figure 8: spatial vs random split, and with/without satellite greenness (XGBoost)
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.6), layout="constrained")
x = np.arange(4); w = 0.2
vals = {"Random split (B)": [R[f"{k}|RANDOM_SPLIT_B|xgboost"]["pooled"]["r2"] for k in SEASONS],
        "Spatial blocks (B)": [R[f"{k}|B_without_satellite_greenness|xgboost"]["pooled"]["r2"] for k in SEASONS]}
a.bar(x - w / 2 - 0.02, vals["Random split (B)"], w, color="#c9c3b6", label="Random split (misleading)")
a.bar(x + w / 2 + 0.02, vals["Spatial blocks (B)"], w, color=F.BLUE, label="Spatial blocks (honest)")
for i, (u, v) in enumerate(zip(vals["Random split (B)"], vals["Spatial blocks (B)"])):
    a.text(i - w / 2 - 0.02, u + 0.015, f"{u:.2f}", ha="center", fontsize=8.5, color=F.INK); a.text(i + w / 2 + 0.02, v + 0.015, f"{v:.2f}", ha="center", fontsize=8.5, color=F.INK)
a.set_xticks(x, [NAMES[k] for k in SEASONS]); a.set_ylabel("R² (XGBoost, 5 folds pooled)"); a.set_ylim(0, 0.95); a.legend(loc="upper left"); a.set_title("Random splits overstate accuracy")
a.grid(axis="x", visible=False)
A = [R[f"{k}|A_with_satellite_greenness|xgboost"]["pooled"]["r2"] for k in SEASONS]; B = vals["Spatial blocks (B)"]
b.bar(x - w / 2 - 0.02, A, w, color=F.ORANGE, label="With same-scene greenness (A)"); b.bar(x + w / 2 + 0.02, B, w, color=F.BLUE, label="Without satellite greenness (B)")
for i, (u, v) in enumerate(zip(A, B)):
    b.text(i - w / 2 - 0.02, u + 0.015, f"{u:.2f}", ha="center", fontsize=8.5); b.text(i + w / 2 + 0.02, v + 0.015, f"{v:.2f}", ha="center", fontsize=8.5)
b.set_xticks(x, [NAMES[k] for k in SEASONS]); b.set_ylim(0, 0.95); b.set_ylabel("R² on held-out 12 km blocks"); b.legend(loc="upper right"); b.set_title("Greenness from the same images adds a lot")
b.grid(axis="x", visible=False)
fig.savefig(ROOT / "docs/figures/fig8_validation.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# ---- Figure 9: SHAP bars for the headline season (B) and observed vs predicted map
fig = plt.figure(figsize=(13, 5.8), layout="constrained"); gs = fig.add_gridspec(1, 3, width_ratios=[1.25, 1, 1])
ax = fig.add_subplot(gs[0]); top = S["pre_monsoon|B_without_satellite_greenness"]; names = list(top["mean_abs_shap"])[:12][::-1]
vals_ = [top["mean_abs_shap"][n] for n in names]; cols_ = [F.ORANGE if top["direction_corr"][n] > 0 else F.BLUE for n in names]
ax.barh(names, vals_, color=cols_, height=0.62); ax.set_xlabel("Mean |SHAP| (°C)"); ax.grid(axis="y", visible=False)
ax.set_title("What the model leans on, Mar–May (B)"); ax.text(0.98, 0.04, "orange: higher value, warmer prediction\nblue: higher value, cooler prediction", transform=ax.transAxes, ha="right", fontsize=8.5, color=F.MUTED)
inside = np.zeros((H, W), bool); inside[c[c.in_boundary].row, c[c.in_boundary].col] = True
for k, (key, ttl) in enumerate([("obs", "Observed, Mar–May"), ("pred", "Predicted on unseen blocks")]):
    g = np.full((H, W), np.nan)
    v = d["lst_rel_pre_monsoon"] if key == "obs" else pd.Series(oof["pre_monsoon|B_without_satellite_greenness|xgboost"].to_numpy())
    g[d.row, d.col] = v
    F.map_panel(fig.add_subplot(gs[k + 1]), g, inside, F.HEAT, -5, 5, ttl, None, fig)
fig.text(0.005, -0.01, "Model B uses no satellite greenness. Predictions come from models that never saw the 12 km block they predict. Colours: °C vs area median.", fontsize=8.5, color=F.MUTED, va="top")
fig.savefig(ROOT / "docs/figures/fig9_shap_and_prediction.png", dpi=150, bbox_inches="tight"); plt.close(fig)
