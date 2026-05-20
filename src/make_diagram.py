"""
make_diagram.py — Methodology Pipeline Diagram
================================================
Generates a clean visual of the data pipeline for use in the presentation.
Output: outputs/charts/methodology_diagram.png
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch
import numpy as np
import os

os.makedirs("outputs/charts", exist_ok=True)

fig, ax = plt.subplots(figsize=(14, 5))
ax.set_xlim(0, 14)
ax.set_ylim(0, 5)
ax.axis("off")
fig.patch.set_facecolor("#f8f9fa")

# ── Color scheme ──────────────────────────────────────────────────────────────
COLORS = {
    "data":    "#2980b9",
    "process": "#27ae60",
    "output":  "#c0392b",
    "arrow":   "#555555",
}

def draw_box(ax, x, y, w, h, label, sublabel, color, text_color="white", fontsize=9):
    rect = mpatches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.08",
        facecolor=color, edgecolor="white", linewidth=1.5,
        zorder=3
    )
    ax.add_patch(rect)
    ax.text(x + w/2, y + h*0.62, label,
            ha="center", va="center", fontsize=fontsize,
            fontweight="bold", color=text_color, zorder=4)
    ax.text(x + w/2, y + h*0.28, sublabel,
            ha="center", va="center", fontsize=7,
            color=text_color, alpha=0.85, zorder=4)

def draw_arrow(ax, x1, x2, y):
    ax.annotate("", xy=(x2, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="-|>", color=COLORS["arrow"],
                                lw=1.8, mutation_scale=14))

# ── Row 1 — Data Sources ──────────────────────────────────────────────────────
ax.text(7, 4.75, "Village Economic Growth Intelligence — Data Pipeline",
        ha="center", va="center", fontsize=13, fontweight="bold", color="#1a1a2e")

y_src = 3.5
boxes_src = [
    (0.3,  "VIIRS NTL\n(NASA/NOAA)", "2020 & 2024\nmonthly avg_rad"),
    (2.9,  "Sentinel-2 NDVI\n(ESA/Google)", "Kharif season\n2020 & 2024"),
    (5.5,  "GADM Level-3\n(Boundaries)", "2,347 sub-district\npolygons"),
    (8.1,  "NFHS-5\n(District Survey)", "704 districts\ndevelopment index"),
]
for x, lbl, sub in boxes_src:
    draw_box(ax, x, y_src, 2.4, 0.95, lbl, sub, COLORS["data"])

# ── Row 2 — Processing ────────────────────────────────────────────────────────
y_proc = 2.1
boxes_proc = [
    (1.0,  "GEE Extraction\n(Batched API)", "reduceRegions()\n100 polygons/batch"),
    (4.0,  "Fuzzy Join\n(NFHS + GADM)", "difflib matching\non district names"),
    (7.0,  "Normalise &\nScore", "MinMax + weighted\ncomposite score"),
    (10.0, "Rank &\nFilter", "Top 100 of 2,347\nsub-districts"),
]
for x, lbl, sub in boxes_proc:
    draw_box(ax, x, y_proc, 2.4, 0.95, lbl, sub, COLORS["process"])

# ── Row 3 — Outputs ───────────────────────────────────────────────────────────
y_out = 0.5
boxes_out = [
    (1.5,  "master_dataset.csv", "2,347 rows × 21 cols"),
    (4.5,  "top_100_subdistricts.csv", "Final ranked output ⭐"),
    (7.5,  "map.html", "Interactive Folium map"),
    (10.5, "Charts (4×)", "Bar · Scatter · Donut · Stack"),
]
for x, lbl, sub in boxes_out:
    draw_box(ax, x, y_out, 2.4, 0.82, lbl, sub, COLORS["output"], fontsize=8)

# ── Arrows: sources → processing ─────────────────────────────────────────────
# NTL + NDVI → GEE Extraction
for sx in [1.5, 4.1]:
    ax.annotate("", xy=(2.2, y_proc + 0.95), xytext=(sx, y_src),
                arrowprops=dict(arrowstyle="-|>", color=COLORS["arrow"], lw=1.2,
                                connectionstyle="arc3,rad=0.1", mutation_scale=10))

# GADM + NFHS → Fuzzy Join
for sx in [6.7, 9.3]:
    ax.annotate("", xy=(5.2, y_proc + 0.95), xytext=(sx, y_src),
                arrowprops=dict(arrowstyle="-|>", color=COLORS["arrow"], lw=1.2,
                                connectionstyle="arc3,rad=-0.1", mutation_scale=10))

# Processing → Processing (horizontal)
for x1, x2 in [(3.4, 4.0), (6.4, 7.0), (9.4, 10.0)]:
    draw_arrow(ax, x1, x2, y_proc + 0.48)

# GEE + Join → Normalise
ax.annotate("", xy=(8.2, y_proc + 0.48), xytext=(6.4, y_proc + 0.48),
            arrowprops=dict(arrowstyle="-|>", color=COLORS["arrow"], lw=1.2,
                            mutation_scale=10))

# Processing → Outputs
proc_x_mid = [2.2, 5.2, 8.2, 11.2]
out_x_mid  = [2.7, 5.7, 8.7, 11.7]
for px, ox in zip(proc_x_mid, out_x_mid):
    ax.annotate("", xy=(ox, y_out + 0.82), xytext=(px, y_proc),
                arrowprops=dict(arrowstyle="-|>", color=COLORS["arrow"], lw=1.0,
                                connectionstyle="arc3,rad=0", mutation_scale=8,
                                alpha=0.5))

# ── Legend ────────────────────────────────────────────────────────────────────
legend_patches = [
    mpatches.Patch(facecolor=COLORS["data"],    label="Data Sources"),
    mpatches.Patch(facecolor=COLORS["process"], label="Processing Steps"),
    mpatches.Patch(facecolor=COLORS["output"],  label="Outputs"),
]
ax.legend(handles=legend_patches, loc="lower right", fontsize=8,
          framealpha=0.9, edgecolor="#ccc")

plt.tight_layout(pad=0.3)
out = "outputs/charts/methodology_diagram.png"
plt.savefig(out, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print(f"✅ Saved → {out}")
