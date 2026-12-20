import geopandas as gpd
import numpy as np
from shapely.affinity import translate
from shapely.geometry import LineString, Point, box

from urban_heat.features import osm

LEFT, TOP, R, C = 0, 1200, 4, 4          # a 4 x 4 grid of 300 m cells, upper-left corner at (0, 1200)


def gdf(geoms, **cols):
    return gpd.GeoDataFrame({**cols, "geometry": geoms}, crs="EPSG:32644")


def test_area_share_whole_and_half_cells():
    s = osm.area_share(gdf([box(0, 900, 300, 1200), box(300, 900, 450, 1200)]), LEFT, TOP, R, C)
    assert s[0, 0] == 1 and abs(s[0, 1] - 0.5) < 1e-6 and s.sum() == 1.5


def test_line_length_is_split_between_cells_and_totals_correctly():
    n = osm.line_length(gdf([LineString([(0, 750), (600, 750)])]), LEFT, TOP, R, C)
    assert abs(n[1, 0] - 300) < 1e-6 and abs(n[1, 1] - 300) < 1e-6 and abs(n.sum() - 600) < 1e-6


def test_points_and_focal_sum():
    c = osm.point_count(gdf([Point(150, 1050), Point(160, 1060), Point(1000, 100)]), LEFT, TOP, R, C)
    assert c[0, 0] == 2 and c[3, 3] == 1 and c.sum() == 3
    assert osm.focal_sum(c, 1)[0, 1] == 2


def test_elements_to_gdf_handles_ways_relations_and_nodes():
    square = [{"lon": x, "lat": y} for x, y in [(78.3, 17.3), (78.4, 17.3), (78.4, 17.4), (78.3, 17.4), (78.3, 17.3)]]
    els = [{"type": "way", "id": 1, "tags": {"leisure": "park", "name": "P"}, "geometry": square},
           {"type": "way", "id": 2, "tags": {"highway": "primary"}, "geometry": square[:3]},
           {"type": "node", "id": 3, "tags": {"amenity": "hospital"}, "lon": 78.35, "lat": 17.35},
           {"type": "relation", "id": 4, "tags": {"leisure": "park"}, "members": [{"type": "way", "role": "outer", "geometry": square}]}]
    assert len(osm.elements_to_gdf(els, "polygon")) == 2                 # the way and the relation; roads and nodes are not areas
    assert osm.elements_to_gdf(els, "line").geometry.iloc[0].geom_type == "LineString"
    pts = osm.elements_to_gdf(els, "point")
    assert len(pts) == 3 and all(g.geom_type == "Point" for g in pts.geometry)   # the node, plus the middle of each area


def test_build_features_end_to_end():
    # use real map coordinates near Hyderabad, because the data round-trips through longitude and latitude
    x0, y0 = 196755.0, 1964835.0 - 1200
    move = lambda g: translate(g, x0, y0)
    parks = gdf([move(box(0, 900, 300, 1200))]).to_crs("EPSG:4326")
    roads = gdf([move(LineString([(0, 750), (600, 750)]))]).to_crs("EPSG:4326")
    fac = gdf([move(Point(1050, 150)), move(Point(1060, 160))], category=["health", "civic"]).to_crs("EPSG:4326")
    f = osm.build_features(parks, roads, fac, x0, y0 + 1200, R, C)
    assert f["park_share"][0, 0] > 0.99 and f["dist_park_m"][0, 0] == 0 and f["dist_park_m"][0, 2] == 600 and f["dist_any_park_m"][0, 0] == 0
    assert abs(f["major_road_km_per_sqkm"][1, 0] - 0.3 / 0.09) < 0.15
    assert f["health_facilities_2km"][3, 3] == 1 and f["dist_civic_m"][3, 3] == 0


def test_close_points_are_merged_but_far_points_are_kept():
    pts = gdf([Point(0, 0), Point(10, 5), Point(25, 0), Point(500, 500), Point(900, 900)])
    kept = osm.merge_close_points(pts, 40)
    assert len(kept) == 3                                     # first three are one place (chain within 40 m)
    assert len(osm.merge_close_points(gdf([Point(0, 0)]), 40)) == 1
    assert len(osm.merge_close_points(gdf([Point(0, 0), Point(1000, 0)]), 40)) == 2
