"""Shared pieces for every page: data loading, colours, map drawing, notes. Nothing here is computed on the fly except cheap summaries;
the heavy work was done in the pipeline and packed into app_data/."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app_data"
FIGS = ROOT / "docs" / "figures"

SEASONS = ["pre_monsoon", "monsoon", "winter", "post_monsoon"]
SEASON_LABEL = {"pre_monsoon": "Pre-monsoon (Mar-May)", "monsoon": "Monsoon (Jun-Sep)", "winter": "Winter (Dec-Feb)", "post_monsoon": "Post-monsoon (Oct-Nov)"}
SEASON_SHORT = {"pre_monsoon": "Mar-May", "monsoon": "Jun-Sep", "winter": "Dec-Feb", "post_monsoon": "Oct-Nov"}
COMPONENTS = {"heat": "Surface heat", "people": "People per km2", "green_deficit": "Lack of green", "built_up": "Built-up share", "park_distance": "Distance to a mapped park"}
DEFAULT_WEIGHTS = {"heat": 35, "people": 25, "green_deficit": 20, "built_up": 10, "park_distance": 10}
CLASS_LABEL = {1: "1 (lowest fifth)", 2: "2", 3: "3", 4: "4", 5: "5 (highest fifth)"}

INK, MUTED, SURFACE, PANEL, LINE, GREEN = "#2b2b2b", "#6b675f", "#faf8f4", "#f1ede4", "#ddd6c8", "#1f4d2b"
BLUE, ORANGE = "#257de0", "#f47230"
HEAT_STOPS = ["#1757ac", "#6aabf1", "#efefef", "#f2a37f", "#ec4647", "#8f1f21"]
CLASS_COLOURS = ["#efe9dc", "#f6cfa5", "#f2a37f", "#ec4647", "#8f1f21"]
GREEN_STOPS = ["#f1efe2", "#cfd9b0", "#8fb36f", "#4d8a4f", "#1f4d2b"]

ATTRIBUTION = ("Landsat 8/9 Collection 2 Level-2 (USGS, via Microsoft Planetary Computer); ESA WorldCover 2021 (CC BY 4.0); WorldPop R2025A (CC BY 4.0); "
               "Copernicus DEM GLO-30; OpenStreetMap contributors (ODbL 1.0); basemap (c) CARTO, (c) OpenStreetMap contributors.")
BOUNDARY_NOTE = ("The study boundary is **approximate**: about 1,501 km2, or 73% of the 2,053 km2 Core Urban Region. Parts of the western and southern "
                 "outskirts are missing, so totals describe this area only, not the whole urban region.")

CSS = """
<style>
html, body, [class*="css"] { font-feature-settings: "tnum"; }
h1, h2, h3 { font-family: Georgia, 'Source Serif 4', 'Times New Roman', serif; font-weight: 600; letter-spacing: -0.005em; color: #1f2a22; }
h1 { font-size: 2.0rem; padding-bottom: .25rem; }
.block-container { padding-top: 2.2rem; max-width: 1250px; }
.note { border-left: 3px solid #1f4d2b; background: #f1ede4; padding: .65rem .9rem; margin: .5rem 0 1rem 0; font-size: .92rem; color: #2b2b2b; }
.note.warn { border-left-color: #b3282a; }
.stat { border: 1px solid #ddd6c8; padding: .7rem .9rem; background: #fdfcfa; }
.stat .v { font-family: Georgia, serif; font-size: 1.7rem; line-height: 1.15; color: #1f2a22; }
.stat .l { font-size: .8rem; color: #6b675f; text-transform: uppercase; letter-spacing: .04em; margin-top: .15rem; }
.stat .s { font-size: .8rem; color: #6b675f; margin-top: .2rem; }
.legend { display:flex; gap:0; align-items:center; font-size:.78rem; color:#6b675f; margin:.2rem 0 .6rem 0; flex-wrap: wrap; }
.legend span.sw { display:inline-block; width:34px; height:12px; }
.legend span.t { margin: 0 .5rem; }
footer, #MainMenu { visibility: hidden; }
section[data-testid="stSidebar"] { border-right: 1px solid #ddd6c8; }
div[data-testid="stDataFrame"] { border: 1px solid #ddd6c8; }
</style>
"""


def setup(title, intro=None):
    """Page header. CSS is injected on every page because each page runs as its own script."""
    st.markdown(CSS, unsafe_allow_html=True)
    st.title(title)
    if intro:
        st.markdown(intro)


def _bold(text):
    """The note box is raw HTML, so turn **bold** markers into <b> tags."""
    import re
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)


def note(text, warn=False):
    text = _bold(text)
    st.markdown(f'<div class="note{" warn" if warn else ""}">{text}</div>', unsafe_allow_html=True)


def stat(label, value, sub=""):
    return f'<div class="stat"><div class="v">{value}</div><div class="l">{label}</div><div class="s">{sub}</div></div>'


def stat_row(items):
    cols = st.columns(len(items))
    for col, (label, value, sub) in zip(cols, items):
        col.markdown(stat(label, value, sub), unsafe_allow_html=True)


def season():
    s = st.session_state.get("season", "pre_monsoon")
    return s if s in SEASONS else "pre_monsoon"


@st.cache_data(show_spinner="Loading the cell table...")
def load_cells():
    path = DATA / "cells.parquet"
    if not path.exists():
        raise FileNotFoundError(f"{path.name} is missing from app_data/. Run scripts/build_app_data.py first.")
    return pd.read_parquet(path)


@st.cache_data(show_spinner=False)
def load_json(name):
    with open(DATA / f"{name}.json") as fh:
        return json.load(fh)


def get_data():
    """Return (cells, error). Pages show the error instead of crashing."""
    try:
        return load_cells(), None
    except Exception as exc:                        # missing or damaged file: show a readable message
        return None, str(exc)


def require_data():
    cells, err = get_data()
    if err:
        st.error(f"The data could not be loaded. {err}")
        st.stop()
    return cells


def last_updated():
    try:
        return load_json("meta")["built_on"]
    except Exception:
        return "unknown"


def fmt_int(x):
    return f"{int(round(x)):,}"


def people_share(df, mask):
    tot = df.people.sum()
    return float(df.loc[mask, "people"].sum() / tot * 100) if tot else float("nan")


# ----------------------------------------------------------------------------- colours and maps
def _hex(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def colour_scale(values, vmin, vmax, stops):
    """Map numbers to RGBA by linear interpolation along `stops`; NaN becomes a pale grey."""
    pts = np.array([_hex(h) for h in stops])
    t = np.clip((np.asarray(values, float) - vmin) / (vmax - vmin), 0, 1)
    pos = t * (len(stops) - 1)
    i = np.minimum(pos.astype(int), len(stops) - 2)
    frac = (pos - i)[:, None]
    rgb = pts[i] * (1 - frac) + pts[i + 1] * frac
    out = np.c_[rgb, np.full(len(t), 215.0)]
    out[np.isnan(np.asarray(values, float))] = [200, 196, 188, 90]
    return out.astype(int)


def class_colours(classes, hide=None):
    pts = np.array([_hex(h) for h in CLASS_COLOURS])
    cl = np.asarray(classes, float)
    out = np.c_[pts[np.nan_to_num(cl, nan=1).astype(int).clip(1, 5) - 1], np.full(len(cl), 225.0)]
    out[np.isnan(cl)] = [200, 196, 188, 90]
    if hide is not None:
        out[hide] = [200, 196, 188, 60]
    return out.astype(int)


def legend_html(stops, labels):
    sw = "".join(f'<span class="sw" style="background:{c}"></span>' for c in stops)
    return f'<div class="legend"><span class="t">{labels[0]}</span>{sw}<span class="t">{labels[-1]}</span></div>'


def show_legend(stops, labels):
    st.markdown(legend_html(stops, labels), unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def _polygons(lat, lon):
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    dlat = 150 / 111320.0
    dlon = 150 / (111320.0 * np.cos(np.radians(lat)))
    ring = np.stack([np.stack([lon - dlon, lat - dlat], 1), np.stack([lon + dlon, lat - dlat], 1),
                     np.stack([lon + dlon, lat + dlat], 1), np.stack([lon - dlon, lat + dlat], 1)], 1)
    return np.round(ring, 5).tolist()


def draw_map(df, rgba, tip, height=560, key=None, focus=None):
    """Interactive cell map: one 300 m square per cell, hover for numbers. `tip` is a Series of short HTML strings."""
    import pydeck as pdk
    polys = _polygons(tuple(df.lat.to_numpy()), tuple(df.lon.to_numpy()))
    records = [{"polygon": p, "color": c, "tip": t} for p, c, t in zip(polys, rgba.tolist(), tip.tolist())]
    layer = pdk.Layer("PolygonLayer", records, get_polygon="polygon", get_fill_color="color", pickable=True, auto_highlight=True,
                      highlight_color=[31, 77, 43, 120], stroked=False, filled=True)
    zoom, f = 9.6, df if focus is None else df[focus]
    if focus is not None and len(f):            # zoom to the chosen cells
        span = max(f.lon.max() - f.lon.min(), (f.lat.max() - f.lat.min()) * 1.2, 0.02)
        zoom = float(np.clip(np.log2(360 / span) - 0.6, 9.6, 13))
    view = pdk.ViewState(latitude=float(f.lat.mean()), longitude=float(f.lon.mean()), zoom=zoom, pitch=0)
    deck = pdk.Deck(layers=[layer], initial_view_state=view, map_provider="carto", map_style="light",
                    tooltip={"html": "{tip}", "style": {"backgroundColor": "#fdfcfa", "color": INK, "fontSize": "12px", "border": f"1px solid {LINE}"}})
    st.pydeck_chart(deck, height=height, key=key)


def tip_series(df, rows):
    """rows = [(label, column, format)] -> an HTML string for every cell."""
    out = pd.Series("<b>Cell</b> " + df.cell_id.astype(str), index=df.index)
    for label, col, fmt in rows:
        vals = df[col]
        txt = vals.map(lambda v, fmt=fmt: "no data" if pd.isna(v) else fmt.format(v))
        out = out + "<br/>" + label + ": " + txt
    return out


def csv_button(df, name, label="Download table (CSV)"):
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=name, mime="text/csv")


def weighted_class(score, mask=None):
    """Quintile classes 1-5 from a score, NaN where there is no score."""
    s = pd.Series(np.asarray(score, float))
    ok = s.notna() if mask is None else (s.notna() & mask)
    out = pd.Series(np.nan, index=s.index)
    out[ok] = pd.qcut(s[ok], 5, labels=False, duplicates="drop") + 1
    return out.to_numpy()


def area_table(df, sn, score_col, class_col, reference_df=None):
    """Summarise rows by 2.4 km grid square; optionally take centre coordinates from the full grid."""
    g = df.groupby("area_id")
    ids = g.size().index
    centres = (df if reference_df is None else reference_df).groupby("area_id")
    t = pd.DataFrame({
        "area_id": ids,
        "cells": g.size().to_numpy(),
        "area_km2": (g.size() * 0.09).to_numpy().round(2),
        "people": g.people.sum().round().to_numpy(),
        "lat": centres.lat.mean().reindex(ids).round(3).to_numpy(),
        "lon": centres.lon.mean().reindex(ids).round(3).to_numpy(),
        "surface_temp_rel_c": g[f"lst_rel_{sn}"].mean().round(2).to_numpy(),
        "ndvi": g[f"ndvi_{sn}"].mean().round(3).to_numpy(),
        "tree_share_pct": (g.tree_share.mean() * 100).round(1).to_numpy(),
        "built_share_pct": (g.built_share.mean() * 100).round(1).to_numpy(),
        "vulnerability_score": g[score_col].mean().round(1).to_numpy(),
        "top_fifth_cells_pct": (g[class_col].apply(lambda x: (x == 5).mean()) * 100).round(0).to_numpy(),
        "people_per_km2": (g.people.sum() / (g.size() * 0.09)).round().to_numpy()})
    return t.reset_index(drop=True)
