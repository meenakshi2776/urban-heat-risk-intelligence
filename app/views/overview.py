import plotly.graph_objects as go
import streamlit as st
from app import common as C
from app.report import build_pdf

sn = C.season()
C.setup("Hyderabad urban heat risk and cooling access", "Where mid-morning surface heat, crowding and a lack of green cover coincide across the Hyderabad core urban area, "
        "built only from open satellite and map data. A screening tool for comparing places, **not** a forecast and **not** an official health-risk measure.")
df = C.require_data()
C.note(C.BOUNDARY_NOTE, warn=True)

top = df[f"class_{sn}"] == 5
persistent = df.n_top_seasons >= 3
C.stat_row([
    ("Cells scored", C.fmt_int(df[f"hvi_{sn}"].notna().sum()), f"300 m squares, {C.SEASON_SHORT[sn]}"),
    ("People in the area", f"{df.people.sum() / 1e6:.1f} M", "modelled 2026 estimate (WorldPop)"),
    ("People in the highest fifth", f"{C.people_share(df, top):.0f}%", f"of cells scored, {C.SEASON_SHORT[sn]}"),
    ("People in persistent areas", f"{df.people[persistent].sum() / 1e6:.1f} M", "top fifth in 3 or more seasons"),
])

left, right = st.columns([1.35, 1])
with left:
    st.subheader(f"Relative heat vulnerability, {C.SEASON_LABEL[sn]}")
    C.show_legend(C.CLASS_COLOURS, ["lowest fifth", "", "", "", "highest fifth"])
    tip = C.tip_series(df, [("Class (1-5)", f"class_{sn}", "{:.0f}"), ("Score (0-100)", f"hvi_{sn}", "{:.0f}"), ("Surface temp vs area median", f"lst_rel_{sn}", "{:+.1f} C"),
                            ("People per km2", "people_per_km2", "{:,.0f}"), ("Tree cover", "tree_share", "{:.0%}")])
    C.draw_map(df, C.class_colours(df[f"class_{sn}"]), tip, key="overview_map")
    st.caption("Classes are fifths of cells within this study area; they rank places against each other and do not measure danger. Change the season in the sidebar.")
with right:
    st.subheader("Share of people in the highest fifth")
    vals = [C.people_share(df, df[f"class_{k}"] == 5) for k in C.SEASONS]
    fig = go.Figure(go.Bar(x=[C.SEASON_SHORT[k] for k in C.SEASONS], y=vals, marker_color=[C.GREEN if k == sn else "#b9c4b3" for k in C.SEASONS],
                           text=[f"{v:.0f}%" for v in vals], textposition="outside", hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(title="% of people", range=[0, max(vals) * 1.2], gridcolor=C.LINE), plot_bgcolor=C.SURFACE, paper_bgcolor=C.SURFACE,
                      font=dict(color=C.INK), xaxis=dict(title=None))
    st.plotly_chart(fig, width="stretch")
    st.caption("More than 20% is possible because the classes are fifths of cells, and people crowd into high-scoring cells.")
    st.subheader("What the data says")
    N = C.load_json("seasons_numbers")
    med = N["by_season_median_over_years"]
    st.markdown(
        f"- Typical mid-morning surface temperature of the area (median over years): winter {med['winter']['median_lst']:.1f} C, pre-monsoon {med['pre_monsoon']['median_lst']:.1f} C, "
        f"monsoon {med['monsoon']['median_lst']:.1f} C, post-monsoon {med['post_monsoon']['median_lst']:.1f} C.\n"
        f"- Built-up cells (over 75% built) compared with open land (under 10%): {med['pre_monsoon']['built_minus_open']:+.1f} C in March to May, "
        f"{med['monsoon']['built_minus_open']:+.1f} C in the monsoon, {med['post_monsoon']['built_minus_open']:+.1f} C after the rains. The pattern changes with the season, at 10:30 only.\n"
        f"- {int(df.n_top_seasons.eq(4).sum()):,} cells are in the highest fifth in all four seasons.")

st.divider()
c1, c2 = st.columns([1, 1])
with c1:
    st.subheader("How to read this")
    st.markdown("""
- **Surface temperature** is what the satellite sees on the ground at about 10:30 IST. It is not the air temperature and not how hot a person feels.
- **Heat vulnerability** here is a transparent score: heat, people, lack of green, built-up share and distance to a park. It leaves out age, income and health, which this data cannot supply.
- **Associations are not causes.** A link between trees and cooler ground does not prove that planting trees will cool a street by any amount.
""")
with c2:
    st.subheader("Report")
    st.markdown("A short PDF of the selected season: key numbers, a map and the most affected areas, with the same caveats.")
    if st.button("Prepare PDF report"):
        with st.spinner("Building the report..."):
            st.session_state["pdf_bytes"] = build_pdf(df, sn)
            st.session_state["pdf_season"] = sn
    if st.session_state.get("pdf_season") == sn and st.session_state.get("pdf_bytes"):
        st.download_button("Download PDF report", st.session_state["pdf_bytes"], file_name=f"hyderabad_heat_{sn}.pdf", mime="application/pdf")
st.caption(f"Data last built on {C.last_updated()}. Satellite record 2014-2026 (monsoon 2022-2026). Not live data.")
