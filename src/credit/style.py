"""One chart style for the whole project. The colours are the same as in the Power BI report."""
import logging
from pathlib import Path

import matplotlib.pyplot as plt

BLUE, NAVY, SKY, PALE = "#4880FA", "#1F3A7A", "#A7C0F5", "#E4ECFD"
GREEN, RED, AMBER = "#1E9E6A", "#E5484D", "#F2A33A"
INK, MUTED, GREY, LIGHT = "#323232", "#6B7280", "#A3ABB8", "#E8EBF0"
FIGURES = Path(__file__).resolve().parents[2] / "reports" / "figures"

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


def apply():
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Inter", "Open Sans", "Arial", "DejaVu Sans"], "font.size": 11,
        "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": LIGHT,
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "y",
        "grid.color": LIGHT, "grid.linewidth": 0.8, "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0,
        "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 160, "figure.facecolor": "white",
    })


def title(fig, head, sub, top=0.84):
    """The headline says what the chart shows, the line below says what the data is."""
    fig.subplots_adjust(top=top)
    h = fig.get_figheight()
    x = min(ax.get_position().x0 for ax in fig.axes)
    x = max(0.02, x - 0.04)
    fig.text(x, 1 - 0.12 / h, head, fontsize=16, fontweight="bold", va="top")
    fig.text(x, 1 - 0.50 / h, sub, fontsize=10.5, color=MUTED, va="top")


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png", bbox_inches="tight", pad_inches=0.2, metadata={"Software": None})
