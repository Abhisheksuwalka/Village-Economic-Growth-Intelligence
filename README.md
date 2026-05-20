# Village Economic Growth Intelligence
## Kritter Software Technologies — Candidate Assignment

> **TL;DR:** A data pipeline that identifies the **Top 100 economically growing sub-districts in India (2020–2024)** using satellite imagery (VIIRS Nighttime Lights + Sentinel-2 NDVI) and NFHS-5 survey data, combined into a composite growth score and visualized on an interactive map.

📊 **[View the Final Presentation Deck](https://docs.google.com/presentation/d/1ntynHp4B1j4r5MA5PUSwvJPMzl1IdvtNR5dRS36Ul20/edit?usp=sharing)**

---

## 🏆 Key Results

| Rank | Sub-district | District | State | Score |
|------|-------------|----------|-------|-------|
| 1 | Chavakkad | Thrissur | Kerala | 0.887 |
| 2 | Surat | Surat | Gujarat | 0.847 |
| 3 | Kotamangalam | Ernakulam | Kerala | 0.829 |
| 4 | Cannanore | Kannur | Kerala | 0.808 |
| 6 | Dhamtari | Dhamtari | Chhattisgarh | 0.806 |

**Kerala dominates** with 23 of the Top 100 sub-districts, followed by Tamil Nadu (16), Gujarat (11), and Karnataka (10).

---

## 📁 Project Structure

```
kritter/
├── README.md
├── requirements.txt
├── data_sources.md              # Why each data source was chosen
├── data/
│   ├── raw/
│   │   ├── gadm41_IND.gpkg      # GADM Level-3 India boundaries
│   │   └── districtwise_data/   # NFHS-5 district JSON files
│   ├── processed/
│   │   ├── nfhs5_processed.csv  # NFHS-5 district development index
│   │   └── master_dataset.csv   # 2,347 sub-districts × 21 features
│   └── output/
│       ├── top_100_subdistricts.csv   # ⭐ Main deliverable
│       └── all_ranked.csv             # All 2,347 ranked
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_pipeline.ipynb
│   └── 03_scoring.ipynb
├── src/
│   ├── pipeline.py       # ETL: GADM + GEE + NFHS → master_dataset
│   ├── scoring.py        # Scoring & ranking algorithm
│   └── visualize.py      # Maps and charts
└── outputs/
    ├── map.html                         # ⭐ Interactive Folium map
    └── charts/
        ├── top20_bar.png
        ├── score_scatter.png
        ├── state_distribution.png
        └── score_components.png
```

---

## ⚡ How to Run

```bash
# 1. Clone the repository
git clone <repo-url> && cd kritter

# 2. Set up environment
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Authenticate Google Earth Engine
earthengine authenticate
# → Follow the browser prompt, log in with your Google account

# 4. Run the full pipeline (≈ 30 min — extracts satellite data via GEE)
python src/pipeline.py

# 5. Score and rank
python src/scoring.py

# 6. Generate visualizations
python src/visualize.py

# 7. Open the interactive map
open outputs/map.html
```

### Expected runtimes
| Step | Script | Time |
|------|--------|------|
| ETL Pipeline | `pipeline.py` | ~30 min (GEE extraction) |
| Scoring | `scoring.py` | ~5 sec |
| Visualization | `visualize.py` | ~2 min |

---

## 🗃️ Data Sources

| Source | Signal | Access |
|--------|--------|--------|
| [VIIRS DNB Monthly (NOAA)](https://developers.google.com/earth-engine/datasets/catalog/NOAA_VIIRS_DNB_MONTHLY_V1_VCMSLCFG) | Nighttime radiance (avg_rad) — proxy for electrification & economic activity | Google Earth Engine |
| [Sentinel-2 SR Harmonized (ESA)](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) | NDVI — proxy for agricultural productivity (Kharif season) | Google Earth Engine |
| [GADM v4.1 — India Level 3](https://gadm.org/download_country.html) | Sub-district polygon boundaries | Direct download |
| [NFHS-5 District Fact Sheets](https://rchiips.org/nfhs/factsheet_NFHS-5.shtml) | Composite development index (electricity, sanitation, literacy, health) | Included in `data/raw/` |

See `data_sources.md` for full justification.

---

## 📐 Methodology

### What is "Economic Growth"?
No single dataset captures village-level economic growth in India. We use a **proxy-based composite score** combining three independently-measured signals:

### Scoring Formula

```
Economic Growth Score =
    0.40 × Δ_NTL_normalized      (nighttime light % change, 2020→2024)
  + 0.35 × Δ_NDVI_normalized     (NDVI absolute change, Kharif 2020→2024)
  + 0.25 × NFHS_dev_index_norm   (district development index, NFHS-5)
```

### Weight Justification
- **NTL 40%:** Best-validated satellite proxy for economic activity (Henderson et al., 2012). Captures electrification, commercial lighting, infrastructure. 100% coverage across all 2,347 sub-districts.
- **NDVI 35%:** Agricultural productivity drives ~70% of rural income in India. Kharif NDVI change captures the most important growing season. 96% coverage.
- **NFHS 25%:** Ground-truth anchor. Cross-validates satellite signals with survey-based human development data. Prevents satellite noise from dominating. 97% coverage.

### Pipeline Steps
1. **Load** GADM Level-3 boundaries (2,347 sub-districts)
2. **Extract** VIIRS NTL mean per sub-district polygon — 2020 & 2024 (batched GEE, 100 polygons/batch)
3. **Extract** Sentinel-2 NDVI mean per polygon — Kharif 2020 & 2024 (cloud filter < 20%)
4. **Join** NFHS-5 district development index via fuzzy string matching
5. **Cap** outliers at 1st–99th percentile; **fill** NaN with column median
6. **Normalise** each feature to [0, 1] using MinMaxScaler
7. **Score** with weighted sum; **rank** all 2,347 sub-districts
8. **Output** Top 100 CSV + interactive map

### Robustness
Sensitivity analysis shows **7–10 of the Top 10 remain stable** when any single weight is shifted ±10 percentage points, confirming the ranking is not an artefact of specific weight choices.

---

## 🔍 Key Findings

1. **Southern/Western India dominates.** 78% of the Top 100 sub-districts are in Kerala, Tamil Nadu, Gujarat, Karnataka, and Maharashtra — states with better baseline infrastructure that enabled faster growth when investment arrived.

2. **Kerala is the standout.** 23 of 100 top sub-districts are in Kerala, despite being ~3% of India's land area. Kerala's combination of high agricultural modernization (NDVI growth), remittance-driven electrification (NTL growth), and already-strong human development (NFHS) creates consistently high composite scores.

3. **Two growth profiles exist.** The NTL-NDVI scatter reveals two archetypes: (a) *Urban/Industrial* growers — high NTL, low NDVI (e.g., Surat, Denkanikota/Hosur near Bengaluru's tech corridor), and (b) *Agricultural* growers — moderate NTL, high NDVI (e.g., Chavakkad, Kotamangalam in Kerala's farming belt).

4. **Northeastern India is largely absent** from the Top 100 (except Meghalaya), likely due to high cloud cover reducing Sentinel-2 NDVI coverage, and lower baseline NTL levels causing smaller absolute changes.

---

## ⚠️ Limitations

- **GADM Level 3 ≠ Revenue villages.** India has ~640,000 revenue villages; GADM Level 3 gives 2,347 sub-districts (tehsils). Results are at sub-district level, not individual village level.
- **NFHS-5 is district-level.** All sub-districts within a district share the same NFHS score — this reduces within-district differentiation.
- **Nighttime lights can be noisy.** Industrial accidents, festivals, or infrastructure projects can cause temporary spikes. Annual mean composites reduce but don't eliminate this.
- **NDVI cloud cover.** Northeastern states have high cloud cover during Kharif season, resulting in missing NDVI data for ~4% of sub-districts (filled with median).
- **2020 is a COVID baseline.** Economic activity in 2020 was suppressed by lockdowns, which may artificially inflate 2020→2024 growth rates in some sectors.

---

## 📚 References

- Henderson, J. V., Storeygard, A., & Weil, D. N. (2012). Measuring Economic Growth from Outer Space. *American Economic Review*, 102(2), 994–1028.
- GADM Database of Global Administrative Areas, version 4.1. https://gadm.org
- NFHS-5 (2019-21). International Institute for Population Sciences, Mumbai. https://rchiips.org
- Elvidge, C. D., et al. (2021). VIIRS Night-Time Lights. *International Journal of Remote Sensing*.

---

## Acknowledgements

AI assistance (Claude by Anthropic) was used during the development of this project for code structuring and debugging. All data sourcing decisions, methodology design, weight selection, and interpretation of findings are the author's own.

---

* Abhishek Suwalka Assignment Solution | May 2026*
