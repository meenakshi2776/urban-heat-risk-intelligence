"""Overpass is replaced by a stand-in: first a busy reply, then real-looking data."""
import time

import requests

from urban_heat.config import ROOT
from urban_heat.processing import context


class Reply:
    def __init__(self, payload):
        self.payload, self.status_code, self.text = payload, 200, str(payload)

    def json(self):
        return self.payload


def test_cell_survives_a_busy_server_and_builds_outlines(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(time, "sleep", lambda s: None)
    square = [{"lon": x, "lat": y} for x, y in [(78.3, 17.3), (78.4, 17.3), (78.4, 17.4), (78.3, 17.4), (78.3, 17.3)]]
    calls = []

    def post(url, data, **kwargs):
        calls.append(data["data"])
        if len(calls) == 1:
            return Reply({"remark": "runtime error: server busy"})
        if "out tags" in data["data"]:
            return Reply({"elements": [{"id": 1, "tags": {"name": "Test Corporation", "admin_level": "6"}}]})
        return Reply({"elements": [{"id": 1, "members": [{"type": "way", "role": "outer", "geometry": square}]}]})

    monkeypatch.setattr(requests, "post", post)
    cell = {"make_grid": lambda bbox: {}, "relation_polygon": context.relation_polygon}
    exec((ROOT / "scripts/osm_cell.py").read_text(), cell)
    assert cell["outlines"].iloc[0]["name"] == "Test Corporation"
    assert 100 < cell["outlines"].iloc[0]["area_km2"] < 130   # about 0.1 x 0.1 degree near 17 N
    assert (tmp_path / "osm_candidates.geojson").exists()
