from urban_heat.config import ROOT


def test_unreadable_date_is_skipped_and_reported(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def read(assets, grid):
        if "bad" in assets["red"][0]:
            raise OSError("unreadable")
        return "scene"

    cell = {"process_scene": read, "composite": lambda scenes: scenes}
    exec((ROOT / "scripts/skip_cell.py").read_text(), cell)
    results = [cell["process_scene"]({"red": [f"https://x/{n}.TIF?sig"]}, {}) for n in ("ok", "bad")]
    assert cell["composite"](results) == ["scene"]
    assert cell["skipped"] == ["bad.TIF"]
