"""Combine all 300 m layers into one table with a row per cell."""
import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely import contains_xy

YEARS = list(range(2014, 2027))
CELL = 300


def cell_centres(left, top, height, width):
    """UTM x and y of every cell centre, as (height, width) arrays."""
    x = left + CELL * (np.arange(width) + 0.5)
    y = top - CELL * (np.arange(height) + 0.5)
    return np.meshgrid(x, y)


def inside(polygon_utm, x, y):
    return contains_xy(polygon_utm, x.ravel(), y.ravel()).reshape(x.shape)


def build_table(left, top, years, landcover, elevation, population, boundary_utm, min_land=0.5):
    """years: {year: dict of arrays}. landcover/elevation/population: dicts of arrays. Returns DataFrame."""
    first = next(iter(years.values()))["lst"]
    height, width = first.shape
    x, y = cell_centres(left, top, height, width)
    lon, lat = Transformer.from_crs("EPSG:32644", "EPSG:4326", always_xy=True).transform(x, y)
    cols = {
        "row": np.repeat(np.arange(height), width), "col": np.tile(np.arange(width), height),
        "x_utm": x.ravel(), "y_utm": y.ravel(), "lon": lon.ravel(), "lat": lat.ravel(),
        "in_boundary": inside(boundary_utm, x, y).ravel(),
    }
    land = []
    for year, z in years.items():
        ok = z["land_share"] >= min_land          # a cell needs at least half its pixels to be clear land
        land.append(z["land_share"])
        cols[f"lst_{year}"] = np.where(ok, z["lst"], np.nan).ravel()
        cols[f"ndvi_{year}"] = np.where(ok, z["ndvi"], np.nan).ravel()
        cols[f"obs_{year}"] = np.where(ok, z["observations"], np.nan).ravel()
    cols["landsat_land_share"] = np.mean(land, axis=0).ravel()
    for name, values in landcover.items():
        cols[f"lc_{name}"] = values.ravel()
    for name, values in elevation.items():
        cols[f"elev_{name}"] = values.ravel()
    for year, values in population.items():
        cols[f"pop_{year}"] = values.ravel()
        cols[f"pop_density_{year}"] = (values / (CELL**2 / 1e6)).ravel()   # people per sq km
    table = pd.DataFrame({k: (v.astype("float32") if v.dtype == "float64" else v) for k, v in cols.items()})
    table.insert(0, "cell_id", np.arange(len(table), dtype="int32"))
    return table


def misalignment(a, b, shifts=range(-2, 3)):
    """Correlation of two layers when b is moved by (dy, dx) cells. A correct match peaks at (0, 0)."""
    result = {}
    for dy in shifts:
        for dx in shifts:
            moved = np.roll(np.roll(b, dy, axis=0), dx, axis=1)
            keep = np.isfinite(a) & np.isfinite(moved)
            keep[:3], keep[-3:], keep[:, :3], keep[:, -3:] = False, False, False, False
            result[(dy, dx)] = float(np.corrcoef(a[keep], moved[keep])[0, 1])
    return result
