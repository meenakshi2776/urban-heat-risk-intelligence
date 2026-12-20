"""Static figures for the analysis write-up. Warm off-white surface, charcoal text, one blue and one orange."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

SURFACE, INK, MUTED, GRID = "#faf8f4", "#2b2b2b", "#6b675f", "#e4dfd5"
BLUE, ORANGE, RED = "#257de0", "#f47230", "#b3282a"
HEAT = LinearSegmentedColormap.from_list("heat", ["#1757ac", "#6aabf1", "#efefef", "#f2a37f", "#ec4647", "#8f1f21"])
GREEN = LinearSegmentedColormap.from_list("green", ["#f1efe2", "#cfd9b0", "#8fb36f", "#4d8a4f", "#1f4d2b"])


def style():
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "legend.frameon": False,
    })


def map_panel(ax, grid, inside, cmap, vmin, vmax, title, label, fig):
    """Draw a grid map; cells outside the boundary are faded and the boundary is outlined."""
    ax.grid(False)
    ax.imshow(np.where(inside, np.nan, grid), cmap=cmap, vmin=vmin, vmax=vmax, alpha=0.28, interpolation="nearest")
    image = ax.imshow(np.where(inside, grid, np.nan), cmap=cmap, vmin=vmin, vmax=vmax, interpolation="nearest")
    ax.contour(inside.astype(float), levels=[0.5], colors=[INK], linewidths=0.9)
    ax.set_xticks([]); ax.set_yticks([])
    for side in ax.spines.values():
        side.set_visible(False)
    ax.set_title(title)
    if label is not None:                                  # one shared colour bar can be added by the caller instead
        bar = fig.colorbar(image, ax=ax, shrink=0.78, pad=0.02)
        bar.set_label(label, color=INK); bar.outline.set_visible(False)
    zoom(ax, inside)
    cells = 10_000 / 300                                   # 10 km scale bar, lower left of the view
    x0, y0 = ax.get_xlim()[0] + 4, ax.get_ylim()[0] - 4
    ax.plot([x0, x0 + cells], [y0, y0], color=INK, lw=2.5, solid_capstyle="butt")
    ax.text(x0 + cells / 2, y0 - 2, "10 km", ha="center", va="bottom", fontsize=8, color=INK)
    return image


def zoom(ax, inside, margin=10):
    """Frame the view on the boundary, with a margin of a few km."""
    ys, xs = np.where(inside)
    ax.set_xlim(xs.min() - margin, xs.max() + margin)
    ax.set_ylim(ys.max() + margin, ys.min() - margin)
