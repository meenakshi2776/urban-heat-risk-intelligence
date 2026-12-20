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
