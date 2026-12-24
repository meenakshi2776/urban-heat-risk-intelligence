"""PDF summary report for one season (reportlab + a static matplotlib map)."""
import io
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app import common as C


def _map_png(df, season):
    r0, c0 = df.row.min(), df.col.min()
    grid = np.full((df.row.max() - r0 + 1, df.col.max() - c0 + 1), np.nan)
    grid[df.row - r0, df.col - c0] = df[f"class_{season}"]
    fig, ax = plt.subplots(figsize=(6.4, 5.4), dpi=150)
    ax.imshow(grid, cmap=ListedColormap(C.CLASS_COLOURS), vmin=0.5, vmax=5.5, interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    ax.text(0.01, 0.01, "dark red = highest fifth of cells", transform=ax.transAxes, fontsize=8, color="#6b675f")
    buf = io.BytesIO(); fig.savefig(buf, format="png", bbox_inches="tight"); plt.close(fig); buf.seek(0)
    return buf


def build_pdf(df, season):
    ss = getSampleStyleSheet()
    h = ParagraphStyle("h", parent=ss["Heading1"], fontName="Times-Bold", fontSize=18, textColor=colors.HexColor("#1f2a22"))
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Times-Bold", fontSize=13, textColor=colors.HexColor("#1f2a22"))
    body = ParagraphStyle("b", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.5, leading=13)
    small = ParagraphStyle("s", parent=body, fontSize=8, textColor=colors.HexColor("#6b675f"))
    top = df[f"class_{season}"] == 5
    persistent = df.n_top_seasons >= 3
    area = C.area_table(df[top], season, f"hvi_{season}", f"class_{season}", reference_df=df).sort_values("people", ascending=False).head(10)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm, title="Hyderabad urban heat: summary")
    el = [Paragraph("Hyderabad urban heat and cooling access", h), Paragraph(f"Summary for {C.SEASON_LABEL[season]}. Data built {C.last_updated()}; report made {date.today().isoformat()}.", small), Spacer(1, 8),
          Paragraph("Read this first", h2),
          Paragraph("This is a screening summary from open satellite and map data. Surface temperature is measured from space at about 10:30 IST and is not air temperature or felt heat. "
                    "The vulnerability score ranks places against each other and is not an official or health-based risk measure. Relationships are associations, not causes, and no cooling effect is estimated. "
                    "The study boundary is approximate (about 1,501 km2, or 73% of the 2,053 km2 Core Urban Region).", body), Spacer(1, 6),
          Paragraph("Key numbers", h2)]
    rows = [["Measure", "Value"], ["Cells scored (300 m)", f"{df[f'hvi_{season}'].notna().sum():,}"], ["People in the study area (modelled, 2026)", f"{df.people.sum() / 1e6:.2f} million"],
            ["People in the highest fifth of cells", f"{C.people_share(df, top):.0f}% ({df.people[top].sum() / 1e6:.2f} million)"],
            ["People in cells that are in the highest fifth in 3+ seasons", f"{df.people[persistent].sum() / 1e6:.2f} million"],
            ["Average tree cover (area / per resident)", f"{df.tree_share.mean() * 100:.1f}% / {(df.tree_share * df.people / df.people.sum()).sum() * 100:.1f}%"]]
    tb = Table(rows, colWidths=[10 * cm, 7 * cm]); tb.setStyle(TableStyle([("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9), ("FONT", (0, 1), (-1, -1), "Helvetica", 9), ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#1f4d2b")),
                                                                      ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#ddd6c8"))]))
    el += [tb, Spacer(1, 8), Paragraph("Relative heat vulnerability map", h2), Image(_map_png(df, season), width=13 * cm, height=11 * cm), Spacer(1, 6), Paragraph("Areas with the most people in the highest fifth (2.4 km grid squares)", h2)]
    rows = [["Area", "Centre (lat, lon)", "People in top fifth", "Tree cover %", "Built-up %"]] + [[r.area_id, f"{r.lat:.3f}, {r.lon:.3f}", f"{r.people:,.0f}", f"{r.tree_share_pct:.0f}", f"{r.built_share_pct:.0f}"] for r in area.itertuples()]
    tb = Table(rows, colWidths=[2.3 * cm, 4.2 * cm, 4 * cm, 3.2 * cm, 3.2 * cm]); tb.setStyle(TableStyle([("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5), ("FONT", (0, 1), (-1, -1), "Helvetica", 8.5),
                                                                                                     ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#1f4d2b")), ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#ddd6c8"))]))
    el += [tb, Spacer(1, 8), Paragraph("Sources: " + C.ATTRIBUTION, small)]
    doc.build(el)
    return buf.getvalue()
