"""Shared matplotlib style for the memo charts — consistent fonts, spines, colours,
and a 150-dpi PNG saver. Each chart leads with a CONCLUSION title (what to think),
with a smaller subtitle for the metric definition.
"""

import os
import matplotlib
matplotlib.use("Agg")            # no display needed; render straight to PNG
import matplotlib.pyplot as plt

CHART_DIR = os.path.join(os.path.dirname(__file__), "..", "docs", "charts")
os.makedirs(CHART_DIR, exist_ok=True)

# Segment palette: green = safe, amber = watch, red = risky.
SEGMENT_COLORS = {"prime": "#2e7d32", "near_prime": "#f9a825", "subprime": "#c62828"}
MUTE = "#b0b0b0"
ACCENT = "#c62828"


def styled_ax(title, subtitle="", figsize=(7.2, 4.3)):
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_title(title, fontsize=12.5, fontweight="bold", loc="left", pad=18)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=8.5, color="#666")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25, linewidth=0.6)
    ax.tick_params(labelsize=9)
    return fig, ax


def save(fig, name):
    path = os.path.join(CHART_DIR, f"{name}.png")
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  wrote docs/charts/{name}.png")
    return path
