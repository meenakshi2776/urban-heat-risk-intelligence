"""Uses small made-up arrays to test the code. They are not observations."""
import numpy as np
import rasterio

from urban_heat.processing import landsat

BBOX = [78.40, 17.40, 78.41, 17.41]


def write(path, value, grid, dtype="uint16"):
    data = np.full((grid["height"], grid["width"]), value, dtype)
    with rasterio.open(path, "w", driver="GTiff", count=1, dtype=dtype, **grid) as dst:
        dst.write(data, 1)
    return str(path)


def test_scaling_matches_usgs_example():
    # USGS: DN 44947 is about 302.6 kelvin
    assert abs(landsat.to_celsius(np.array([44947]))[0] - (302.63 - 273.15)) < 0.05
    assert np.isnan(landsat.to_celsius(np.array([0]))[0])


def test_cloud_bit_is_rejected_and_water_is_kept():
    assert list(landsat.is_clear(np.array([1 << 6, 1 << 3, 1, 1 << 7]))) == [True, False, False, True]


def test_grid_edges_follow_landsat_pixels():
    transform = landsat.make_grid(BBOX)["transform"]
    assert transform.c % 30 == 15 and transform.f % 30 == 15


def test_scene_processing_and_save(tmp_path):
    grid = landsat.make_grid(BBOX)
    values = {"lwir11": 45000, "red": 10000, "nir08": 20000, "qa_pixel": 64}
    assets = {k: [write(tmp_path / f"{k}.tif", v, grid)] for k, v in values.items()}
    lst, index = landsat.process_scene(assets, grid)
    assert np.allclose(lst, 29.66, atol=0.01)
    assert np.allclose(index, 0.647, atol=0.001)
    landsat.save_layer(tmp_path / "out.tif", lst, grid, 100)
    with rasterio.open(tmp_path / "out.tif") as src:
        assert abs(src.read(1)[0, 0] * src.scales[0] - 29.66) < 0.01
