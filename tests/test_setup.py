import geopandas as gpd
import shapely
from pyproj import CRS

from urban_heat.config import ROOT, load_settings


def test_analysis_crs_is_utm_44n_in_metres():
    crs = CRS.from_user_input(load_settings()["crs"]["analysis"])
    assert crs.to_epsg() == 32644
    assert crs.axis_info[0].unit_name == "metre"


def test_utm_zone_covers_hyderabad():
    area = CRS.from_user_input(load_settings()["crs"]["analysis"]).area_of_use
    assert area.west <= 78.47 <= area.east
    assert area.south <= 17.39 <= area.north


def test_data_folders_exist():
    for folder in load_settings()["paths"].values():
        assert (ROOT / folder).is_dir()


def test_download_box_is_ordered_and_larger_than_study_area():
    area = load_settings()["study_area"]
    west, south, east, north = area["download_bbox"]
    assert west < east and south < north
    box = gpd.GeoSeries([shapely.box(west, south, east, north)], crs="EPSG:4326")
    km2 = box.to_crs(load_settings()["crs"]["analysis"]).area.iloc[0] / 1e6
    assert km2 > area["expected_area_km2"]
