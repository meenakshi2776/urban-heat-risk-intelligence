import numpy as np
import plotly.graph_objects as go
import streamlit as st
from app import common as C

sn = C.season()
C.setup("Hyderabad heat map", "Mid-morning land surface temperature seen by Landsat 8 and 9, shown as degrees warmer or cooler than the area median on the same dates.")
df = C.require_data().copy()
C.note("**Surface temperature is not air temperature.** It is the skin of the ground and roofs at about 10:30 IST, on clear days only. "
       "It does not show the afternoon peak, night-time heat or how it feels outdoors.")

layer = st.radio("Layer", ["Surface temperature, relative (C)", "Greenness (NDVI)", "Model estimate on unseen areas (C)", "Observed minus model estimate (C)"], horizontal=True)
df["pred_err"] = df[f"lst_rel_{sn}"] - df[f"pred_{sn}"]
spec = {"Surface temperature, relative (C)": (f"lst_rel_{sn}", -5, 5, C.HEAT_STOPS, "{:+.1f} C", (-10.0, 10.0), 0.1),
        "Greenness (NDVI)": (f"ndvi_{sn}", 0.1, 0.7, C.GREEN_STOPS, "{:.2f}", (-0.2, 1.0), 0.01),
        "Model estimate on unseen areas (C)": (f"pred_{sn}", -5, 5, C.HEAT_STOPS, "{:+.1f} C", (-10.0, 10.0), 0.1),
        "Observed minus model estimate (C)": ("pred_err", -3, 3, C.HEAT_STOPS, "{:+.1f} C", (-8.0, 8.0), 0.1)}
col, lo, hi, stops, fmt, bounds, stp = spec[layer]

f1, f2, f3 = st.columns(3)
rng = f1.slider("Show cells in this range", bounds[0], bounds[1], bounds, step=stp)
min_people = f2.slider("At least this many people per cell", 0, 2000, 0, step=50)
land = f3.selectbox("Dominant land cover", ["All", "Built-up above 50%", "Trees above 25%", "Grass or open land above 50%", "Crops above 50%"])
mask = df[col].between(*rng)
mask &= df.people >= min_people
if land == "Built-up above 50%": mask &= df.built_share > .5
elif land == "Trees above 25%": mask &= df.tree_share > .25
elif land == "Grass or open land above 50%": mask &= (df.grass_share + df.bare_share) > .5
elif land == "Crops above 50%": mask &= df.crop_share > .5
sub = df[mask].reset_index(drop=True)
if sub.empty:
    st.warning("No cells match these filters. Widen the range or lower the population limit.")
    st.stop()

C.show_legend(stops, [f"{lo:+g}" if "C" in fmt else f"{lo:g}", "", "", "", "", f"{hi:+g}" if "C" in fmt else f"{hi:g}"])
tip = C.tip_series(sub, [(layer.split(" (")[0], col, fmt), ("People", "people", "{:,.0f}"), ("Tree cover", "tree_share", "{:.0%}"), ("Built-up", "built_share", "{:.0%}")])
C.draw_map(sub, C.colour_scale(sub[col], lo, hi, stops), tip, key="heat_map")
st.caption(f"{len(sub):,} of {len(df):,} cells shown, {C.SEASON_LABEL[sn]}. Grey cells have no usable observation. Basemap (c) CARTO, (c) OpenStreetMap contributors.")

a, b = st.columns([1, 1])
with a:
    st.subheader("Distribution of the shown cells")
    fig = go.Figure(go.Histogram(x=sub[col].dropna(), nbinsx=50, marker_color=C.GREEN, hovertemplate="%{x}: %{y} cells<extra></extra>"))
    fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), plot_bgcolor=C.SURFACE, paper_bgcolor=C.SURFACE, yaxis=dict(title="cells", gridcolor=C.LINE), xaxis=dict(title=layer), font=dict(color=C.INK))
    st.plotly_chart(fig, width="stretch")
with b:
    st.subheader("Summary")
    v = sub[col].dropna()
    st.markdown(f"- Median {v.median():.2f}, middle 80% from {v.quantile(.1):.2f} to {v.quantile(.9):.2f}\n- People in shown cells: {C.fmt_int(sub.people.sum())}\n- Area shown: {len(sub) * 0.09:,.0f} km2")
    if layer.startswith("Model") or layer.startswith("Observed"):
        st.markdown("The model estimate comes from a model that never saw the 12 km block it predicts (see Model Performance). It explains about half of the Mar-May pattern, so large differences are expected.")
    out = sub[["cell_id", "lat", "lon", "people", col]].rename(columns={col: "value"})
    C.csv_button(out, f"heat_map_{sn}.csv")
with st.expander("What is the difference between surface temperature, air temperature, exposure and vulnerability?"):
    st.markdown("""
- **Land surface temperature (LST):** the temperature of the ground, roofs and canopy as measured from space. Dark roofs and bare soil can be much hotter than the air above them.
- **Air temperature:** what a thermometer in the shade reads. This project has no air-temperature data at neighbourhood scale.
- **Heat exposure:** how much heat a place and the people in it are subject to. Here it is approximated by relative surface temperature and population.
- **Heat vulnerability:** how likely people are to be harmed, depending on age, health, income, housing and access to cooling. This project does not have those, so its index is only a screening score (page *Heat Vulnerability*).
""")
