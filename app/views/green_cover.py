import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from app import common as C

sn = C.season()
C.setup("Green cover analysis", "How much green there is, who lives near it, and how it lines up with surface temperature.")
df = C.require_data()
C.note("Greenness (NDVI) is measured from the same satellite images as surface temperature, so some of its link to cooler ground is built in. Tree cover comes from WorldCover 2021, a separate source. "
       "A mapped park in OpenStreetMap may not be open, shaded or reachable on foot. " + C.BOUNDARY_NOTE)

w = df.people / df.people.sum()
C.stat_row([("Area-average tree cover", f"{df.tree_share.mean() * 100:.1f}%", "WorldCover 2021, share of cell"),
            ("People-weighted tree cover", f"{(df.tree_share * w).sum() * 100:.1f}%", "what the average resident has nearby"),
            ("Area-average NDVI", f"{df[f'ndvi_{sn}'].mean():.2f}", C.SEASON_SHORT[sn]),
            ("People-weighted NDVI", f"{(df[f'ndvi_{sn}'].fillna(df[f'ndvi_{sn}'].mean()) * w).sum():.2f}", "lower means residents have less green")])

st.subheader("Map")
lay = st.radio("Show", ["Tree cover (share of cell)", "Greenness (NDVI)", "Distance to nearest mapped park (m)"], horizontal=True)
spec = {"Tree cover (share of cell)": ("tree_share", 0, 0.5, "{:.0%}"), "Greenness (NDVI)": (f"ndvi_{sn}", 0.1, 0.7, "{:.2f}"), "Distance to nearest mapped park (m)": ("dist_any_park_m", 0, 3000, "{:,.0f} m")}
col, lo, hi, fmt = spec[lay]
stops = C.GREEN_STOPS if "park" not in lay else list(reversed(C.GREEN_STOPS))
C.show_legend(stops, [f"{lo:g}", "", "", "", f"{hi:g}" + ("+" if "park" in lay else "")])
tip = C.tip_series(df, [(lay.split(" (")[0], col, fmt), ("Surface temp vs median", f"lst_rel_{sn}", "{:+.1f} C"), ("People", "people", "{:,.0f}")])
C.draw_map(df, C.colour_scale(df[col], lo, hi, stops), tip, height=500, key="green_map")

a, b = st.columns(2)
with a:
    st.subheader("Trees and surface temperature")
    bands = pd.cut(df.tree_share, [-0.001, 0.02, 0.05, 0.1, 0.25, 1.0], labels=["under 2%", "2-5%", "5-10%", "10-25%", "over 25%"])
    g = df.groupby(bands, observed=True)[f"lst_rel_{sn}"].agg(["median", "count"]).reset_index()
    fig = go.Figure(go.Bar(x=g.tree_share.astype(str), y=g["median"], marker_color=C.GREEN, customdata=g["count"], hovertemplate="%{x}: median %{y:+.2f} C in %{customdata} cells<extra></extra>"))
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(title="median surface temp vs area (C)", gridcolor=C.LINE), xaxis=dict(title="tree cover in the cell"), plot_bgcolor=C.SURFACE, paper_bgcolor=C.SURFACE, font=dict(color=C.INK))
    st.plotly_chart(fig, width="stretch")
    st.caption("An association across places. Cells with more trees differ in other ways too (soil, buildings, use), so this does not show that adding trees causes the difference.")
with b:
    st.subheader("Who lives near a mapped park?")
    kind = st.radio("Count parks that are", ["of any size", "about 1 ha or larger (fills at least 10% of a 300 m cell)"])
    km = st.slider("Straight-line distance (m)", 200, 3000, 900, step=100)
    dcol = "dist_any_park_m" if kind == "of any size" else "dist_park_m"
    near = df[dcol] <= km
    st.markdown(f"**{C.people_share(df, near):.0f}%** of people live within {km:,} m of a mapped park {kind.split(' (')[0]}; **{100 - C.people_share(df, near):.0f}%** do not.")
    d = pd.cut(df.people_per_km2, [-1, 2000, 8000, 15000, 1e9], labels=["under 2,000", "2,000-8,000", "8,000-15,000", "over 15,000"])
    r = df.assign(n=near).groupby(d, observed=True).apply(lambda x: x.loc[x.n, "people"].sum() / x.people.sum() * 100, include_groups=False)
    fig = go.Figure(go.Bar(x=r.index.astype(str), y=r.values, marker_color=C.BLUE, text=[f"{v:.0f}%" for v in r.values], textposition="outside"))
    fig.update_layout(height=250, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(title="% with a park in range", range=[0, 110], gridcolor=C.LINE), xaxis=dict(title="people per km2 around the cell"), plot_bgcolor=C.SURFACE, paper_bgcolor=C.SURFACE, font=dict(color=C.INK))
    st.plotly_chart(fig, width="stretch")
    st.caption("The answer depends strongly on which parks count: try both options. OpenStreetMap is volunteer-mapped; distances are straight-line, not walking routes.")
out = df[["cell_id", "lat", "lon", "people", "tree_share", f"ndvi_{sn}", "dist_any_park_m", "dist_park_m"]]
C.csv_button(out, f"green_cover_{sn}.csv")
