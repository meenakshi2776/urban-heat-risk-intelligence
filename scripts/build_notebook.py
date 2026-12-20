"""Build the Colab notebook from the tested processing module."""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
module = (ROOT / "src/urban_heat/processing/landsat.py").read_text()

intro = """# Phase 3 test: one Landsat scene over Hyderabad
Run with **Runtime > Run all**. No account or API key is needed for the data.
At the end a zip file downloads; upload it back to the chat."""

search = '''import json, zipfile
import matplotlib.pyplot as plt
import planetary_computer, pystac_client
from shapely.geometry import box, shape
from shapely.ops import unary_union

BBOX = [78.15, 17.15, 78.80, 17.75]   # download rectangle, not the city boundary
PERIOD = "2026-03-01/2026-05-31"      # pre-monsoon

catalog = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",
                                    modifier=planetary_computer.sign_inplace)
items = list(catalog.search(
    collections=["landsat-c2-l2"], bbox=BBOX, datetime=PERIOD,
    query={"platform": {"in": ["landsat-8", "landsat-9"]}}).items())
assert items, "No scenes found. Copy this message into the chat."

groups = {}
for item in items:
    key = (item.datetime.date().isoformat(), item.properties["platform"])
    groups.setdefault(key, []).append(item)

area = box(*BBOX)
def coverage(group):
    return unary_union([shape(i.geometry) for i in group]).intersection(area).area / area.area
def cloud(group):
    return sum(i.properties["eo:cloud_cover"] for i in group) / len(group)

for key in sorted(groups):
    print(key, f"covers {coverage(groups[key]):.0%}, scene cloud {cloud(groups[key]):.1f}%")
# Prefer full coverage, then least cloud
best = min(groups, key=lambda k: (-round(coverage(groups[k]), 2), cloud(groups[k])))
chosen = groups[best]
print("Chosen:", best, [i.id for i in chosen])'''

run = '''grid = make_grid(BBOX)
assets = {name: [i.assets[name].href for i in chosen]
          for name in ["lwir11", "red", "nir08", "qa_pixel"]}
lst, index = process_scene(assets, grid)
save_layer("lst_celsius.tif", lst, grid, 100)
save_layer("ndvi.tif", index, grid, 10000)

assert np.isfinite(lst).any(), "No clear pixels. Copy this message into the chat."
summary = {
    "date": best[0], "platform": best[1], "scene_ids": [i.id for i in chosen],
    "overpass_utc": chosen[0].datetime.isoformat(),
    "box_coverage": round(coverage(chosen), 4),
    "clear_fraction": round(float(np.isfinite(lst).mean()), 4),
    "lst_c_percentiles_1_50_99": np.nanpercentile(lst, [1, 50, 99]).round(2).tolist(),
    "ndvi_percentiles_1_50_99": np.nanpercentile(index, [1, 50, 99]).round(3).tolist(),
}
print(json.dumps(summary, indent=2))'''

export = '''fig, axes = plt.subplots(1, 2, figsize=(14, 6))
for ax, data, title, cmap in [(axes[0], lst, "Land surface temperature (°C)", "inferno"),
                              (axes[1], index, "NDVI", "YlGn")]:
    low, high = np.nanpercentile(data, [2, 98])
    fig.colorbar(ax.imshow(data, cmap=cmap, vmin=low, vmax=high), ax=ax, shrink=0.8)
    ax.set_title(f"{title}, {best[0]}")
    ax.axis("off")
plt.savefig("preview.png", dpi=110, bbox_inches="tight")
plt.show()

json.dump(summary, open("summary.json", "w"), indent=2)
with zipfile.ZipFile("landsat_test.zip", "w") as z:
    for name in ["lst_celsius.tif", "ndvi.tif", "summary.json", "preview.png"]:
        z.write(name)
import os
print(f"Zip size: {os.path.getsize('landsat_test.zip') / 1e6:.1f} MB (chat upload limit is 30 MB)")
from google.colab import files
files.download("landsat_test.zip")'''

nb = nbf.v4.new_notebook()
nb.cells = [nbf.v4.new_markdown_cell(intro),
            nbf.v4.new_code_cell("%pip install -q pystac-client planetary-computer rasterio")]
nb.cells += [nbf.v4.new_code_cell(source) for source in (module, search, run, export)]
nbf.validate(nb)
(ROOT / "notebooks").mkdir(exist_ok=True)
nbf.write(nb, ROOT / "notebooks/01_landsat_test_scene.ipynb")
for source in (module, search, run, export):
    compile(source, "cell", "exec")
print("notebook built")
