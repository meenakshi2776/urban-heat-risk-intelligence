"""Every page must run without an exception, with default and non-default seasons."""
from pathlib import Path
import sys
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PAGES = ["overview", "heat_map", "neighbourhoods", "green_cover", "vulnerability", "priorities", "model_performance", "methodology"]
pytestmark = pytest.mark.skipif(not (ROOT / "app_data" / "cells.parquet").exists(), reason="app_data not built")


@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize("season", ["pre_monsoon", "monsoon"])
def test_page_runs(page, season):
    at = AppTest.from_file(str(ROOT / "app" / "views" / f"{page}.py"), default_timeout=90)
    at.session_state["season"] = season
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.title) == 1


def test_entry_point_runs():
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=90)
    at.run()
    assert not at.exception, [e.value for e in at.exception]


def test_pdf_report_builds():
    from app import common as C, report
    df = C.load_cells.__wrapped__()
    pdf = report.build_pdf(df, "pre_monsoon")
    assert pdf[:4] == b"%PDF" and len(pdf) > 20000
