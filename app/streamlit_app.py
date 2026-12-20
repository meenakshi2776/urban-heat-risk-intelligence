"""Urban Heat Risk and Cooling Access Intelligence: Hyderabad. Entry point: `streamlit run app/streamlit_app.py`."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from app import common as C

st.set_page_config(page_title="Hyderabad urban heat risk", page_icon=None, layout="wide", initial_sidebar_state="expanded")

pages = [st.Page("views/overview.py", title="Overview Dashboard", default=True),
         st.Page("views/heat_map.py", title="Hyderabad Heat Map", url_path="heat-map"),
         st.Page("views/neighbourhoods.py", title="Neighbourhood Analysis", url_path="neighbourhoods"),
         st.Page("views/green_cover.py", title="Green Cover Analysis", url_path="green-cover"),
         st.Page("views/vulnerability.py", title="Heat Vulnerability", url_path="vulnerability"),
         st.Page("views/priorities.py", title="Cooling Intervention Priorities", url_path="priorities"),
         st.Page("views/model_performance.py", title="Model Performance", url_path="models"),
         st.Page("views/methodology.py", title="Data Sources and Methodology", url_path="methodology")]
nav = st.navigation(pages)
with st.sidebar:
    st.markdown("**Season**")
    st.selectbox("Season", C.SEASONS, format_func=lambda k: C.SEASON_LABEL[k], key="season", label_visibility="collapsed")
    st.caption("Applies to every page that shows a season. Mid-morning (about 10:30 IST) surface temperature only.")
    st.divider()
    st.caption(f"Static analysis, not live. Data built {C.last_updated()}. Boundary approximate (73% of the 2,053 km2 target).")
    st.caption(C.ATTRIBUTION)
nav.run()
