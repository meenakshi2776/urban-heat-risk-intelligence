import numpy as np
from shapely.geometry import box

from urban_heat.processing import stack


def layer(value, shape=(4, 5)):
    return np.full(shape, value, "float32")


def test_table_has_one_row_per_cell_and_flags_boundary():
    z = {"lst": layer(40), "ndvi": layer(0.3), "observations": layer(5), "land_share": layer(1)}
    z["land_share"][0, 0] = 0.2                       # mostly water: should be blanked
    boundary = box(1000, 1000 + 300 * 2, 1000 + 300 * 2, 1000 + 300 * 4)   # first 2 columns, rows 0-1
    table = stack.build_table(1000, 1000 + 300 * 4, {2014: z}, {"built_up": layer(0.5)},
                              {"mean": layer(500)}, {2026: layer(90)}, boundary)
    assert len(table) == 20 and table.cell_id.is_unique
    assert np.isnan(table.loc[0, "lst_2014"]) and table.loc[1, "lst_2014"] == 40
    assert table.in_boundary.sum() == 4
    assert abs(table.loc[0, "pop_density_2026"] - 1000) < 0.01   # 90 people in 0.09 sq km


def test_centres_are_half_a_cell_inside_the_corner():
    x, y = stack.cell_centres(1000, 2000, 2, 3)
    assert x[0, 0] == 1150 and y[0, 0] == 1850 and x[0, 2] == 1750 and y[1, 0] == 1550


def test_misalignment_peaks_at_zero_for_matching_layers():
    rng = np.random.default_rng(1)
    a = rng.normal(size=(40, 40)).cumsum(0).cumsum(1)
    scores = stack.misalignment(a, a + rng.normal(scale=0.1, size=a.shape))
    assert max(scores, key=scores.get) == (0, 0)
