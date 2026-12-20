"""Phase 6 (part 2): add OSM features to features.parquet.
Usage: python scripts/add_osm_features.py [folder with osm_*.geojson] [output parquet]"""
import json, sys
from pathlib import Path
import geopandas as gpd
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from urban_heat.features import osm

src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/raw/osm"
target = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data/processed/features.parquet"
H, W = 225, 234
grid = json.load(open(ROOT / "data/raw/landsat_years/grid.json"))
parks, roads, fac = (gpd.read_file(src / f"osm_{n}.geojson") for n in ("parks", "roads", "facilities"))
feats = osm.build_features(parks, roads, fac, grid["left"], grid["top"], H, W)
table = pd.read_parquet(ROOT / "data/processed/features.parquet")
table = table.drop(columns=[c for c in feats if c in table.columns])
for name, values in feats.items():
    table[name] = values.ravel().astype("float32")
table.to_parquet(target, index=False)
inside = pd.read_parquet(ROOT / "data/processed/cells.parquet").in_boundary.to_numpy()
print("added", list(feats), "->", target)
print(table.loc[inside, list(feats)].describe().T[["min", "50%", "max"]].round(2).to_string())
