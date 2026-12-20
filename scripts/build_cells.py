"""Phase 4: combine all raw layers into data/processed/cells.parquet. Run: python scripts/build_cells.py"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from urban_heat.processing import stack  # noqa: E402

raw = ROOT / "data/raw"
grid = json.load(open(raw / "landsat_years/grid.json"))
years = {y: dict(np.load(raw / f"landsat_years/cells_{y}.npz")) for y in stack.YEARS}
wc = np.load(raw / "context/worldcover_2021_cells.npz")
el = np.load(raw / "context/elevation_cells.npz")
landcover = {k: wc[k] for k in wc.files}
elevation = {k: el[k] for k in el.files}
population = {y: np.load(raw / f"population/population_{y}_cells.npz")["people"] for y in (2020, 2026)}
boundary = gpd.read_file(ROOT / "data/processed/boundary_approx.geojson").to_crs(grid["crs"]).geometry.union_all()

table = stack.build_table(grid["left"], grid["top"], years, landcover, elevation, population, boundary)
table.to_parquet(ROOT / "data/processed/cells.parquet", index=False)
print(table.shape, "cells in boundary:", int(table.in_boundary.sum()))
