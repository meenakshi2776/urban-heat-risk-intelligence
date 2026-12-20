"""Turn OpenStreetMap parks, roads and facilities into per-cell features on the 300 m grid."""
import geopandas as gpd
import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.transform import Affine
from shapely.geometry import LineString, Point, Polygon

from urban_heat.features import neighbourhood as nb
from urban_heat.processing.context import relation_polygon

CELL, SUB = 300, 10                       # 10 x 10 sub-pixels of 30 m per cell when measuring area


def elements_to_gdf(elements, kind, keep_tags=("name", "amenity", "leisure", "landuse", "highway")):
    """Overpass 'out geom' elements to a GeoDataFrame (EPSG:4326).
    kind: 'polygon' (areas), 'line' (roads) or 'point' (facilities, using the middle of any area)."""
    rows = []
    for e in elements:
        geom = None
        if e["type"] == "node":
            geom = Point(e["lon"], e["lat"]) if kind == "point" else None
        elif e["type"] == "way" and e.get("geometry"):
            xy = [(p["lon"], p["lat"]) for p in e["geometry"]]
            closed = len(xy) >= 4 and xy[0] == xy[-1]
            if kind == "line" and len(xy) >= 2:
                geom = LineString(xy)
            elif closed:
                poly = Polygon(xy)
                geom = poly if kind == "polygon" else poly.representative_point()
        elif e["type"] == "relation" and kind in ("polygon", "point"):
            poly = relation_polygon(e)
            if poly is not None and not poly.is_empty:
                geom = poly if kind == "polygon" else poly.representative_point()
        if geom is not None and not geom.is_empty:
            tags = e.get("tags", {})
            rows.append({"osm_id": e["id"], **{k: tags.get(k) for k in keep_tags}, "geometry": geom})
    return gpd.GeoDataFrame(rows, columns=["osm_id", *keep_tags, "geometry"], geometry="geometry", crs="EPSG:4326")


def area_share(polygons_utm, left, top, rows, cols):
    """Share (0 to 1) of every 300 m cell covered by the polygons, measured on a 30 m raster."""
    shape = (rows * SUB, cols * SUB)
    if len(polygons_utm) == 0:
        return np.zeros((rows, cols), "float32")
    mask = rasterize(((g, 1) for g in polygons_utm.geometry), out_shape=shape, transform=Affine(30, 0, left, 0, -30, top),
                     fill=0, dtype="uint8")
    return mask.reshape(rows, SUB, cols, SUB).mean(axis=(1, 3)).astype("float32")


def line_length(lines_utm, left, top, rows, cols, step=25):
    """Metres of line inside each cell. Lines are cut into short pieces and each piece is counted where its middle falls."""
    total = np.zeros((rows, cols))
    for geom in lines_utm.geometry:
        for part in getattr(geom, "geoms", [geom]):
            xy = np.asarray(shapely.segmentize(part, step).coords)
            mid, length = (xy[:-1] + xy[1:]) / 2, np.hypot(*(xy[1:] - xy[:-1]).T)
            c, r = np.floor((mid[:, 0] - left) / CELL).astype(int), np.floor((top - mid[:, 1]) / CELL).astype(int)
            ok = (r >= 0) & (r < rows) & (c >= 0) & (c < cols)
            np.add.at(total, (r[ok], c[ok]), length[ok])
    return total


def point_count(points_utm, left, top, rows, cols):
    total = np.zeros((rows, cols))
    if len(points_utm):
        c = np.floor((points_utm.geometry.x.to_numpy() - left) / CELL).astype(int)
        r = np.floor((top - points_utm.geometry.y.to_numpy()) / CELL).astype(int)
        ok = (r >= 0) & (r < rows) & (c >= 0) & (c < cols)
        np.add.at(total, (r[ok], c[ok]), 1)
    return total


def merge_close_points(points_utm, metres=40):
    """Keep one point for each group of points within `metres` of each other. The same hospital is often
    mapped twice (a point and a building), and would otherwise be counted twice."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    if len(points_utm) < 2:
        return points_utm
    xy = np.c_[points_utm.geometry.x, points_utm.geometry.y]
    pairs = np.array(sorted(cKDTree(xy).query_pairs(metres)))
    if len(pairs) == 0:
        return points_utm
    n = len(xy)
    _, label = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n)), directed=False)
    return points_utm.iloc[np.sort(np.unique(label, return_index=True)[1])]


def focal_sum(grid, radius_cells):
    from scipy import ndimage
    return ndimage.convolve(grid, nb.disk(radius_cells), mode="constant", cval=0.0)


def build_features(parks, roads, facilities, left, top, rows, cols, crs="EPSG:32644"):
    """All three inputs are GeoDataFrames in EPSG:4326 (facilities has a 'category' column: health or civic)."""
    parks, roads, facilities = (g.to_crs(crs) for g in (parks, roads, facilities))
    out = {}
    share = area_share(parks, left, top, rows, cols)
    out["park_share"] = share
    out["park_share_1km"] = nb.focal_mean(share.astype("float64"), 3).astype("float32")
    out["dist_park_m"] = nb.distance_to(share >= 0.1).astype("float32")          # a park of about 1 ha or more in the cell
    out["dist_any_park_m"] = nb.distance_to(share > 0).astype("float32")         # any mapped park, however small
    length = line_length(roads, left, top, rows, cols)
    out["major_road_km_per_sqkm"] = (length / 1000 / (CELL**2 / 1e6)).astype("float32")
    out["dist_major_road_m"] = nb.distance_to(length > 0).astype("float32")
    for cat in ("health", "civic"):
        n = point_count(merge_close_points(facilities[facilities.category == cat]), left, top, rows, cols)
        out[f"{cat}_facilities_2km"] = focal_sum(n, 7).astype("float32")
        out[f"dist_{cat}_m"] = nb.distance_to(n > 0).astype("float32")
    return out
