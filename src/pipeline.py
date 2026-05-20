"""
pipeline.py — Phase 2: ETL Data Pipeline
=========================================
Kritter Assignment: Village Economic Growth Intelligence

This script:
1. Loads GADM Level-3 sub-district boundaries (2,347 units)
2. Extracts VIIRS Nighttime Light (NTL) mean per sub-district — 2020 & 2024
3. Extracts Sentinel-2 NDVI mean per sub-district — 2020 & 2024 (Kharif season)
4. Fuzzy-joins NFHS-5 district development index to each sub-district
5. Outputs: data/processed/master_dataset.csv

Usage:
    source venv/bin/activate
    python src/pipeline.py

Runtime: ~20–40 minutes (GEE extraction runs in batches of 100 sub-districts)
"""

import os
import time
import json
import warnings
import logging
import difflib

import numpy as np
import pandas as pd
import geopandas as gpd
import ee

warnings.filterwarnings("ignore")

# ── Logging setup ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ── Config ───────────────────────────────────────────────────────────────────
GEE_PROJECT      = "kritter-village-growth"
GPKG_PATH        = "data/raw/gadm41_IND.gpkg"
NFHS_PATH        = "data/processed/nfhs5_processed.csv"
OUTPUT_PATH      = "data/processed/master_dataset.csv"

VIIRS_COLLECTION = "NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG"
S2_COLLECTION    = "COPERNICUS/S2_SR_HARMONIZED"

BATCH_SIZE       = 100   # sub-districts per GEE call (safe limit for Community Tier)
RETRY_DELAY_SEC  = 10    # seconds to wait before retrying a failed GEE call
MAX_RETRIES      = 3


# ─────────────────────────────────────────────────────────────────────────────
# STEP 1 — Load GADM sub-districts
# ─────────────────────────────────────────────────────────────────────────────
def load_gadm(gpkg_path: str) -> gpd.GeoDataFrame:
    """Load GADM Level-3 sub-districts and compute centroid + area."""
    log.info("Loading GADM Level-3 shapefile …")
    gdf = gpd.read_file(gpkg_path, layer="ADM_ADM_3")

    # Project to UTM 44N for accurate geometry measurements
    gdf_proj = gdf.to_crs("EPSG:32644")
    centroids_wgs84 = gdf_proj.geometry.centroid.to_crs("EPSG:4326")

    gdf["centroid_lon"] = centroids_wgs84.x
    gdf["centroid_lat"] = centroids_wgs84.y
    gdf["area_km2"]     = gdf_proj.geometry.area / 1e6

    # Keep only the columns we need
    keep = ["GID_3", "NAME_1", "NAME_2", "NAME_3",
            "centroid_lat", "centroid_lon", "area_km2", "geometry"]
    gdf = gdf[keep].copy()
    gdf.rename(columns={"NAME_1": "state", "NAME_2": "district",
                         "NAME_3": "subdistrict"}, inplace=True)

    log.info(f"  Loaded {len(gdf)} sub-districts across {gdf['state'].nunique()} states")
    return gdf


# ─────────────────────────────────────────────────────────────────────────────
# STEP 2 — GEE helpers
# ─────────────────────────────────────────────────────────────────────────────
def gdf_to_ee_features(gdf_subset: gpd.GeoDataFrame) -> ee.FeatureCollection:
    """Convert a GeoDataFrame subset to a GEE FeatureCollection."""
    features = []
    for _, row in gdf_subset.iterrows():
        geom = row.geometry.__geo_interface__
        feat = ee.Feature(
            ee.Geometry(geom),
            {"GID_3": row["GID_3"]}   # only pass the ID — keeps payload small
        )
        features.append(feat)
    return ee.FeatureCollection(features)


def extract_band_mean(
    fc: ee.FeatureCollection,
    image: ee.Image,
    band_name: str,
    scale: int = 500,
) -> dict:
    """
    Run reduceRegions for a single image over a FeatureCollection.
    Returns {GID_3: mean_value} dict.
    """
    reduced = image.select(band_name).reduceRegions(
        collection=fc,
        reducer=ee.Reducer.mean(),
        scale=scale,
    )
    results = reduced.getInfo()["features"]
    out = {}
    for feat in results:
        gid   = feat["properties"].get("GID_3", "")
        value = feat["properties"].get("mean", None)
        out[gid] = value
    return out


def extract_with_retry(fc, image, band_name, scale, label=""):
    """Wrapper around extract_band_mean with retry logic."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return extract_band_mean(fc, image, band_name, scale)
        except Exception as e:
            log.warning(f"  [{label}] attempt {attempt} failed: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY_SEC * attempt)
            else:
                log.error(f"  [{label}] all retries exhausted — returning NaNs")
                return {}


def build_ntl_images() -> tuple:
    """Return annual mean NTL images for 2020 and 2024."""
    def annual_ntl(year):
        return (
            ee.ImageCollection(VIIRS_COLLECTION)
            .filterDate(f"{year}-01-01", f"{year}-12-31")
            .select("avg_rad")
            .mean()
        )
    return annual_ntl(2020), annual_ntl(2024)


def compute_ndvi(image: ee.Image) -> ee.Image:
    """Add NDVI band to a Sentinel-2 image."""
    return image.addBands(
        image.normalizedDifference(["B8", "B4"]).rename("ndvi")
    )


def build_ndvi_images() -> tuple:
    """Return Kharif-season mean NDVI images for 2020 and 2024."""
    def kharif_ndvi(year):
        return (
            ee.ImageCollection(S2_COLLECTION)
            .filterDate(f"{year}-06-01", f"{year}-10-31")
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
            .map(compute_ndvi)
            .select("ndvi")
            .mean()
        )
    return kharif_ndvi(2020), kharif_ndvi(2024)


# ─────────────────────────────────────────────────────────────────────────────
# STEP 3 — Batched GEE extraction
# ─────────────────────────────────────────────────────────────────────────────
def extract_all_batched(gdf: gpd.GeoDataFrame) -> pd.DataFrame:
    """
    For each batch of BATCH_SIZE sub-districts, extract:
      - ntl_2020, ntl_2024   (VIIRS avg_rad, scale=500m)
      - ndvi_2020, ndvi_2024 (Sentinel-2 NDVI, scale=100m)

    Returns a DataFrame indexed by GID_3 with the 4 extracted columns.
    """
    log.info("Building GEE image objects …")
    ntl_2020_img, ntl_2024_img = build_ntl_images()
    ndvi_2020_img, ndvi_2024_img = build_ndvi_images()

    indices     = gdf.index.tolist()
    n_batches   = (len(indices) + BATCH_SIZE - 1) // BATCH_SIZE
    all_records = {}

    log.info(f"Starting batched extraction: {len(gdf)} sub-districts → {n_batches} batches of {BATCH_SIZE}")

    for batch_num in range(n_batches):
        batch_idx   = indices[batch_num * BATCH_SIZE : (batch_num + 1) * BATCH_SIZE]
        gdf_batch   = gdf.loc[batch_idx]
        fc          = gdf_to_ee_features(gdf_batch)
        label       = f"batch {batch_num+1}/{n_batches}"

        log.info(f"  Processing {label} ({len(gdf_batch)} sub-districts) …")

        ntl_20  = extract_with_retry(fc, ntl_2020_img,  "avg_rad", 500,  f"{label} NTL-2020")
        ntl_24  = extract_with_retry(fc, ntl_2024_img,  "avg_rad", 500,  f"{label} NTL-2024")
        ndvi_20 = extract_with_retry(fc, ndvi_2020_img, "ndvi",    100,  f"{label} NDVI-2020")
        ndvi_24 = extract_with_retry(fc, ndvi_2024_img, "ndvi",    100,  f"{label} NDVI-2024")

        for _, row in gdf_batch.iterrows():
            gid = row["GID_3"]
            all_records[gid] = {
                "ntl_2020":  ntl_20.get(gid,  np.nan),
                "ntl_2024":  ntl_24.get(gid,  np.nan),
                "ndvi_2020": ndvi_20.get(gid, np.nan),
                "ndvi_2024": ndvi_24.get(gid, np.nan),
            }

        # Save a checkpoint after every 5 batches so we don't lose progress
        if (batch_num + 1) % 5 == 0:
            checkpoint_df = pd.DataFrame.from_dict(all_records, orient="index")
            checkpoint_df.index.name = "GID_3"
            checkpoint_df.to_csv("data/processed/_gee_checkpoint.csv")
            log.info(f"  → Checkpoint saved ({len(all_records)} records so far)")

        # Brief pause to stay within GEE rate limits
        time.sleep(1)

    gee_df = pd.DataFrame.from_dict(all_records, orient="index")
    gee_df.index.name = "GID_3"
    log.info(f"GEE extraction complete: {len(gee_df)} records")
    return gee_df.reset_index()


# ─────────────────────────────────────────────────────────────────────────────
# STEP 4 — Fuzzy-join NFHS-5 to sub-districts
# ─────────────────────────────────────────────────────────────────────────────
def fuzzy_match_district(name: str, candidates: list[str], threshold: float = 0.6) -> str | None:
    """Return the best fuzzy match for `name` from `candidates`, or None."""
    name_lower = name.lower().strip()
    candidates_lower = [c.lower().strip() for c in candidates]
    matches = difflib.get_close_matches(name_lower, candidates_lower, n=1, cutoff=threshold)
    if matches:
        # Return the original-case candidate
        idx = candidates_lower.index(matches[0])
        return candidates[idx]
    return None


def join_nfhs(gdf: gpd.GeoDataFrame, nfhs: pd.DataFrame) -> gpd.GeoDataFrame:
    """
    Fuzzy-join NFHS-5 district data to GADM sub-districts.
    Matches on (state, district) pair with fuzzy string matching.
    """
    log.info("Joining NFHS-5 data to sub-districts …")

    # Normalize state names for joining
    def normalize(s):
        return s.lower().strip().replace("  ", " ")

    nfhs["state_norm"]    = nfhs["state"].apply(normalize)
    nfhs["district_norm"] = nfhs["district"].apply(normalize)

    # Build a lookup: state_norm → list of district_norms
    nfhs_districts_by_state = {}
    for state_norm, grp in nfhs.groupby("state_norm"):
        nfhs_districts_by_state[state_norm] = grp["district_norm"].tolist()

    nfhs_lookup = nfhs.set_index(["state_norm", "district_norm"])

    matched_rows = []
    unmatched    = []

    for _, row in gdf.iterrows():
        state_norm    = normalize(row["state"])
        district_norm = normalize(row["district"])

        # Try exact match first
        if (state_norm, district_norm) in nfhs_lookup.index:
            nfhs_row = nfhs_lookup.loc[(state_norm, district_norm)]
        else:
            # Try fuzzy on district within same state
            candidates = nfhs_districts_by_state.get(state_norm, [])
            best_match = fuzzy_match_district(district_norm, candidates)
            if best_match and (state_norm, best_match) in nfhs_lookup.index:
                nfhs_row = nfhs_lookup.loc[(state_norm, best_match)]
            else:
                unmatched.append(f"{row['state']} / {row['district']}")
                nfhs_row = pd.Series(dtype=float)  # NaN row

        nfhs_cols = ["nfhs_development_index", "electricity_access_pct",
                     "improved_sanitation_pct", "clean_cooking_fuel_pct",
                     "women_literacy_pct"]
        for col in nfhs_cols:
            gdf.loc[row.name, col] = nfhs_row.get(col, np.nan) if len(nfhs_row) else np.nan

    if unmatched:
        log.warning(f"  {len(unmatched)} sub-districts could not be matched to NFHS-5:")
        for u in unmatched[:10]:
            log.warning(f"    ✗ {u}")
        if len(unmatched) > 10:
            log.warning(f"    … and {len(unmatched)-10} more")

    match_pct = (1 - len(unmatched) / len(gdf)) * 100
    log.info(f"  NFHS join complete: {match_pct:.1f}% of sub-districts matched")
    return gdf


# ─────────────────────────────────────────────────────────────────────────────
# STEP 5 — Compute change metrics & save
# ─────────────────────────────────────────────────────────────────────────────
def compute_changes(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute percentage change for NTL and absolute change for NDVI.
    These delta columns are the primary inputs for scoring.
    """
    log.info("Computing change metrics …")

    # NTL: % change (handle zero baseline by adding small epsilon)
    eps = 1e-6
    df["ntl_change_pct"] = (
        (df["ntl_2024"] - df["ntl_2020"]) / (df["ntl_2020"].abs() + eps)
    ) * 100

    # NDVI: absolute change (NDVI is already dimensionless [-1, 1])
    df["ndvi_change_abs"] = df["ndvi_2024"] - df["ndvi_2020"]

    # Flag data quality
    df["has_ntl"]  = df["ntl_2020"].notna()  & df["ntl_2024"].notna()
    df["has_ndvi"] = df["ndvi_2020"].notna() & df["ndvi_2024"].notna()
    df["has_nfhs"] = df["nfhs_development_index"].notna()

    log.info(f"  NTL coverage:  {df['has_ntl'].mean()*100:.1f}%")
    log.info(f"  NDVI coverage: {df['has_ndvi'].mean()*100:.1f}%")
    log.info(f"  NFHS coverage: {df['has_nfhs'].mean()*100:.1f}%")

    return df


def save_master(gdf: gpd.GeoDataFrame, gee_df: pd.DataFrame, output_path: str):
    """Merge GEE results with GADM+NFHS and save master_dataset.csv."""
    log.info("Merging GEE results and saving master dataset …")

    # Drop geometry for the CSV output (keep coordinates)
    gdf_no_geom = gdf.drop(columns=["geometry"])

    master = gdf_no_geom.merge(gee_df, on="GID_3", how="left")
    master = compute_changes(master)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    master.to_csv(output_path, index=False)
    log.info(f"✅ Saved master_dataset.csv → {output_path}")
    log.info(f"   Shape: {master.shape}  ({master['has_ntl'].sum()} rows with full NTL data)")
    return master


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    log.info("=" * 60)
    log.info("Phase 2 Pipeline — Village Economic Growth Intelligence")
    log.info("=" * 60)

    # Init GEE
    log.info(f"Initializing GEE (project={GEE_PROJECT}) …")
    ee.Initialize(project=GEE_PROJECT)
    log.info("✅ GEE initialized")

    # Step 1: Load GADM
    gdf = load_gadm(GPKG_PATH)

    # Step 2: Load NFHS
    log.info("Loading NFHS-5 processed data …")
    nfhs = pd.read_csv(NFHS_PATH)
    log.info(f"  Loaded {len(nfhs)} districts")

    # Step 3: Join NFHS to GADM sub-districts
    gdf = join_nfhs(gdf, nfhs)

    # Step 4: GEE extraction (batched)
    # Check for existing checkpoint to resume
    checkpoint_path = "data/processed/_gee_checkpoint.csv"
    if os.path.exists(checkpoint_path):
        log.info(f"Found checkpoint at {checkpoint_path} — loading …")
        gee_df = pd.read_csv(checkpoint_path)
        already_done = set(gee_df["GID_3"].tolist())
        remaining_gdf = gdf[~gdf["GID_3"].isin(already_done)].copy()
        log.info(f"  Resuming: {len(already_done)} done, {len(remaining_gdf)} remaining")
        if len(remaining_gdf) > 0:
            gee_new = extract_all_batched(remaining_gdf)
            gee_df = pd.concat([gee_df, gee_new], ignore_index=True)
    else:
        gee_df = extract_all_batched(gdf)

    # Step 5: Save master
    master = save_master(gdf, gee_df, OUTPUT_PATH)

    log.info("=" * 60)
    log.info("Phase 2 Complete!")
    log.info(f"Output: {OUTPUT_PATH}")
    log.info(f"Shape:  {master.shape}")
    log.info("Columns: " + ", ".join(master.columns.tolist()))
    log.info("=" * 60)

    print("\n--- QUICK STATS ---")
    print(master[["ntl_2020","ntl_2024","ntl_change_pct",
                   "ndvi_2020","ndvi_2024","ndvi_change_abs",
                   "nfhs_development_index"]].describe().round(3))
    return master


if __name__ == "__main__":
    main()
