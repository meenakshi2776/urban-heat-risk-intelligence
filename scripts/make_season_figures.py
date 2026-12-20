"""Season figures -> docs/figures. Run after scripts/seasons_analysis.py."""
import json, sys
from pathlib import Path
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from urban_heat.visualisation import figures as F

F.style()
H, W = 225, 234
ORDER = ["winter", "pre_monsoon", "monsoon", "post_monsoon"]
NAMES = {"winter": "Winter\nDec-Feb", "pre_monsoon": "Pre-monsoon\nMar-May", "monsoon": "Monsoon\nJun-Sep", "post_monsoon": "Post-monsoon\nOct-Nov"}
t = pd.read_parquet(ROOT / "data/processed/cells.parquet", columns=["cell_id", "in_boundary"]).merge(pd.read_parquet(ROOT / "data/processed/cells_seasons.parquet"), on="cell_id")
R = pd.read_csv(ROOT / "data/processed/season_year_summary.csv")
N = json.load(open(ROOT / "data/processed/seasons_numbers.json"))
inside = t.in_boundary.to_numpy().reshape(H, W)
out = ROOT / "docs/figures"

# 6. four maps, one shared colour scale
fig, axes = plt.subplots(2, 2, figsize=(12, 10.2), layout="constrained")
for ax, s in zip(axes.ravel(), ORDER):
    img = F.map_panel(ax, t[f"lst_rel_{s}"].to_numpy().reshape(H, W), inside, F.HEAT, -5, 5, NAMES[s].replace("\n", ", "), None, fig)
bar = fig.colorbar(img, ax=axes, shrink=0.5, pad=0.02, location="right")
bar.set_label("°C vs the area median of the same dates (average over usable years)", color=F.INK); bar.outline.set_visible(False)
fig.text(0.005, -0.005, "300 m cells; faded cells lie outside the approximate study boundary. Monsoon uses 2022-2026 only; the other seasons use 2019-2026.", va="top", fontsize=8.5, color=F.MUTED)
fig.savefig(out / "fig6_season_maps.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 7. heat level and the built-up versus open-land contrast
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.9))
rng = np.random.default_rng(3)
for ax, col, title, ylab in [
        (axes[0], "median_lst", "How hot the ground is (median of all cells)", "Surface temperature (°C)"),
        (axes[1], "built_minus_open", "Built-up cells compared with open land, same dates", "Built-up minus open land (°C)")]:
    for i, s in enumerate(ORDER):
        v = R[R.season == s]
        ax.scatter(i + rng.uniform(-.12, .12, len(v)), v[col], s=36, color=F.BLUE, alpha=.85, zorder=3)
        ax.plot([i - .26, i + .26], [v[col].median()] * 2, color=F.INK, lw=2.2, zorder=4)
    ax.set_xticks(range(4)); ax.set_xticklabels([NAMES[s] for s in ORDER]); ax.set_ylabel(ylab); ax.set_title(title)
axes[1].axhline(0, color=F.MUTED, lw=1)
axes[1].text(3.45, 0.2, "built-up warmer", fontsize=8.5, color=F.MUTED, ha="right", va="bottom")
axes[1].text(3.45, -0.2, "open land warmer", fontsize=8.5, color=F.MUTED, ha="right", va="top")
fig.savefig(out / "fig7_season_contrast.png", dpi=160, bbox_inches="tight"); plt.close(fig)
print("season figures written")
