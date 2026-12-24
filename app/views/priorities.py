import numpy as np
import streamlit as st
from app import common as C

sn = C.season()
C.setup("Cooling intervention priorities", "Where the combination of heat, crowding and lack of green is most persistent, and which kinds of measure are worth considering there.")
df = C.require_data()
C.note("**This page lists places to look at first, not places proven to need a particular fix, and it does not predict how much any measure would cool.** "
       "Real effects depend on design, maintenance, weather and who uses the space. Local surveys and the people who live there should decide. " + C.BOUNDARY_NOTE, warn=True)

c1, c2, c3 = st.columns(3)
need = c1.slider("In the highest fifth in at least this many seasons", 1, 4, 3)
min_people = c2.slider("At least this many people in the cell", 0, 2000, 100, step=50)
drivers = {"heat": "Surface heat", "people": "Crowding", "green_deficit": "Lack of green", "built_up": "Built-up", "park_distance": "Far from a park"}
pick = c3.multiselect("Where the cell ranks highest on", list(drivers), default=list(drivers), format_func=lambda k: drivers[k])
sel = (df.n_top_seasons >= need) & (df.people >= min_people) & df[f"driver_{sn}"].isin(pick)
chosen = df[sel]
if chosen.empty:
    st.warning("No cells match. Lower the number of seasons or the population limit.")
    st.stop()
C.stat_row([("Cells selected", C.fmt_int(len(chosen)), f"{len(chosen) * 0.09:,.0f} km2"), ("People in them", f"{chosen.people.sum() / 1e6:.2f} M", f"{chosen.people.sum() / df.people.sum() * 100:.0f}% of the area"),
            ("Average tree cover", f"{chosen.tree_share.mean() * 100:.1f}%", f"area average {df.tree_share.mean() * 100:.1f}%"), ("Typical density", f"{chosen.people_per_km2.median():,.0f}", "people per km2 (median)")])

C.show_legend(["#8f1f21", "#c9c3b6"], ["selected cells", "other cells"])
rgba = np.tile(np.array([200, 196, 188, 70]), (len(df), 1)); rgba[sel.to_numpy()] = [143, 31, 33, 230]
tip = C.tip_series(df, [("Seasons in highest fifth", "n_top_seasons", "{:.0f} of 4"), ("People", "people", "{:,.0f}"), ("Surface temp vs median", f"lst_rel_{sn}", "{:+.1f} C"), ("Tree cover", "tree_share", "{:.0%}"), ("Built-up", "built_share", "{:.0%}")])
C.draw_map(df, rgba, tip, key="prio_map")

st.subheader("Areas to look at first")
# Full-square context and selected-cell totals are kept separate.
t = C.area_table(df, sn, f"hvi_{sn}", f"class_{sn}")
selected_totals = chosen.groupby("area_id").agg(selected_cells=("cell_id", "size"), selected_people=("people", "sum"))
t = t.merge(selected_totals, left_on="area_id", right_index=True, how="inner")
t = t.sort_values("selected_people", ascending=False).head(25).reset_index(drop=True)
t.insert(0, "order", np.arange(1, len(t) + 1))
st.dataframe(t[["order", "area_id", "lat", "lon", "cells", "people", "selected_cells", "selected_people", "tree_share_pct", "built_share_pct", "surface_temp_rel_c", "people_per_km2"]].rename(
    columns={"area_id": "area", "cells": "all cells in square", "people": "all people in square", "selected_cells": "selected cells", "selected_people": "people in selected cells",
             "tree_share_pct": "tree cover %", "built_share_pct": "built-up %", "surface_temp_rel_c": "surface temp vs median (C)"}), width="stretch", hide_index=True)
st.caption("Coordinates and area-wide measures describe the full 2.4 km grid square. Selected-cell counts and population describe only cells matching the filters. Squares are ordered by selected population.")
C.csv_button(t, f"priority_areas_{sn}.csv", "Download priority areas (CSV)")
C.csv_button(chosen[["cell_id", "lat", "lon", "people", "n_top_seasons", f"driver_{sn}", f"hvi_{sn}"]], f"priority_cells_{sn}.csv", "Download selected cells (CSV)")

st.subheader("Measures to consider, and what the evidence supports")
st.markdown("""
| If the cell stands out for | Options often considered | What to keep in mind |
|---|---|---|
| Lack of green | Street and open-space trees with a watering plan; shade at bus stops, schools and markets | Tree canopy and shade are consistently linked to cooler ground and more comfortable walking, but young trees take years, and survival depends on water and space |
| Built-up | Cool or reflective roofs and surfaces; shaded walkways; small pocket parks | Cool roofs mainly cool the building and the surface; street-level effects are smaller and depend on the surroundings |
| Crowding | Places to cool down, drinking water, heat-health warnings and outreach | A service and communication task as much as a land task; this data cannot say who is at risk |
| Far from a park | New or opened-up green space | Needs land, access rules and local say; mapped parks here are mostly small |
| Surface heat | Combine the above, starting with what the cell lacks | Surface heat is not air temperature; check with local measurements before acting |
""")
st.caption("No temperature reduction is promised or estimated here. See Methodology for limits.")
