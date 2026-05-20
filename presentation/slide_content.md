# Presentation Slide Content
## Kritter Assignment — Village Economic Growth Intelligence

---

## SLIDE 1 — The Problem

**Title:** Why Village Economic Growth is Invisible

**Headline stat (big, bold):**
> India has 640,000 villages. Official statistics barely see any of them.

**Bullet points:**
- GDP and economic surveys stop at the district level — the village is a blind spot
- Traditional surveys are expensive, slow, and cover only a tiny fraction of villages
- Yet village economies are where 65% of India's population lives and works
- **The question:** Which villages are actually growing — and where is momentum building?

**Key message (bottom):**
> Satellites see everything. We use them as an economic lens.

**Suggested visual:** Simple split — left: "What official data shows" (blurry/low-res map), right: "What satellites see" (high-res nighttime lights image of India)

---

## SLIDE 2 — Our Approach

**Title:** Measuring Growth Through Satellite Signals

**Subtitle:** A proxy-based composite methodology — no ground surveys required

**3-column layout:**

| 🔆 Nighttime Lights | 🌱 NDVI (Vegetation) | 📊 NFHS Survey |
|---------------------|----------------------|----------------|
| NASA VIIRS satellite | Sentinel-2, ESA | India NFHS-5, 2019-21 |
| Monthly radiance composites | Kharif season (Jun–Oct) | 704 districts |
| 2020 vs 2024 | 2020 vs 2024 | Development index |
| More light = more activity | More green = more crops | Poverty reduction proxy |
| **Weight: 40%** | **Weight: 35%** | **Weight: 25%** |

**Formula box:**
```
Growth Score = 0.40 × ΔNTL + 0.35 × ΔNDVI + 0.25 × NFHS Index
```

**Data pipeline (one line):**
GADM boundaries → GEE extraction → NFHS join → Normalise → Score → Rank

**Suggested visual:** The methodology diagram (outputs/charts/methodology_diagram.png)

---

## SLIDE 3 — The Data

**Title:** Coverage & Scale

**Big numbers (3 across):**
- **2,347** sub-districts evaluated
- **4** satellite image composites (NTL 2020, NTL 2024, NDVI 2020, NDVI 2024)
- **704** districts with NFHS-5 survey data

**Coverage table:**
| Dataset | Coverage |
|---------|----------|
| Nighttime Lights | **100%** of sub-districts |
| Sentinel-2 NDVI | **96%** of sub-districts |
| NFHS-5 District Data | **97%** of sub-districts |

**Tools used:**
- Google Earth Engine (satellite extraction, batched API)
- Python: GeoPandas, Rasterio, scikit-learn, Folium
- GADM Level-3 boundaries (sub-district polygons)

**Note:** *All data is publicly available and reproducible. Full code + methodology in GitHub.*

---

## SLIDE 4 — Key Findings

**Title:** Top 100 Economically Growing Sub-districts (2020–2024)

**Left side — Top 10 table:**
| Rank | Sub-district | District | State | Score |
|------|-------------|----------|-------|-------|
| 1 | Chavakkad | Thrissur | Kerala | 0.887 |
| 2 | Surat | Surat | Gujarat | 0.847 |
| 3 | Kotamangalam | Ernakulam | Kerala | 0.829 |
| 4 | Cannanore | Kannur | Kerala | 0.808 |
| 6 | Dhamtari | Dhamtari | Chhattisgarh | 0.806 |
| 7 | Raipur | Raipur | Chhattisgarh | 0.805 |
| 8 | Pernem | North Goa | Goa | 0.799 |
| 9 | Denkanikota | Krishnagiri | Tamil Nadu | 0.793 |

**Right side — 3 insight bullets:**
- 🔴 **Kerala leads** with 23/100 top sub-districts — driven by agricultural modernization + remittance economy + high human development baseline
- 🔵 **Two growth profiles:** Industrial growers (high NTL, moderate NDVI — Surat, Denkanikota/Hosur belt) vs Agricultural growers (moderate NTL, high NDVI — Kerala's farming belts)
- 🟡 **Northeast India nearly absent** — cloud cover limits NDVI data quality in Assam, Meghalaya (except Meghalaya: 4 entries)

**Suggested visual:** Top 20 bar chart (outputs/charts/top20_bar.png)

---

## SLIDE 5 — Visualizations

**Title:** Geographic Distribution of Growth

**Main visual (full slide, ~70%):** Map screenshot or embed (outputs/map.html screenshot)

**Caption/annotation boxes on map:**
- Arrow to Kerala cluster: "23 of Top 100 — highest agricultural NDVI growth in India"
- Arrow to Gujarat (Surat): "#2 — India's fastest NTL growth rate (93%)"
- Arrow to Chhattisgarh: "Industrial + mining region — strong dual-signal growth"
- Arrow to Tamil Nadu corridor: "Bengaluru tech spillover zone — Hosur, Denkanikota, Kolar"

**Bottom row — 2 small charts:**
- State distribution donut (outputs/charts/state_distribution.png)
- Score component breakdown (outputs/charts/score_components.png)

---

## SLIDE 6 — Limitations

**Title:** What This Analysis Can and Cannot Tell Us

**Left (What we CAN say):**
- ✅ Which sub-districts showed the strongest multi-signal growth proxy
- ✅ Where satellite-visible economic momentum is building
- ✅ Reproducible, scalable ranking across 2,347+ administrative units
- ✅ Methodology transparent and adjustable (weight sensitivity tested)

**Right (What we CANNOT say):**
- ❌ This is not a direct measurement of GDP or income
- ❌ GADM sub-districts ≠ individual villages (far coarser)
- ❌ NFHS-5 is from 2019-21 — doesn't capture post-COVID changes
- ❌ 2020 COVID baseline may inflate apparent 2024 growth
- ❌ NTL can be noisy (industrial accidents, events)

**Key honest statement (bold, centre):**
> *"This is a directional signal, not ground truth. It tells you where to look — not the final answer."*

---

## SLIDE 7 — Next Steps

**Title:** What We'd Do With More Time & Data

**4 quadrants:**

**Better Data:**
- Census of India village-level shapefiles (640,000 actual villages)
- GST registration data by pin-code (direct economic activity)
- PM Kisan / MGNREGS disbursement data (government scheme uptake)

**Better Methodology:**
- Machine learning weighting (train on known high-growth districts)
- Time-series analysis (track trajectory, not just 2-point delta)
- Road network change from satellite (OSMnx temporal diff)

**Better Validation:**
- Ground-truth check: visit 5-10 top-ranked sub-districts
- Compare against RBI district-level credit growth data
- Cross-validate with state planning department assessments

**Scaled Product:**
- Annual update pipeline (fully automated GEE → score → map)
- District/tehsil-level economic intelligence dashboard
- Village-level resolution with village boundary data

---

*Presentation Content | Kritter Assignment | May 2026*
