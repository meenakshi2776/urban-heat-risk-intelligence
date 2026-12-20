"""Made-up rasters only. They test the arithmetic, not real population."""
import numpy as np
from rasterio.transform import Affine

from urban_heat.processing import landsat, population

BBOX = [78.30, 17.30, 78.40, 17.40]


def lonlat_block(total, grid):
    """Counts spread evenly over a lon/lat block that lies well inside the grid."""
    west, south = 78.30, 17.30
    step = 3 / 3600
    n = 330                                  # about 0.275 degrees, about 30 km
    transform = Affine(step, 0, west, 0, -step, south + n * step)
    return np.full((n, n), total / n**2), transform


def test_pixel_area_is_about_one_hectare():
    area = population.pixel_area_km2(Affine(3 / 3600, 0, 78, 0, -3 / 3600, 17.5), 3)
    assert np.allclose(area, 0.0088, atol=0.0008)


def test_total_people_is_kept_and_grid_shape_matches():
    grid = landsat.make_grid([78.15, 17.15, 78.80, 17.75])
    counts, transform = lonlat_block(1_000_000, grid)
    cells = population.counts_to_cells(counts, transform, grid)
    assert cells.shape == (225, 234)
    assert abs(cells.sum() / 1_000_000 - 1) < 0.03
    assert (cells >= 0).all()


def test_cells_outside_the_data_are_empty():
    grid = landsat.make_grid([78.15, 17.15, 78.80, 17.75])
    counts, transform = lonlat_block(1_000_000, grid)
    cells = population.counts_to_cells(counts, transform, grid)
    assert cells[:5, :5].sum() == 0
