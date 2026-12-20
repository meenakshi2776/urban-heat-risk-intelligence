"""Phase 5 figures -> docs/figures. Run after scripts/eda_numbers.py."""
import json, sys
from pathlib import Path
import matplotlib
import matplotlib.colors
import matplotlib.ticker
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from urban_heat.analysis import eda
from urban_heat.visualisation import figures as F

F.style()
H, W = 225, 234
t = pd.read_parquet(ROOT / "data/processed/cells.parquet").merge(pd.read_parquet(ROOT / "data/processed/cell_summary.parquet"), on="cell_id")
N = json.load(open(ROOT / "data/processed/eda_numbers.json"))
out = ROOT / "docs/figures"
inside = t.in_boundary.to_numpy().reshape(H, W)
b = t[t.in_boundary & t.lst_rel.notna() & t.ndvi_mean.notna()]

# 1. maps
fig, axes = plt.subplots(1, 2, figsize=(13, 5.8), layout="constrained")
F.map_panel(axes[0], t.lst_rel.to_numpy().reshape(H, W), inside, F.HEAT, -5, 5,
            "Morning surface temperature, relative to the median", "°C vs area median (13-year average)", fig)
F.map_panel(axes[1], t.ndvi_mean.to_numpy().reshape(H, W), inside, F.GREEN, 0.15, 0.6,
            "Vegetation greenness (NDVI)", "NDVI, March to May, 13-year average", fig)
fig.text(0.005, -0.01, "300 m cells. Faded cells lie outside the approximate study boundary (black line).", va="top", fontsize=8.5, color=F.MUTED)
fig.savefig(out / "fig1_maps.png", dpi=160, bbox_inches="tight"); plt.close(fig)

# 2. years
Y = pd.DataFrame(N["years"])
fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), gridspec_kw={"width_ratios": [1.5, 1]})
ax = axes[0]
ax.fill_between(Y.year, Y.p25, Y.p75, color=F.BLUE, alpha=0.18, lw=0)
ax.plot(Y.year, Y["median"], color=F.BLUE, lw=2, marker="o", ms=5)
ax.set_xticks(Y.year); ax.set_xticklabels([f"'{str(y)[2:]}" for y in Y.year])
ax.set_ylabel("Surface temperature (°C)"); ax.set_title("Median across cells, with the middle half of cells shaded")
ax.annotate("2016: hottest median", (2016, Y.loc[Y.year == 2016, "median"].iloc[0]), (2016.4, 48.3), color=F.INK, fontsize=8.5, arrowprops=dict(arrowstyle="-", color=F.MUTED))
ax.annotate("2025: coolest median", (2025, Y.loc[Y.year == 2025, "median"].iloc[0]), (2021.3, 37.2), color=F.INK, fontsize=8.5, arrowprops=dict(arrowstyle="-", color=F.MUTED))
ax.set_ylim(36.5, 50)
ax = axes[1]
ax.scatter(Y.mean_day_of_year, Y["median"], s=34, color=F.ORANGE, zorder=3)
for _, r in Y.iterrows():
    ax.annotate(str(int(r.year)), (r.mean_day_of_year, r["median"]), (4, 3), textcoords="offset points", fontsize=7.5, color=F.INK)
ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(5)); ax.set_xlabel("Average observation date (day of year; 91 = 1 April)"); ax.set_ylabel("Median surface temperature (°C)")
ax.set_title(f"Observation date explains little (r = {N['r_year_median_vs_mean_date']})")
fig.savefig(out / "fig2_years.png", dpi=160, bbox_inches="tight"); plt.close(fig)

# 3. vegetation and temperature
fig, axes = plt.subplots(1, 3, figsize=(14, 4.6), gridspec_kw={"width_ratios": [1.15, 1, 1]})
edges = [0.15, .2, .25, .3, .35, .4, .45, .5, .6, .8]
mid = (np.array(edges[:-1]) + np.array(edges[1:])) / 2
g = b.groupby(pd.cut(b.ndvi_mean, edges), observed=False).lst_rel
ax = axes[0]
ax.fill_between(mid, g.quantile(.1).to_numpy(), g.quantile(.9).to_numpy(), color=F.BLUE, alpha=.18, lw=0)
ax.plot(mid, g.median().to_numpy(), color=F.BLUE, lw=2, marker="o", ms=5)
ax.axhline(0, color=F.MUTED, lw=.8)
ax.set_xlabel("NDVI (greenness)"); ax.set_ylabel("Relative surface temperature (°C)")
ax.set_title("All cells together: the line bends")
ax.text(.155, 4.9, "Low-NDVI cells are mostly built-up,\nwhich have cooler mornings", fontsize=8.5, color=F.INK, ha="left", va="top")
ax.set_ylim(-9, 5)
for ax, mask, title, color in [(axes[1], b.lc_built_up > .75, "Built-up cells (over 75% built)", F.BLUE), (axes[2], b.lc_built_up < .1, "Open land (under 10% built)", F.ORANGE)]:
    s = b[mask]; ge = [.15, .2, .25, .3, .4, .5, .8]
    gg = s.groupby(pd.cut(s.ndvi_mean, ge), observed=False).lst_rel
    ok = gg.size() >= 30
    m2 = ((np.array(ge[:-1]) + np.array(ge[1:])) / 2)[ok.to_numpy()]
    ax.fill_between(m2, gg.quantile(.1)[ok].to_numpy(), gg.quantile(.9)[ok].to_numpy(), color=color, alpha=.18, lw=0)
    ax.plot(m2, gg.median()[ok].to_numpy(), color=color, lw=2, marker="o", ms=5)
    ax.axhline(0, color=F.MUTED, lw=.8); ax.set_ylim(-9, 5)
    ax.set_xlabel("NDVI (greenness)"); ax.set_title(f"{title}\nr = {s.ndvi_mean.corr(s.lst_rel):.2f}, {len(s):,} cells")
fig.savefig(out / "fig3_vegetation_temperature.png", dpi=160, bbox_inches="tight"); plt.close(fig)

# 4. people and greenness; where persistent hot spots are
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5), gridspec_kw={"width_ratios": [1, 1.05]})
ax = axes[0]
bins = np.arange(.1, .8, .025)
ax.hist(b.ndvi_mean, bins, weights=np.ones(len(b)) / len(b) * 100, histtype="stepfilled", color=F.BLUE, alpha=.25, lw=0)
ax.hist(b.ndvi_mean, bins, weights=np.ones(len(b)) / len(b) * 100, histtype="step", color=F.BLUE, lw=2)
ax.hist(b.ndvi_mean, bins, weights=b.pop_2026 / b.pop_2026.sum() * 100, histtype="step", color=F.ORANGE, lw=2)
ax.text(.505, 5.0, "Share of land area", color=F.BLUE, fontsize=9.5, fontweight="bold")
ax.text(.505, 11.3, "Share of people", color="#b8470f", fontsize=9.5, fontweight="bold")
ax.set_xlim(.1, .7); ax.set_xlabel("NDVI (greenness)"); ax.set_ylabel("Share of the total in each NDVI step (%)")
ax.set_title(f"People live in less green places\n(average NDVI {N['mean_ndvi_people_weighted']} for people, {N['mean_ndvi_area_weighted']} for land)")
ax = axes[1]
hot = (t.hot_years >= 10) & t.in_boundary
density = np.where(inside, t.pop_density_2026.to_numpy().reshape(H, W), np.nan)
ax.grid(False)
ax.imshow(np.log10(density + 100), cmap=matplotlib.colors.LinearSegmentedColormap.from_list("g", ["#faf8f4", "#d8d3c7", "#9a958a", "#55524b"]), vmin=2, vmax=4.4, interpolation="nearest")
ax.imshow(np.where(hot.to_numpy().reshape(H, W), 1, np.nan), cmap=matplotlib.colors.ListedColormap([F.RED]), interpolation="nearest")
ax.contour(inside.astype(float), levels=[.5], colors=[F.INK], linewidths=.8)
F.zoom(ax, inside)
ax.set_xticks([]); ax.set_yticks([])
for side in ax.spines.values(): side.set_visible(False)
ax.set_title(f"Hottest-in-most-years cells (red) sit where few people live\n{N['persistent_hotspots']['cells']} cells, {N['persistent_hotspots']['area_km2']} sq km, {N['persistent_hotspots']['people_2026']:,} people")
ax.text(0, -0.02, "Grey: population density in 2026 (darker = more people per sq km)", transform=ax.transAxes, va="top", fontsize=8.5, color=F.MUTED)
fig.savefig(out / "fig4_people_and_hotspots.png", dpi=160, bbox_inches="tight"); plt.close(fig)

# 5. how far similar values reach
lag = N["lag_correlation_whole_rectangle"]
km = [float(k.split()[0]) for k in lag]; r = list(lag.values())
fig, ax = plt.subplots(figsize=(6.6, 4.2))
ax.plot(km, r, color=F.BLUE, lw=2, marker="o", ms=5)
ax.axhline(.25, color=F.MUTED, lw=.8, ls=(0, (4, 3)))
ax.text(.35, .27, "correlation of 0.25", fontsize=8.5, color=F.MUTED)
ax.axvline(10, color=F.ORANGE, lw=1.4)
ax.text(10.4, .72, "validation blocks of about\n10 km or more", fontsize=8.5, color="#b8470f")
ax.set_xlabel("Distance between two cells (km)"); ax.set_ylabel("Correlation of relative temperature")
ax.set_title("Nearby cells are alike; the likeness is still about 0.25 at 10 km"); ax.set_ylim(0, 1)
fig.savefig(out / "fig5_spatial_reach.png", dpi=160, bbox_inches="tight"); plt.close(fig)
print("figures written")
