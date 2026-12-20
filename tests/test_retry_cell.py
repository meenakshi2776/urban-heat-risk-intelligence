"""The network and signing are replaced with stand-ins."""
import time

import planetary_computer

from urban_heat.config import ROOT


def test_retry_uses_a_new_link(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(planetary_computer, "sign", lambda href: href + "?new")
    seen = []

    def flaky(href, grid, nodata):
        seen.append(href)
        if len(seen) == 1:
            raise OSError("expired")
        return "data"

    cell = {"read_to_grid": flaky}
    monkeypatch.setenv("CPL_VSIL_CURL_NON_CACHED", "")
    exec((ROOT / "scripts/retry_cell.py").read_text(), cell)
    assert cell["read_to_grid"]("https://x/file.tif?old", None, 0) == "data"
    assert seen == ["https://x/file.tif?old", "https://x/file.tif?new"]
