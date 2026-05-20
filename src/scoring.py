"""
scoring.py — Phase 3: Scoring & Ranking Algorithm
===================================================
Kritter Assignment: Village Economic Growth Intelligence

This script:
1. Loads data/processed/master_dataset.csv (2,347 sub-districts)
2. Handles outliers — caps features at 1st and 99th percentile
3. Fills NaN values with column median (conservative, data-driven)
4. MinMax normalises each feature to [0, 1]
5. Computes composite Economic Growth Score with explicit weights
6. Ranks all sub-districts and extracts the Top 100
7. Saves data/output/top_100_subdistricts.csv
8. Saves data/output/all_ranked.csv (full ranked list)
9. Prints a sensitivity analysis showing how ranks change with ±10% weight shifts

Scoring formula (justification in data_sources.md):
    Score = 0.40 × NTL_norm + 0.35 × NDVI_norm + 0.25 × NFHS_norm

Usage:
    source venv/bin/activate
    python src/scoring.py
"""

import os
import logging
import warnings

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

warnings.filterwarnings("ignore")

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ── Config ───────────────────────────────────────────────────────────────────
MASTER_PATH = "data/processed/master_dataset.csv"
TOP100_PATH = "data/output/top_100_subdistricts.csv"
ALL_RANKED_PATH = "data/output/all_ranked.csv"

# Scoring weights — must sum to 1.0
# NTL growth weighted highest: strongest, most direct economic signal
# NDVI second: agricultural productivity is core to rural economics
# NFHS third: cross-validates with ground-truth survey data
WEIGHTS = {
    "ntl_change_pct_norm":           0.40,   # Nighttime light growth (2020→2024)
    "ndvi_change_abs_norm":          0.35,   # NDVI / agriculture change (2020→2024, Kharif)
    "nfhs_development_index_norm":   0.25,   # NFHS-5 district development index
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, "Weights must sum to 1.0"


# ─────────────────────────────────────────────────────────────────────────────
# STEP 1 — Load data
# ─────────────────────────────────────────────────────────────────────────────
def load_master(path: str) -> pd.DataFrame:
    log.info(f"Loading {path} …")
    df = pd.read_csv(path)
    log.info(f"  Loaded {len(df)} sub-districts, {df.shape[1]} columns")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# STEP 2 — Outlier capping
# ─────────────────────────────────────────────────────────────────────────────
def cap_outliers(df: pd.DataFrame, cols: list[str],
                 lower_pct: float = 1, upper_pct: float = 99) -> pd.DataFrame:
    """Cap values at lower_pct and upper_pct percentiles to reduce outlier influence."""
    df = df.copy()
    for col in cols:
        lo = df[col].quantile(lower_pct / 100)
        hi = df[col].quantile(upper_pct / 100)
        before_outliers = ((df[col] < lo) | (df[col] > hi)).sum()
        df[col] = df[col].clip(lo, hi)
        log.info(f"  [{col}] clipped {before_outliers} values to [{lo:.4f}, {hi:.4f}]")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# STEP 3 — Fill NaN values
# ─────────────────────────────────────────────────────────────────────────────
def fill_nulls(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """
    Fill NaN with column median.
    Rationale: median is robust to skew; missing data gets average-ish treatment
    rather than being penalised (0) or rewarded (interpolation from neighbours).
    """
    df = df.copy()
    for col in cols:
        n_null = df[col].isnull().sum()
        if n_null > 0:
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)
            log.info(f"  [{col}] filled {n_null} NaN → median {median_val:.4f}")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# STEP 4 — MinMax normalise
# ─────────────────────────────────────────────────────────────────────────────
def normalise(df: pd.DataFrame, feature_cols: list[str]) -> pd.DataFrame:
    """Normalise each feature to [0, 1] using MinMaxScaler."""
    df = df.copy()
    scaler = MinMaxScaler()
    norm_cols = [c + "_norm" for c in feature_cols]
    df[norm_cols] = scaler.fit_transform(df[feature_cols])
    log.info(f"  Normalised {len(feature_cols)} features → {norm_cols}")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# STEP 5 — Compute composite score
# ─────────────────────────────────────────────────────────────────────────────
def compute_score(df: pd.DataFrame, weights: dict) -> pd.DataFrame:
    """
    Compute weighted composite Economic Growth Score.

    Formula:
        score = Σ (weight_i × normalised_feature_i)

    Each normalised feature is in [0, 1], so final score is also in [0, 1].
    """
    df = df.copy()
    df["growth_score"] = sum(
        weight * df[col] for col, weight in weights.items()
    )

    # Rank (1 = highest score)
    df["rank"] = df["growth_score"].rank(ascending=False, method="min").astype(int)
    df = df.sort_values("rank")

    log.info(f"  Score range: [{df['growth_score'].min():.4f}, {df['growth_score'].max():.4f}]")
    log.info(f"  Top scorer: {df.iloc[0]['subdistrict']}, {df.iloc[0]['district']}, {df.iloc[0]['state']}")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# STEP 6 — Sensitivity analysis
# ─────────────────────────────────────────────────────────────────────────────
def sensitivity_analysis(df: pd.DataFrame, base_weights: dict) -> pd.DataFrame:
    """
    Test how the Top 10 changes when each weight is shifted ±10 pp.
    Returns a summary DataFrame.
    """
    log.info("Running sensitivity analysis …")
    results = []
    weight_cols = list(base_weights.keys())

    for focus_col in weight_cols:
        for direction, delta in [("+10pp", 0.10), ("-10pp", -0.10)]:
            alt_weights = base_weights.copy()
            alt_weights[focus_col] = max(0, alt_weights[focus_col] + delta)
            # Redistribute remainder equally among others
            remaining = 1.0 - alt_weights[focus_col]
            other_cols = [c for c in weight_cols if c != focus_col]
            for oc in other_cols:
                alt_weights[oc] = remaining / len(other_cols)

            alt_score = sum(alt_weights[c] * df[c] for c in weight_cols)
            alt_top10 = df.assign(alt_score=alt_score).nlargest(10, "alt_score")["GID_3"].tolist()
            base_top10 = df.nlargest(10, "growth_score")["GID_3"].tolist()
            overlap = len(set(alt_top10) & set(base_top10))

            results.append({
                "weight_changed": focus_col,
                "direction": direction,
                "new_weight": round(alt_weights[focus_col], 2),
                "top10_overlap_with_base": overlap,
                "alt_top1": df.assign(alt_score=alt_score).nlargest(1, "alt_score")["subdistrict"].iloc[0],
            })

    return pd.DataFrame(results)


# ─────────────────────────────────────────────────────────────────────────────
# STEP 7 — Clean display name (fix 'n.a.' subdistrict names)
# ─────────────────────────────────────────────────────────────────────────────
def clean_display_name(df: pd.DataFrame) -> pd.DataFrame:
    """
    GADM uses 'n.a. (XXXX)' for unnamed sub-districts.
    Replace these with 'District: <district_name> (unnamed sub-district)' for clarity.
    """
    df = df.copy()
    mask = df["subdistrict"].str.startswith("n.a.", na=False)
    df.loc[mask, "subdistrict_display"] = df.loc[mask, "district"] + " (sub-district)"
    df.loc[~mask, "subdistrict_display"] = df.loc[~mask, "subdistrict"]
    log.info(f"  Cleaned {mask.sum()} unnamed sub-district display names")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# STEP 8 — Save outputs
# ─────────────────────────────────────────────────────────────────────────────
OUTPUT_COLS = [
    "rank", "subdistrict_display", "subdistrict", "district", "state",
    "centroid_lat", "centroid_lon", "area_km2",
    "growth_score",
    "ntl_change_pct_norm", "ndvi_change_abs_norm", "nfhs_development_index_norm",
    "ntl_2020", "ntl_2024", "ntl_change_pct",
    "ndvi_2020", "ndvi_2024", "ndvi_change_abs",
    "nfhs_development_index",
    "GID_3",
]

def save_outputs(df: pd.DataFrame):
    os.makedirs("data/output", exist_ok=True)

    # Top 100
    top100 = df.head(100)[OUTPUT_COLS].copy()
    top100.to_csv(TOP100_PATH, index=False)
    log.info(f"✅ Saved Top 100 → {TOP100_PATH}")

    # Full ranked list
    all_ranked = df[OUTPUT_COLS].copy()
    all_ranked.to_csv(ALL_RANKED_PATH, index=False)
    log.info(f"✅ Saved all ranked → {ALL_RANKED_PATH}")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    log.info("=" * 60)
    log.info("Phase 3 — Economic Growth Scoring Algorithm")
    log.info("=" * 60)

    # Step 1: Load
    df = load_master(MASTER_PATH)

    # Step 2: Outlier capping
    log.info("Capping outliers at 1st and 99th percentile …")
    feature_cols = ["ntl_change_pct", "ndvi_change_abs", "nfhs_development_index"]
    df = cap_outliers(df, feature_cols, lower_pct=1, upper_pct=99)

    # Step 3: Fill NaN
    log.info("Filling NaN values with column median …")
    df = fill_nulls(df, feature_cols)

    # Step 4: Normalise
    log.info("Normalising features to [0, 1] …")
    df = normalise(df, feature_cols)

    # Step 5: Score
    log.info("Computing composite Economic Growth Score …")
    log.info(f"  Weights: NTL={WEIGHTS['ntl_change_pct_norm']:.0%}  "
             f"NDVI={WEIGHTS['ndvi_change_abs_norm']:.0%}  "
             f"NFHS={WEIGHTS['nfhs_development_index_norm']:.0%}")
    df = compute_score(df, WEIGHTS)

    # Step 6: Sensitivity
    sensitivity_df = sensitivity_analysis(df, WEIGHTS)

    # Step 7: Clean names
    df = clean_display_name(df)

    # Step 8: Save
    save_outputs(df)

    # ── Pretty print results ─────────────────────────────────────────────────
    log.info("=" * 60)
    log.info("TOP 20 SUB-DISTRICTS BY ECONOMIC GROWTH SCORE")
    log.info("=" * 60)

    top20 = df.head(20)[["rank","subdistrict_display","district","state",
                          "growth_score","ntl_change_pct_norm","ndvi_change_abs_norm",
                          "ntl_change_pct","ndvi_change_abs","nfhs_development_index"]]
    print()
    print(top20.to_string(index=False))

    print()
    print("=== SCORING WEIGHTS ===")
    for col, w in WEIGHTS.items():
        print(f"  {col:20s}: {w:.0%}")

    print()
    print("=== SENSITIVITY ANALYSIS ===")
    print("(How many of the Top 10 remain in Top 10 when a weight shifts ±10pp)")
    print(sensitivity_df.to_string(index=False))

    print()
    print("=== SCORE DISTRIBUTION ===")
    print(df["growth_score"].describe().round(4))

    print()
    print("=== STATE DISTRIBUTION (Top 100) ===")
    top100 = df.head(100)
    print(top100.groupby("state").size().sort_values(ascending=False).to_string())

    log.info("=" * 60)
    log.info("Phase 3 Complete!")
    log.info(f"  Top 100 → {TOP100_PATH}")
    log.info(f"  All ranked → {ALL_RANKED_PATH}")
    log.info("=" * 60)

    return df


if __name__ == "__main__":
    main()
