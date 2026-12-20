"""Phase 6 report on the OSM features -> data/processed/osm_report.json"""
import json
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
t = pd.read_parquet(ROOT / "data/processed/cells.parquet", columns=["cell_id", "in_boundary", "pop_2026", "lc_built_up"])
f = pd.read_parquet(ROOT / "data/processed/features.parquet")
s = pd.read_parquet(ROOT / "data/processed/cells_seasons.parquet")
d = t.merge(f, on="cell_id").merge(s[["cell_id", "lst_rel_pre_monsoon", "lst_rel_monsoon", "lst_rel_winter", "lst_rel_post_monsoon"]], on="cell_id")
b = d[d.in_boundary]
people = b.pop_2026.sum()
share = lambda m: round(float(b.loc[m, "pop_2026"].sum() / people * 100), 1)
N = {"people": round(float(people)),
     "people_with_any_mapped_park_within_1km_pct": share(b.dist_any_park_m <= 900),
     "people_with_park_of_1ha_or_more_within_1km_pct": share(b.dist_park_m <= 900),
     "people_with_no_mapped_park_within_2km_pct": share(b.dist_any_park_m > 2000),
     "people_with_no_park_of_1ha_or_more_within_2km_pct": share(b.dist_park_m > 2000),
     "people_with_hospital_or_clinic_within_1km_pct": share(b.dist_health_m <= 900),
     "people_with_civic_building_within_1km_pct": share(b.dist_civic_m <= 900),
     "people_with_neither_civic_nor_park_within_1km_pct": share((b.dist_civic_m > 900) & (b.dist_any_park_m > 900)),
     "cells_with_park_share_over_10pct_pct": round(float((b.park_share >= .1).mean() * 100), 1),
     "park_area_inside_boundary_km2": round(float(b.park_share.sum() * .09), 1),
     "median_park_share_1km_pct": round(float(b.park_share_1km.median() * 100), 1)}
corr = {}
for c in ["park_share", "park_share_1km", "dist_park_m", "dist_any_park_m", "major_road_km_per_sqkm", "dist_major_road_m", "health_facilities_2km", "dist_health_m", "civic_facilities_2km", "dist_civic_m"]:
    corr[c] = {sn: round(float(b[c].corr(b[f"lst_rel_{sn}"])), 2) for sn in ["winter", "pre_monsoon", "monsoon", "post_monsoon"]}
N["correlation_with_lst_rel"] = corr
# heavy overlap warning: facilities follow people, so check how closely
N["corr_health_count_vs_pop_density"] = round(float(b.health_facilities_2km.corr(b.nb1km_pop_density)), 2)
N["corr_road_density_vs_built_up_1km"] = round(float(b.major_road_km_per_sqkm.corr(b.nb1km_built_up)), 2)
# the wealth/density gradient: parks by built-up level
N["median_dist_any_park_m_by_density"] = {k: round(float(g.dist_any_park_m.median())) for k, g in b.groupby(pd.cut(b.nb1km_pop_density, [-1, 2000, 8000, 15000, 1e9], labels=["under 2k", "2k-8k", "8k-15k", "over 15k"]), observed=True)}
N["people_share_by_density_class_pct"] = {k: round(float(g.pop_2026.sum() / people * 100), 1) for k, g in b.groupby(pd.cut(b.nb1km_pop_density, [-1, 2000, 8000, 15000, 1e9], labels=["under 2k", "2k-8k", "8k-15k", "over 15k"]), observed=True)}
# how the park figure changes with the smallest park counted (share of a 300 m cell)
import sys; sys.path.insert(0, str(ROOT / "src"))
from urban_heat.features import neighbourhood as nb
ps = d.park_share.to_numpy().reshape(225, 234); bm = d.in_boundary.to_numpy()
N["park_access_sensitivity"] = {}
for thr in (0.0, 0.02, 0.05, 0.1, 0.25):
    dist = nb.distance_to(ps >= max(thr, 1e-6) if thr == 0 else ps >= thr).ravel()
    N["park_access_sensitivity"][f"smallest_park_{thr:.2f}_of_cell"] = {"within_1km_pct": round(float(d.pop_2026[bm & (dist <= 900)].sum() / people * 100), 1),
                                                                        "none_within_2km_pct": round(float(d.pop_2026[bm & (dist > 2000)].sum() / people * 100), 1)}
json.dump(N, open(ROOT / "data/processed/osm_report.json", "w"), indent=1)
print(json.dumps(N, indent=1))
