"""OpenStreetMap outlines and land-cover summaries for 300 m cells."""
import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union

WORLDCOVER_CODES = {10: "tree_cover", 20: "shrubland", 30: "grassland", 40: "cropland",
                    50: "built_up", 60: "bare_sparse", 70: "snow_ice", 80: "water",
                    90: "wetland", 95: "mangroves", 100: "moss_lichen"}


def relation_polygon(element):
    """Build a polygon from an Overpass relation returned with 'out geom'."""
    outer, inner = [], []
    for member in element.get("members", []):
        if member["type"] == "way" and member.get("geometry"):
            line = LineString([(p["lon"], p["lat"]) for p in member["geometry"]])
            (inner if member.get("role") == "inner" else outer).append(line)
    if not outer:
        return None
    shell = unary_union(list(polygonize(unary_union(outer))))
    holes = unary_union(list(polygonize(unary_union(inner)))) if inner else None
    return shell.difference(holes) if holes is not None else shell


def class_fractions(classes, size=30, nodata=255):
    """Share of each WorldCover class in every size x size block (30 x 10 m = 300 m)."""
    height, width = classes.shape
    rows, cols = -(-height // size) * size, -(-width // size) * size
    padded = np.full((rows, cols), nodata, classes.dtype)
    padded[:height, :width] = classes
    blocks = padded.reshape(rows // size, size, cols // size, size)
    valid = (blocks != nodata).sum(axis=(1, 3))
    fractions = {}
    for code, name in WORLDCOVER_CODES.items():
        share = (blocks == code).sum(axis=(1, 3)) / np.maximum(valid, 1)
        fractions[name] = np.where(valid > 0, share, np.nan).astype("float32")
    return fractions, (valid / size**2).astype("float32")
