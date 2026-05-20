"""
visualize.py — Phase 4: Visualization
=======================================
Kritter Assignment: Village Economic Growth Intelligence

Generates all 4 visualizations:
1. outputs/map.html         — Interactive Folium map (Top 100 villages)
2. outputs/charts/top20_bar.png    — Horizontal bar chart of Top 20
3. outputs/charts/score_scatter.png — NTL vs NDVI growth scatter, colored by score
4. outputs/charts/state_distribution.png — State-wise donut + bar chart

Usage:
    source venv/bin/activate
    python src/visualize.py
"""

import os
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
import seaborn as sns
import folium
from folium.plugins import MarkerCluster

# ── Config ───────────────────────────────────────────────────────────────────
TOP100_PATH  = "data/output/top_100_subdistricts.csv"
ALL_PATH     = "data/output/all_ranked.csv"
MAP_OUT      = "outputs/map.html"
CHARTS_DIR   = "outputs/charts"

# Color palette — deep teal gradient
PALETTE      = ["#0d3349", "#1a5276", "#2980b9", "#5dade2", "#aed6f1"]
SCORE_CMAP   = "YlOrRd"   # yellow → orange → red (low → high score)

os.makedirs(CHARTS_DIR, exist_ok=True)

# ── Style setup ──────────────────────────────────────────────────────────────
plt.rcParams.update({
    "font.family":      "DejaVu Sans",
    "axes.spines.top":  False,
    "axes.spines.right":False,
    "axes.grid":        True,
    "grid.alpha":       0.3,
    "grid.linestyle":   "--",
    "figure.dpi":       150,
})


# ─────────────────────────────────────────────────────────────────────────────
# 1. INTERACTIVE FOLIUM MAP
# ─────────────────────────────────────────────────────────────────────────────
def make_map(df: pd.DataFrame):
    """
    Interactive choropleth-style map:
    - Top 100 sub-districts as circle markers
    - Color intensity = growth_score (low=yellow, high=red)
    - Hover tooltip: rank, name, state, score, NTL %, NDVI change
    - Click popup: full details
    """
    print("  Building interactive Folium map …")

    # Centre of India
    m = folium.Map(
        location=[20.5937, 78.9629],
        zoom_start=5,
        tiles="CartoDB positron",
        prefer_canvas=True,
    )

    # Color scale: score → hex color
    cmap      = plt.cm.get_cmap("YlOrRd")
    score_min = df["growth_score"].min()
    score_max = df["growth_score"].max()

    def score_to_hex(score):
        norm = (score - score_min) / (score_max - score_min)
        rgba = cmap(norm)
        return mcolors.to_hex(rgba)

    # Add markers for each of the Top 100
    for _, row in df.iterrows():
        color = score_to_hex(row["growth_score"])

        tooltip = (
            f"<b>#{int(row['rank'])} — {row['subdistrict_display']}</b><br>"
            f"District: {row['district']}<br>"
            f"State: {row['state']}<br>"
            f"Score: {row['growth_score']:.3f}<br>"
            f"NTL Growth: {row['ntl_change_pct']:+.1f}%<br>"
            f"NDVI Change: {row['ndvi_change_abs']:+.3f}"
        )

        popup_html = f"""
        <div style="font-family:Arial; min-width:200px">
            <h4 style="margin:0;color:#1a5276">#{int(row['rank'])} {row['subdistrict_display']}</h4>
            <hr style="margin:4px 0">
            <b>District:</b> {row['district']}<br>
            <b>State:</b> {row['state']}<br>
            <br>
            <b>Economic Growth Score:</b> <span style="color:#c0392b;font-size:1.2em">{row['growth_score']:.3f}</span><br>
            <hr style="margin:4px 0">
            <b>NTL Growth (2020→2024):</b> {row['ntl_change_pct']:+.1f}%<br>
            <b>NDVI Change (Kharif):</b> {row['ndvi_change_abs']:+.4f}<br>
            <b>NFHS Dev. Index:</b> {row['nfhs_development_index']:.3f}<br>
            <br>
            <small>Lat: {row['centroid_lat']:.4f}, Lon: {row['centroid_lon']:.4f}</small>
        </div>
        """

        # Bigger circle for top 10
        radius = 14 if row["rank"] <= 10 else (10 if row["rank"] <= 25 else 7)

        folium.CircleMarker(
            location=[row["centroid_lat"], row["centroid_lon"]],
            radius=radius,
            color="white",
            weight=1.5,
            fill=True,
            fill_color=color,
            fill_opacity=0.85,
            tooltip=folium.Tooltip(tooltip, sticky=True),
            popup=folium.Popup(popup_html, max_width=280),
        ).add_to(m)

    # ── Legend ────────────────────────────────────────────────────────────────
    legend_html = """
    <div style="
        position: fixed; bottom: 40px; left: 40px; z-index: 9999;
        background: white; padding: 15px 20px; border-radius: 10px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.3); font-family: Arial; min-width: 200px
    ">
        <h4 style="margin:0 0 10px 0; color:#1a5276">
            🌍 Economic Growth Score
        </h4>
        <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px">
            <div style="width:80px;height:16px;background:linear-gradient(to right,#ffffb2,#fd8d3c,#bd0026);border-radius:3px"></div>
            <span style="font-size:12px">Low → High</span>
        </div>
        <hr style="margin:8px 0; opacity:0.3">
        <div style="font-size:12px;color:#555">
            <span style="font-size:1.2em">⭕</span> Top 10<br>
            <span>⭕</span> Top 25<br>
            <span style="font-size:0.8em">⭕</span> Top 100
        </div>
        <hr style="margin:8px 0; opacity:0.3">
        <div style="font-size:11px; color:#777">
            Score = 0.40×NTL + 0.35×NDVI + 0.25×NFHS<br>
            n = 2,347 sub-districts evaluated
        </div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # ── Title ─────────────────────────────────────────────────────────────────
    title_html = """
    <div style="
        position: fixed; top: 20px; left: 50%; transform: translateX(-50%);
        z-index: 9999; background: rgba(26,82,118,0.92);
        color: white; padding: 10px 24px; border-radius: 25px;
        font-family: Arial; font-size: 16px; font-weight: bold;
        box-shadow: 0 2px 8px rgba(0,0,0,0.4)
    ">
        🏆 Top 100 Economically Growing Sub-districts of India (2020–2024)
    </div>
    """
    m.get_root().html.add_child(folium.Element(title_html))

    m.save(MAP_OUT)
    print(f"  ✅ Map saved → {MAP_OUT}")


# ─────────────────────────────────────────────────────────────────────────────
# 2. TOP 20 BAR CHART
# ─────────────────────────────────────────────────────────────────────────────
def make_top20_bar(df: pd.DataFrame):
    """Horizontal bar chart of Top 20 sub-districts by growth score."""
    print("  Building Top 20 bar chart …")

    top20 = df.head(20).copy()
    top20["label"] = top20.apply(
        lambda r: f"{r['subdistrict_display']}, {r['state']}", axis=1
    )
    top20 = top20.iloc[::-1]  # Reverse so #1 is at top

    # Color bars by score
    norm   = plt.Normalize(top20["growth_score"].min(), top20["growth_score"].max())
    colors = plt.cm.YlOrRd(norm(top20["growth_score"].values))

    fig, ax = plt.subplots(figsize=(12, 9))
    bars = ax.barh(top20["label"], top20["growth_score"], color=colors,
                   edgecolor="white", linewidth=0.5, height=0.72)

    # Score labels on bars
    for bar, score in zip(bars, top20["growth_score"]):
        ax.text(bar.get_width() + 0.005, bar.get_y() + bar.get_height() / 2,
                f"{score:.3f}", va="center", ha="left", fontsize=9, color="#333")

    # Rank labels at start of bar
    for i, (_, row) in enumerate(top20.iterrows()):
        ax.text(0.003, i, f"#{int(row['rank'])}",
                va="center", ha="left", fontsize=8, color="white", fontweight="bold")

    ax.set_xlim(0, top20["growth_score"].max() * 1.12)
    ax.set_xlabel("Economic Growth Score", fontsize=11)
    ax.set_title(
        "Top 20 Sub-districts by Economic Growth Score (2020–2024)\n"
        "Score = 0.40 × NTL Growth + 0.35 × NDVI Change + 0.25 × NFHS Dev. Index",
        fontsize=12, fontweight="bold", pad=12
    )
    ax.tick_params(axis="y", labelsize=9)

    # Colorbar
    sm = plt.cm.ScalarMappable(cmap="YlOrRd", norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, shrink=0.5, aspect=20, pad=0.01)
    cbar.set_label("Score", fontsize=9)

    plt.tight_layout()
    out = f"{CHARTS_DIR}/top20_bar.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"  ✅ Saved → {out}")


# ─────────────────────────────────────────────────────────────────────────────
# 3. SCATTER: NTL growth vs NDVI change, colored by score
# ─────────────────────────────────────────────────────────────────────────────
def make_scatter(df_all: pd.DataFrame, df_top100: pd.DataFrame):
    """
    Scatter plot: X = NTL change %, Y = NDVI change (abs),
    All 2347 points shown in grey; Top 100 highlighted in color.
    """
    print("  Building NTL vs NDVI scatter …")

    fig, ax = plt.subplots(figsize=(10, 7))

    # All sub-districts background
    not_top = df_all[~df_all["GID_3"].isin(df_top100["GID_3"])]
    ax.scatter(
        not_top["ntl_change_pct"], not_top["ndvi_change_abs"],
        c="#cccccc", alpha=0.25, s=12, linewidths=0, label="All sub-districts (n=2,247)"
    )

    # Top 100 highlighted
    norm   = plt.Normalize(df_top100["growth_score"].min(), df_top100["growth_score"].max())
    sc     = ax.scatter(
        df_top100["ntl_change_pct"], df_top100["ndvi_change_abs"],
        c=df_top100["growth_score"], cmap="YlOrRd",
        s=70, linewidths=0.8, edgecolors="white",
        zorder=5, alpha=0.9, label="Top 100 sub-districts"
    )

    # Label top 10
    for _, row in df_top100[df_top100["rank"] <= 10].iterrows():
        ax.annotate(
            f"#{int(row['rank'])} {row['subdistrict_display'][:12]}",
            (row["ntl_change_pct"], row["ndvi_change_abs"]),
            textcoords="offset points", xytext=(6, 4),
            fontsize=7, color="#1a5276", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.7, ec="none")
        )

    cbar = fig.colorbar(sc, ax=ax, shrink=0.6)
    cbar.set_label("Growth Score", fontsize=9)

    ax.axhline(0, color="#999", linestyle="--", linewidth=0.8, alpha=0.6)
    ax.axvline(0, color="#999", linestyle="--", linewidth=0.8, alpha=0.6)
    ax.set_xlabel("Nighttime Light Growth, 2020→2024 (%)", fontsize=11)
    ax.set_ylabel("NDVI Change, Kharif Season 2020→2024 (absolute)", fontsize=11)
    ax.set_title(
        "Nighttime Light Growth vs Agricultural Productivity Change\n"
        "Top 100 sub-districts highlighted (labeled: Top 10)",
        fontsize=12, fontweight="bold", pad=12
    )
    ax.legend(loc="upper left", fontsize=9)

    plt.tight_layout()
    out = f"{CHARTS_DIR}/score_scatter.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"  ✅ Saved → {out}")


# ─────────────────────────────────────────────────────────────────────────────
# 4. STATE DISTRIBUTION — COMBINED BAR + DONUT
# ─────────────────────────────────────────────────────────────────────────────
def make_state_distribution(df_top100: pd.DataFrame):
    """Side-by-side: bar chart + donut chart of Top 100 state distribution."""
    print("  Building state distribution chart …")

    state_counts = (df_top100.groupby("state").size()
                              .sort_values(ascending=False)
                              .reset_index(name="count"))

    # Color palette
    n      = len(state_counts)
    colors = plt.cm.Set3(np.linspace(0, 1, n))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 7))
    fig.suptitle(
        "State Distribution of Top 100 Economically Growing Sub-districts",
        fontsize=13, fontweight="bold", y=1.01
    )

    # ── Bar chart ─────────────────────────────────────────────────────────────
    bars = ax1.barh(state_counts["state"][::-1], state_counts["count"][::-1],
                    color=colors[::-1], edgecolor="white", linewidth=0.5)
    for bar, val in zip(bars, state_counts["count"][::-1]):
        ax1.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height() / 2,
                 str(val), va="center", ha="left", fontsize=9, fontweight="bold")
    ax1.set_xlabel("Number of Sub-districts in Top 100", fontsize=10)
    ax1.set_title("By State (bar)", fontsize=11)
    ax1.set_xlim(0, state_counts["count"].max() * 1.15)

    # ── Donut chart ───────────────────────────────────────────────────────────
    # Group states with ≤2 sub-districts into "Others"
    top_states    = state_counts[state_counts["count"] > 2]
    others_count  = state_counts[state_counts["count"] <= 2]["count"].sum()
    donut_data    = pd.concat([
        top_states,
        pd.DataFrame([{"state": "Others", "count": others_count}])
    ], ignore_index=True)

    donut_colors = list(plt.cm.Set2(np.linspace(0, 1, len(donut_data) - 1))) + ["#cccccc"]
    wedges, texts, autotexts = ax2.pie(
        donut_data["count"],
        labels=donut_data["state"],
        colors=donut_colors,
        autopct="%1.0f%%",
        pctdistance=0.82,
        startangle=140,
        wedgeprops=dict(width=0.55, edgecolor="white", linewidth=1.5),
    )
    for t in texts:
        t.set_fontsize(9)
    for at in autotexts:
        at.set_fontsize(8)
        at.set_color("white")
        at.set_fontweight("bold")

    # Center label
    ax2.text(0, 0, "Top\n100", ha="center", va="center",
             fontsize=14, fontweight="bold", color="#1a5276")
    ax2.set_title("Proportion by State (donut)", fontsize=11)

    plt.tight_layout()
    out = f"{CHARTS_DIR}/state_distribution.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"  ✅ Saved → {out}")


# ─────────────────────────────────────────────────────────────────────────────
# 5. BONUS: Score component breakdown for Top 10
# ─────────────────────────────────────────────────────────────────────────────
def make_component_breakdown(df: pd.DataFrame):
    """Stacked bar showing NTL / NDVI / NFHS contribution for Top 10."""
    print("  Building score component breakdown …")

    top10 = df.head(10).copy()
    top10["label"] = top10.apply(
        lambda r: f"#{int(r['rank'])} {r['subdistrict_display'][:14]}", axis=1
    )

    top10["ntl_contrib"]  = top10["ntl_change_pct_norm"]  * 0.40
    top10["ndvi_contrib"] = top10["ndvi_change_abs_norm"]  * 0.35
    top10["nfhs_contrib"] = top10["nfhs_development_index_norm"] * 0.25

    top10 = top10.iloc[::-1]  # #1 at top

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(top10["label"], top10["ntl_contrib"],  color="#2980b9", label="NTL Growth (40%)")
    ax.barh(top10["label"], top10["ndvi_contrib"],
            left=top10["ntl_contrib"], color="#27ae60", label="NDVI Change (35%)")
    ax.barh(top10["label"], top10["nfhs_contrib"],
            left=top10["ntl_contrib"] + top10["ndvi_contrib"],
            color="#f39c12", label="NFHS Dev. Index (25%)")

    ax.set_xlabel("Score Contribution", fontsize=11)
    ax.set_title(
        "Score Component Breakdown — Top 10 Sub-districts\n"
        "Showing contribution of each signal to final Growth Score",
        fontsize=12, fontweight="bold", pad=10
    )
    ax.legend(loc="lower right", fontsize=9)

    plt.tight_layout()
    out = f"{CHARTS_DIR}/score_components.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"  ✅ Saved → {out}")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    print("=" * 55)
    print("Phase 4 — Visualization")
    print("=" * 55)

    print("Loading data …")
    df_top100 = pd.read_csv(TOP100_PATH)
    df_all    = pd.read_csv(ALL_PATH)
    print(f"  Top 100: {len(df_top100)} rows | All ranked: {len(df_all)} rows")

    print()
    print("[1/5] Interactive Folium Map …")
    make_map(df_top100)

    print()
    print("[2/5] Top 20 Bar Chart …")
    make_top20_bar(df_top100)

    print()
    print("[3/5] NTL vs NDVI Scatter …")
    make_scatter(df_all, df_top100)

    print()
    print("[4/5] State Distribution Chart …")
    make_state_distribution(df_top100)

    print()
    print("[5/5] Score Component Breakdown …")
    make_component_breakdown(df_top100)

    print()
    print("=" * 55)
    print("Phase 4 Complete! All outputs:")
    for f in [MAP_OUT,
              f"{CHARTS_DIR}/top20_bar.png",
              f"{CHARTS_DIR}/score_scatter.png",
              f"{CHARTS_DIR}/state_distribution.png",
              f"{CHARTS_DIR}/score_components.png"]:
        size = os.path.getsize(f) // 1024 if os.path.exists(f) else "?"
        print(f"  ✅ {f}  ({size} KB)")
    print("=" * 55)


if __name__ == "__main__":
    main()
