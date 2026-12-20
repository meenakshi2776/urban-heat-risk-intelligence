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
    lst, index, _ = landsat.process_scene(assets, grid)
    assert np.allclose(lst, 29.66, atol=0.01)
    assert np.allclose(index, 0.647, atol=0.001)
    landsat.save_layer(tmp_path / "out.tif", lst, grid, 100)
    with rasterio.open(tmp_path / "out.tif") as src:
        assert abs(src.read(1)[0, 0] * src.scales[0] - 29.66) < 0.01


def test_composite_takes_median_and_removes_water():
    dry = np.zeros((2, 2), bool)
    wet = np.array([[True, False], [False, False]])
    scenes = [(np.full((2, 2), t), np.full((2, 2), 0.3), wet) for t in (30.0, 40.0, 44.0)]
    lst, _, water, count = landsat.composite(scenes)
    assert water[0, 0] and np.isnan(lst[0, 0]) and lst[1, 1] == 40 and count[1, 1] == 3
    assert not landsat.composite([(s[0], s[1], dry) for s in scenes])[2].any()


def test_cells_average_only_valid_pixels():
    mean, share = landsat.to_cells(np.array([[1.0, np.nan], [3.0, np.nan]]), size=2)
    assert mean[0, 0] == 2 and share[0, 0] == 0.5
