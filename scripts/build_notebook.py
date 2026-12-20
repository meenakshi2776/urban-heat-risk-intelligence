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
lst, index, _ = process_scene(assets, grid)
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

years_intro = """# Phase 3: pre-monsoon (March-May) composites, 2014-2026
Run with **Runtime > Run all**. It may take a while. If it stops partway, run all again:
finished years are skipped as long as the Colab session is still open.
Upload `landsat_years.zip` to the chat when it downloads."""

years_run = '''import os, time, zipfile, json
import planetary_computer, pystac_client
os.environ.update(GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="3",
                  GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR")
BBOX = [78.15, 17.15, 78.80, 17.75]
grid = make_grid(BBOX)

for year in range(2014, 2027):
    path = f"cells_{year}.npz"
    if os.path.exists(path):
        continue
    start = time.time()
    # Search inside the loop so that download links are freshly signed
    catalog = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",
                                        modifier=planetary_computer.sign_inplace)
    items = [i for i in catalog.search(
        collections=["landsat-c2-l2"], bbox=BBOX, datetime=f"{year}-03-01/{year}-05-31",
        query={"platform": {"in": ["landsat-8", "landsat-9"]},
               "eo:cloud_cover": {"lt": 60}}).items()
        if i.id.endswith("_T1") and "lwir11" in i.assets]
    groups = {}
    for i in items:
        groups.setdefault((i.datetime.date().isoformat(), i.properties["platform"]), []).append(i)
    if not groups:
        print(year, "no usable scenes")
        continue
    scenes = [process_scene({n: [i.assets[n].href for i in group]
                             for n in ["lwir11", "red", "nir08", "qa_pixel"]}, grid)
              for group in groups.values()]
    lst, index, water, count = composite(scenes)
    lst_cells, land_share = to_cells(lst)
    ndvi_cells, _ = to_cells(index)
    np.savez_compressed(path, lst=lst_cells, ndvi=ndvi_cells, land_share=land_share,
                        water_share=to_cells(water.astype("float32"))[0],
                        observations=to_cells(count.astype("float32"))[0],
                        dates=sorted(k[0] for k in groups))
    del scenes
    print(year, f"{len(groups)} dates, {time.time() - start:.0f} s")'''

years_export = '''t = grid["transform"]
json.dump({"crs": grid["crs"], "cell_m": 300, "left": t.c, "top": t.f,
           "bbox": BBOX, "months": "March-May"}, open("grid.json", "w"))
with zipfile.ZipFile("landsat_years.zip", "w") as z:
    z.write("grid.json")
    if os.path.exists("skipped.json"):
        z.write("skipped.json")
    for year in range(2014, 2027):
        if os.path.exists(f"cells_{year}.npz"):
            z.write(f"cells_{year}.npz")
print(f"Zip size: {os.path.getsize('landsat_years.zip') / 1e6:.1f} MB")
from google.colab import files
files.download("landsat_years.zip")'''

nb = nbf.v4.new_notebook()
nb.cells = [nbf.v4.new_markdown_cell(years_intro),
            nbf.v4.new_code_cell("%pip install -q pystac-client planetary-computer rasterio")]
retry = (ROOT / "scripts/retry_cell.py").read_text()
skip = (ROOT / "scripts/skip_cell.py").read_text()
nb.cells += [nbf.v4.new_code_cell(source) for source in (module, retry, skip, years_run, years_export)]
nbf.validate(nb)
nbf.write(nb, ROOT / "notebooks/02_landsat_yearly.ipynb")
for source in (years_run, years_export):
    compile(source, "cell", "exec")
print("yearly notebook built")
