import pandas as pd

from app.common import area_table


def test_area_table_can_use_full_grid_centres_for_selected_cells():
    full = pd.DataFrame({
        "area_id": ["R1C1", "R1C1", "R1C1", "R1C1"],
        "cell_id": [1, 2, 3, 4],
        "lat": [17.0, 17.0, 17.02, 17.02],
        "lon": [78.0, 78.02, 78.0, 78.02],
        "people": [10, 20, 30, 40],
        "lst_rel_pre_monsoon": [1.0, 2.0, 3.0, 4.0],
        "ndvi_pre_monsoon": [0.1, 0.2, 0.3, 0.4],
        "tree_share": [0.1, 0.2, 0.3, 0.4],
        "built_share": [0.4, 0.3, 0.2, 0.1],
        "hvi_pre_monsoon": [20.0, 40.0, 60.0, 80.0],
        "class_pre_monsoon": [1, 2, 4, 5],
    })
    selected = full[full.cell_id.isin([1, 2])]

    result = area_table(
        selected, "pre_monsoon", "hvi_pre_monsoon", "class_pre_monsoon",
        reference_df=full,
    ).iloc[0]

    assert result.lat == 17.01
    assert result.lon == 78.01
    assert result.cells == 2
    assert result.people == 30
    assert result.tree_share_pct == 15.0
