import json, os, zipfile
BBOX = [78.15, 17.15, 78.80, 17.75]
grid = make_grid(BBOX)
PATH = "GIS/Population/Global_2015_2030/R2025A/{y}/IND/v1/100m/constrained/ind_pop_{y}_CN_100m_R2025A_v1.tif"
HOSTS = ["https://data.worldpop.org/", "https://worldpop-public-data.soton.ac.uk/"]
log = {}
for year in (2020, 2026):
    local = f"ind_pop_{year}.tif"
    download([host + PATH.format(y=year) for host in HOSTS], local)
    counts, transform = read_window(local, BBOX)
    os.remove(local)                      # free the disk; only Hyderabad is kept
    cells = counts_to_cells(counts, transform, grid)
    assert cells.shape == (225, 234), cells.shape
    np.savez_compressed(f"population_{year}_cells.npz", people=cells)
    log[year] = {"people_in_window_before": round(float(counts.sum())),
                 "people_on_grid_after": round(float(cells.sum())),
                 "max_people_per_cell": round(float(cells.max())),
                 "cells_with_people": int((cells > 0).sum())}
    print(year, log[year])
json.dump({"source": [h + PATH for h in HOSTS], "release": "R2025A v1 (alpha, may change)", "check": log},
          open("population_sources.json", "w"), indent=2)
with zipfile.ZipFile("population.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for name in ["population_2020_cells.npz", "population_2026_cells.npz", "population_sources.json"]:
        z.write(name)
from google.colab import files
files.download("population.zip")
