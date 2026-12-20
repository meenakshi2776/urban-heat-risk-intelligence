import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from app import common as C

sn = C.season()
C.setup("Neighbourhood analysis", "Compare parts of the city. No official ward boundaries were available, so the city is cut into 2.4 km square areas (8 x 8 cells of 300 m).")
df = C.require_data()
C.note("**These are grid squares, not wards or named neighbourhoods.** Their labels (for example R12C14) are row and column codes; the table gives each area's centre so you can find it on the map. "
       + C.BOUNDARY_NOTE)

t = C.area_table(df, sn, f"hvi_{sn}", f"class_{sn}")
c1, c2 = st.columns(2)
min_people = c1.slider("Hide areas with fewer people than", 0, 50000, 5000, step=1000)
full_only = c1.checkbox("Hide partial squares at the edge of the boundary (under 16 cells)", value=True)
sort_by = c2.selectbox("Rank areas by", ["vulnerability_score", "surface_temp_rel_c", "people", "ndvi", "tree_share_pct", "built_share_pct", "people_per_km2"],
                       format_func=lambda x: {"vulnerability_score": "Vulnerability score (0-100)", "surface_temp_rel_c": "Surface temperature vs median", "people": "People", "ndvi": "Greenness (NDVI)",
                                              "tree_share_pct": "Tree cover", "built_share_pct": "Built-up", "people_per_km2": "People per km2"}[x])
t = t[(t.people >= min_people) & (t.cells >= (16 if full_only else 1))].sort_values(sort_by, ascending=sort_by in ("ndvi", "tree_share_pct")).reset_index(drop=True)
if t.empty:
    st.warning("No areas have that many people. Lower the limit.")
    st.stop()
t.insert(0, "rank", np.arange(1, len(t) + 1))
st.subheader(f"{len(t)} areas, {C.SEASON_LABEL[sn]}")
st.dataframe(t.rename(columns={"area_id": "area", "surface_temp_rel_c": "surface temp vs median (C)", "vulnerability_score": "vulnerability score", "tree_share_pct": "tree cover %",
                               "built_share_pct": "built-up %", "top_fifth_cells_pct": "% cells in top fifth", "area_km2": "km2"}), width="stretch", hide_index=True, height=330)
C.csv_button(t, f"areas_{sn}.csv")

st.subheader("Compare areas")
labels = {r.area_id: f"{r.area_id} ({r.lat:.2f} N, {r.lon:.2f} E)" for r in t.itertuples()}
pick = st.multiselect("Choose two to four areas", list(labels), default=list(labels)[:3], format_func=lambda a: labels[a], max_selections=4)
if len(pick) < 2:
    st.info("Pick at least two areas to compare.")
else:
    metrics = {"surface_temp_rel_c": "Surface temp vs median (C)", "vulnerability_score": "Vulnerability score", "people_per_km2": "People per km2", "tree_share_pct": "Tree cover %", "built_share_pct": "Built-up %", "ndvi": "NDVI"}
    sel = t[t.area_id.isin(pick)]
    left, right = st.columns([1.1, 1])
    with left:
        fig = go.Figure()
        colours = [C.GREEN, C.ORANGE, C.BLUE, "#8a8578"]
        for i, r in enumerate(sel.itertuples()):
            # each bar is the area's rank among all listed areas on that measure (100 = highest), so unlike units can share one axis
            pct = [float((t[m] <= getattr(r, m)).mean() * 100) for m in metrics]
            fig.add_trace(go.Bar(name=r.area_id, x=list(metrics.values()), y=pct, marker_color=colours[i % 4],
                                 customdata=[getattr(r, m) for m in metrics], hovertemplate="%{x}<br>value %{customdata}<br>higher than %{y:.0f}% of areas<extra>" + r.area_id + "</extra>"))
        fig.update_layout(barmode="group", height=360, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(title="percentile among listed areas", range=[0, 105], gridcolor=C.LINE), plot_bgcolor=C.SURFACE,
                          paper_bgcolor=C.SURFACE, font=dict(color=C.INK), legend=dict(orientation="h", y=1.12))
        st.plotly_chart(fig, width="stretch")
        st.caption("Bars show where each area stands among the listed areas (100 = highest), because the measures have different units. Hover for real values.")
    with right:
        sub = df.assign(hit=df.area_id.isin(pick))
        rgba = C.class_colours(sub[f"class_{sn}"], hide=~sub.hit.to_numpy())
        tip = C.tip_series(sub, [("Area", "area_id", "{}"), ("Surface temp vs median", f"lst_rel_{sn}", "{:+.1f} C"), ("People per km2", "people_per_km2", "{:,.0f}")])
        C.draw_map(sub, rgba, tip, height=360, key="nb_map", focus=sub.hit.to_numpy())
        st.caption("Selected areas are coloured by vulnerability class; all other cells are muted.")
    show = sel.set_index("area_id")[list(metrics) + ["people", "area_km2"]].rename(columns=metrics).T
    st.dataframe(show, width="stretch")
