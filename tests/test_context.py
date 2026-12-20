import numpy as np

from urban_heat.processing import context


def way(role, coords):
    return {"type": "way", "role": role, "geometry": [{"lon": x, "lat": y} for x, y in coords]}


def test_relation_with_split_outline_and_hole():
    element = {"members": [
        way("outer", [(0, 0), (4, 0), (4, 4)]),        # outline in two pieces
        way("outer", [(4, 4), (0, 4), (0, 0)]),
        way("inner", [(1, 1), (2, 1), (2, 2), (1, 2), (1, 1)])]}
    polygon = context.relation_polygon(element)
    assert abs(polygon.area - 15) < 1e-9
    assert context.relation_polygon({"members": []}) is None


def test_class_fractions_ignore_missing_pixels():
    classes = np.array([[10, 10, 50, 255], [10, 80, 50, 255]], "uint8")
    fractions, valid = context.class_fractions(classes, size=2)
    assert fractions["tree_cover"][0, 0] == 0.75 and fractions["water"][0, 0] == 0.25
    assert fractions["built_up"][0, 1] == 1.0 and valid[0, 1] == 0.5
    total = sum(f[0, 0] for f in fractions.values())
    assert abs(total - 1) < 1e-6
