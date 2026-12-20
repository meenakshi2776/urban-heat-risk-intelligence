import json, os, time, zipfile
import planetary_computer, pystac_client
os.environ.update(GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="3", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR")
BBOX = [78.15, 17.15, 78.80, 17.75]
grid = make_grid(BBOX)
YEARS = range(2019, 2027)                    # shorten to range(2023, 2027) for a faster first run
SEASONS_TO_RUN = ["winter", "monsoon", "post_monsoon"]
CLOUD_LIMIT = {"winter": 60, "post_monsoon": 60, "monsoon": 90}   # whole-scene cloud; cloudy pixels are removed later

for season in SEASONS_TO_RUN:
    for year in YEARS:
        path = f"cells_{season}_{year}.npz"
        if os.path.exists(path):
            continue
        start = time.time()
        catalog = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",
                                            modifier=planetary_computer.sign_inplace)
        items = [i for i in catalog.search(
            collections=["landsat-c2-l2"], bbox=BBOX, datetime=season_range(season, year),
            query={"platform": {"in": ["landsat-8", "landsat-9"]}, "eo:cloud_cover": {"lt": CLOUD_LIMIT[season]}}).items()
            if i.id.endswith("_T1") and "lwir11" in i.assets]
        groups = {}
        for i in items:
            groups.setdefault((i.datetime.date().isoformat(), i.properties["platform"]), []).append(i)
        scenes = [process_scene({n: [i.assets[n].href for i in group] for n in ["lwir11", "red", "nir08", "qa_pixel"]}, grid)
                  for group in groups.values()]
        scenes = [s for s in scenes if s is not None]
        if not scenes:
            print(season, year, "no usable scenes")
            continue
        lst, index, water, count = composite(scenes)
        lst_cells, land_share = to_cells(lst)
        ndvi_cells, _ = to_cells(index)
        np.savez_compressed(path, lst=lst_cells, ndvi=ndvi_cells, land_share=land_share,
                            water_share=to_cells(water.astype("float32"))[0],
                            observations=to_cells(count.astype("float32"))[0],
                            dates=sorted(k[0] for k in groups))
        del scenes
        print(season, year, f"{len(groups)} dates, {time.time() - start:.0f} s")

t = grid["transform"]
json.dump({"crs": grid["crs"], "cell_m": 300, "left": t.c, "top": t.f, "bbox": BBOX}, open("grid.json", "w"))
with zipfile.ZipFile("seasons.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.write("grid.json")
    if os.path.exists("skipped.json"):
        z.write("skipped.json")
    for name in sorted(os.listdir(".")):
        if name.startswith("cells_") and name.endswith(".npz") and "_20" in name and any(s in name for s in SEASONS_TO_RUN):
            z.write(name)
print(f"Zip size: {os.path.getsize('seasons.zip') / 1e6:.1f} MB")
from google.colab import files
files.download("seasons.zip")
