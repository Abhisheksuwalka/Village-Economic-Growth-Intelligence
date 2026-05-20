# Data Sources — Justification & Details

## Why a Proxy-Based Approach?
India has ~640,000 villages. No single dataset directly measures "economic growth" 
at the village level. Instead, we combine **satellite signals** and **public statistics** 
that are known to correlate with ground-level economic activity.

---

## Data Source 1: VIIRS Nighttime Lights (NTL)
- **What it measures:** Radiance of artificial light at night, per pixel (~500m resolution)
- **Why it's a proxy for economic growth:** More economic activity → more electrification, 
  commercial activity, and infrastructure → more light. This is a well-established proxy 
  used in peer-reviewed economics research (Henderson et al., 2012).
- **Years used:** 2020 (baseline) vs 2024 (latest)
- **Source:** NASA Black Marble VNP46A3 (monthly composites), accessed via Google Earth Engine
- **Product ID (GEE):** `NASA/VIIRS/002/VNP46A3`
- **Signal computed:** Mean NTL per village polygon, for each year

---

## Data Source 2: NDVI — Normalized Difference Vegetation Index
- **What it measures:** Vegetation greenness derived from Sentinel-2 or Landsat imagery
- **Why it's a proxy for economic growth:** Agricultural productivity directly drives 
  rural economic growth in India. An increase in NDVI indicates more productive farmland 
  or afforestation (e.g., from government schemes like MGNREGS).
- **Years used:** 2020 (baseline) vs 2024 (latest), averaged over Kharif season (Jun–Oct)
- **Source:** Sentinel-2 Surface Reflectance via Google Earth Engine
- **Product ID (GEE):** `COPERNICUS/S2_SR_HARMONIZED`
- **Formula:** NDVI = (NIR - Red) / (NIR + Red)

---

## Data Source 3: Village / Sub-district Boundaries (Shapefiles)
- **What it provides:** Polygon geometries for each village/sub-district in India
- **Why needed:** Required to spatially aggregate raster data (NTL, NDVI) to 
  administrative units (villages/districts)
- **Source:** GADM (Database of Global Administrative Areas) — Level 3 = sub-district level
- **URL:** https://gadm.org/download_country.html → Select "India" → GeoPackage format
- **File size:** ~350 MB for India Level 3
- **Alternative:** Census of India village boundaries from Bhuvan portal (more granular 
  but requires account)

---

## Data Source 4: WorldPop Population Density
- **What it measures:** Estimated population per grid cell (100m resolution)
- **Why it's a proxy for economic growth:** Population growth in a village signals 
  economic opportunity attracting in-migration. Declining villages are usually economically 
  stagnant.
- **Years used:** 2020 vs 2024
- **Source:** WorldPop Hub — India constrained individual countries dataset
- **URL:** https://hub.worldpop.org/geodata/listing?id=78
- **How to use:** Zonal statistics (sum of population raster within each village polygon)

---

## Data Source 5: NFHS-5 District Data (Poverty/Health Proxy)
- **What it measures:** District-level health and poverty indicators (2019–21 survey)
- **Why it's a proxy:** NFHS-5 captures household wealth index, access to services, 
  and nutrition — all correlated with economic development. Districts with better NFHS-5 
  scores tend to have more developed villages.
- **Note:** This is district-level data, so all villages in a district share the same value.
  It anchors our village-level scores to ground truth.
- **Source:** https://rchiips.org/nfhs/factsheet_NFHS-5.shtml
- **Key columns used:** Wealth index (richest quintile %), electricity access %, 
  improved sanitation %

---

## Data Source 6: OpenStreetMap Roads (via OSMnx)
- **What it measures:** Road network density (km of roads per km² of village area)
- **Why it's a proxy:** Road access is a leading indicator of economic integration 
  and infrastructure investment.
- **Source:** OpenStreetMap via Python `osmnx` library (no download needed, API-based)
- **Note:** We use road length / village area as the road density metric

---

## Summary Table

| # | Source | Signal | Level | Years | Access Method |
|---|--------|--------|-------|-------|---------------|
| 1 | VIIRS NTL (NASA) | Nighttime light radiance | ~500m raster | 2020, 2024 | Google Earth Engine |
| 2 | Sentinel-2 NDVI | Vegetation index | ~10m raster | 2020, 2024 | Google Earth Engine |
| 3 | GADM Level 3 | Village/subdistrict boundaries | Vector polygons | Current | Direct download |
| 4 | WorldPop | Population density | 100m raster | 2020, 2024 | Direct download |
| 5 | NFHS-5 | Poverty/health proxy | District | 2019-21 | Direct download (CSV) |
| 6 | OpenStreetMap | Road network density | Village | Current | OSMnx Python API |
