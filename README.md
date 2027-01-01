# Istanbul Pluvial Flood Catastrophe Model
### Hazard → Exposure → Vulnerability → Financial loss | EP curve · AAL · 1-in-200 (Solvency II) · uncertainty

[![DOI](https://zenodo.org/badge/github/1467424534.svg)](https://doi.org/10.5281/zenodo.25612122)

An open, end-to-end **probabilistic catastrophe model for flash/pluvial flood in Istanbul**, built the way insurers and reinsurers structure cat models, with its building-level depths calibrated to the **8–9 September 2009 flash flood**, and reviewed for model risk. It runs on a laptop with NumPy, pandas and Matplotlib, and exports **Oasis LMF** files and a **CLIMADA** bridge.

📄 **Paper:** [`docs/paper.md`](docs/paper.md) · [PDF](docs/paper.pdf). It covers the method, results, uncertainty analysis, a validation scorecard and recommendations.

📦 **Cite the code:** archived on Zenodo, [doi:10.5281/zenodo.25612122](https://doi.org/10.5281/zenodo.25612122) (all versions; 1 km WRF rainfall fields: [doi:10.5281/zenodo.25655185](https://doi.org/10.5281/zenodo.25655185); v0.10.4: [doi:10.5281/zenodo.25868872](https://doi.org/10.5281/zenodo.25868872); v0.10.3: [doi:10.5281/zenodo.25657371](https://doi.org/10.5281/zenodo.25657371); v0.10.1: [doi:10.5281/zenodo.25647671](https://doi.org/10.5281/zenodo.25647671); v0.10.0: [doi:10.5281/zenodo.25626359](https://doi.org/10.5281/zenodo.25626359); v0.9.1: [doi:10.5281/zenodo.25612123](https://doi.org/10.5281/zenodo.25612123)).

---

> **Status of the loss numbers.** All losses refer to an illustrative EUR 5 bn portfolio with a terrain-based (HAND) depth proxy. They are not validated against observed losses or insurance claims and are sensitivity results, not a risk estimate for any real portfolio.
>
> **v0.10.1 (25 Dec 2026):** few-cluster tests (wild cluster bootstrap over years: EMOS p = 0.007), a selection check (the low summer gauge/ERA5 ratio of the ERA5-selected sample is a selection effect; on gauge-selected summer days ERA5 is 3.7 times too low), the ARF uncertainty propagated into the scale/error split (scale explains 19 %, 13–29 %, of the European-side gap) and a study map.
>
> **v0.10.0 (25 Dec 2026): benchmark of rainfall corrections with one gauge and one year held out.** Ten corrections of ERA5 heavy daily rain are scored at gauges left out together with their year, after three independent reviews. A censored EMOS regression gains 12 % over a gauge climatology on heavy-rain days (95 % interval 4–20 %; 16 % for a censored shifted gamma form; exploratory, with a confirmation plan fixed in `CONFIRMATION_PLAN.md`), with gains up to about 30 mm; flexible machine learning is not better, no method gains significantly for 40 mm and more or for annual maxima, and the fixed factors used in catastrophe models, this model's included, do not beat climatology. See the ML section below, paper Section 5.6 and the CHANGELOG.
>
> **v0.9.0 (20 Dec 2026): stochastic storm transposition.** The storm location is now a random variable: 41 years of CERRA-Land storms, with 1 km WRF structure for five events, are moved across a statistically homogeneous region onto Istanbul. The 1-in-200 loss agrees with the current model within sampling uncertainty (EUR 24.0 m, 19.7–26.4 m, against 21.9–24.5 m), though both rest on the same gauge scaling; the average annual loss is higher and the extreme tail lighter; the gauge correction is the largest uncertainty. See the section below and [`CHANGELOG.md`](CHANGELOG.md).
>
> **v0.8.0 (11 Dec 2026): regional reanalysis.** The gauge-corrected 5.5 km CERRA-Land reanalysis removes the rainfall bias on the Asian side but not on the European side, and a CERRA-driven WRF run still misplaces the 2009 storm core. See the section below and paper Section 5.9.
>
> **v0.3 (22 Nov 2026): review revision.** Following an expert review, the ERA5 correction, the storm footprint, the validation and the uncertainty treatment were redone with official open data. Headline numbers changed. See [`CHANGELOG.md`](CHANGELOG.md) for what changed, when and why.

**What this model is:** a research prototype and scenario tool whose results are very sensitive to assumptions. The losses below belong to an **illustrative EUR 5 bn portfolio**, not to Istanbul as a whole. It is not a pricing or internal-model tool.

## Interactive risk simulator

**[Open the live simulator](https://cyamanlar.github.io/istanbul-flood-cat-model/simulator/)** (Turkish and English) — an interactive dashboard that re-runs the cat model (10,000 simulated years) in the browser as you move the levers:

| Lever group | Levers |
|---|---|
| Climate | global warming (0–4 °C), rainfall scaling per °C (5–14 %, a stress test) |
| Hazard data | ERA5 correction multiplier (×0.6–1.4 around the gauge-based factors), storm footprint size (15–120 km) |
| Adaptation & land use | drainage capacity in flood-prone zones, floodplain development, raised ground floors |
| Insurance terms | deductible (0–5 % of TIV) |

It shows AAL, the 1-in-200 (Solvency II) loss, TVaR 99.5 %, the loss of a stylised extreme storm shaped after 2009, the EP curve with the P5–P95 band of the ERA5 correction, and the AAL by district. Under this model's assumptions, +2.5 °C (at 7 %/°C) roughly doubles the AAL of the example portfolio; the same warming with drainage at 100 mm/day and floors raised 0.3 m brings it about 75 % below today's level. Doubling the share of values in flood-prone zones raises the 1-in-200 loss more than +2.5 °C does.

Two further tabs show the evidence: **Validation** (rain on reported flood days, gauges versus ERA5, district maps and a scorecard; [open](https://cyamanlar.github.io/istanbul-flood-cat-model/simulator/#val)) and **Scale (ARF)** (point versus grid-cell rainfall; [open](https://cyamanlar.github.io/istanbul-flood-cat-model/simulator/#arf)), built by `scripts/build_validation_data.py`. `python tests/test_dashboard.py --browser` checks that the page matches the outputs.

The page (`docs/simulator/index.html`) is self-contained and also opens locally by double-click. Its data is built by `scripts/build_simulator_data.py`. The browser engine uses the mean damage ratio, one portfolio and 10,000 years, so its numbers differ from the full Python model.

## Why this matters

Istanbul is a city of about 16 million people on steep coastal terrain. Short convective storms overwhelm drainage within an hour. On 9 September 2009 the Ayamama stream flooded İkitelli and the districts downstream; a gauge-driven hydrological model put the peak above the 500-year flood (Yucel, 2015). On 13–15 October 2026 up to 277 mm fell around the Bosphorus and the northern districts (İBB/AKOM; MGM reports 186 mm in 24 hours), and the Istanbul Governor's Office logged 1,277 flooding reports on 14 October alone. Flood sits in private property books, and Solvency II calibrates capital to the 1-in-200-year loss. EIOPA also asks insurers to test climate scenarios in the ORSA.

## Key results (v0.3)

Illustrative EUR 5 bn property portfolio. All losses are **insured losses of this portfolio, net of a 1 % deductible per location** (called "gross" in insurance terms: before reinsurance); they are not economic losses for the city. The **central estimate and 90 % range** come from 40 runs that vary every uncertain assumption (ERA5 correction, storm footprint, rainfall–depth transfer, drainage threshold, portfolio realisation; `scripts/epistemic_uncertainty.py`). The **reference run** is one fixed portfolio and 50,000 years, used for the EP curve and the figures.

| Metric | Central (P50) | 90 % range (P5–P95) | Reference run | Monte Carlo error (±, 90 %) |
|---|---:|---:|---:|---:|
| **AAL** (EUR m) | **1.8** | 0.7–4.2 | 1.19 | 0.03 |
| **1-in-200 loss, VaR 99.5 %** (EUR m) | **34** | 21–54 | 21.9 | 0.8 |
| TVaR 99.5 % (EUR m) | 59 | 34–81 | 39.8 | 3.4 |

The model uncertainty (range) is about 40 times wider than the sampling error of 50,000 years. More simulated years do not make the answer more certain; better data does.

Reference-run EP curve: 1-in-10 3.4, 1-in-50 12.1, 1-in-100 16.7, 1-in-200 21.9, 1-in-500 30.9 EUR m. A **stylised** extreme storm shaped after 2009 (hand-set rainfall, up to 230 mm over whole grid cells) costs 35.5 EUR m, about 1-in-680 years on the reference curve. It is not a reconstruction: with the 2009 station totals instead, the same portfolio loses 0.7–16 EUR m, about 1-in-5 to 1-in-94 years, depending on how the stations are mapped to the grid (`scripts/scenario_2009_check.py`).

**Climate stress test.** Under this model's assumption of +7 % rainfall per °C, the AAL of the example portfolio rises 61 % at +1.5 °C and 119 % at +2.5 °C; the 1-in-200 loss rises 26 % and 49 %. This is a sensitivity test, not a projection for Istanbul (see roadmap).

![EP curve](outputs/figures/03_ep_curve.png)

### Finding 1: ERA5 misses where convective storms fall; its long-run bias is smaller and differs by side of the Bosphorus

* **Single storm days.** Against MGM hourly gauges for 8–9 September 2009, the gauge/ERA5 ratio over the same 48 hours ranges from **1.5 to 6.3 on the European side** and falls **below 1 on the Asian side** (Şile 0.47, Gebze 0.09) (`scripts/era5_vs_mgm_2009.py`). On the AKOM gauges the event-day ratio reaches ×9.8 at Olimpiyat (`scripts/era5_event_check.py`). ERA5 places the convective core in the wrong location rather than scaling it down uniformly.
* **Long-run statistics.** Over the same years (2011–2023), the mean annual maximum daily rainfall at seven IBB water-supply dam gauges is **1.69× ERA5 on the European side** (90 % CI 1.43–1.99, resampling whole years) and **1.41× on the Asian side** (1.11–1.78) (`scripts/bias_matched_period.py`, `outputs/tables/bias_zonal_factors.csv`). v0.3 uses these zonal factors instead of the single v0.2 factor of 1.8, with their uncertainty.
* **Independence.** The v0.2 check used 5 MGM records that sit in only **3 independent ERA5 cells**; the v0.3 matched-period check uses 7 gauges in 6 cells over 91 station-years.

![ERA5 vs stations](outputs/figures/06_era5_vs_stations.png)

### Extreme-value checks

On raw ERA5 1950–2025 (`scripts/extreme_value_diagnostics.py`): the 90 % confidence interval of the GEV 100-year daily rainfall is about **±15 %** per cell (bootstrap, 12–20 %); a **Mann-Kendall test finds no trend** in the annual maxima (2 of 32 cells significant at 5 %, about the false-positive rate; regional mean p = 0.38), unlike the rising station extremes reported for Istanbul, which ERA5 may smooth out; a **peaks-over-threshold GPD fit** gives 100-year levels within −15 % to +12 % of the GEV (median ratio 0.98).

### Finding 1b: October 2026, an event not used in calibration

ERA5 caught the 13–15 October 2026 storm far better than 2009: reported station totals (İBB/AKOM, 10 stations) are **1.4–3.3× ERA5** in the same cells (2009: up to ×9.8), and ERA5's 88 mm day in the 41.25N 28.75E cell is the **largest in that cell since 1950** (`scripts/era5_event_check.py`, `scripts/event_2026_return_period.py`). With the v0.3 factors, the model gives this ERA5 field return periods of 20–115 years by cell, and the illustrative portfolio would lose about EUR 14 m (about 1-in-70 years on the reference curve). But the 186 mm reported for 24 hours (MGM press release, 15 Oct 2026) would be a 650–770-year value at the Bosphorus cells in the model. Part of that gap is expected, because the wettest of dozens of gauges is rarer than a single point; part suggests the tail on the Bosphorus is still too light. ERA5's error depends on the storm type: long, organised systems (2026) are resolved much better than stationary convective cells (2009).

### Finding 2: storms are smaller than the v0.2 footprint assumed

The 2009 storm in the MGM Istanbul radar has a spatial e-folding distance of about **22 km** (`scripts/radar_2009_footprint.py`). Daily rainfall at the dam gauges decorrelates over about **51 km**, and their annual maxima over about **34 km**. v0.3 uses **40 km** (v0.2: 60 km) and tests 20–60 km.

### Finding 3: the ERA5 correction, the portfolio and drainage drive the uncertainty

| Assumption varied (reference run) | 1-in-200 loss (EUR m) |
|---|---|
| ERA5 correction P5 / P95 (×0.82 / ×1.22) | 13.5 / 35.1 |
| Portfolio realisation, 6 draws | 21.9–41.2 |
| Drainage capacity +20 % / −20 % | 17.4 / 27.0 |
| Depth coefficient −20 % / +20 % | 17.1 / 26.8 |
| Correlation length 20 / 60 km | 17.9 / 24.0 |
| Hazard sampling, 4 seeds | 20.9–22.5 |

In the 40-run ensemble, the ERA5 correction (rank correlation 0.71), the drainage threshold (−0.41) and the footprint size (0.40) explain most of the spread of the 1-in-200 loss. The ERA5 band (×0.82–1.22) resamples whole years, because the seven dams see the same storms; the first v0.3 release resampled dam-years independently and used ×0.89–1.13 (`scripts/bias_matched_period.py`, `outputs/tables/bias_zonal_factors.csv`).

![Uncertainty](outputs/figures/07_uncertainty_tornado.png)

### Finding 4: OpenStreetMap misses about two thirds of the buildings in the Ayamama basin

Inside the Ayamama validation box, OSM holds 32,584 buildings and Microsoft's Global ML Building Footprints (ODbL) 93,768. v0.3 adds the 68,159 footprints that do not overlap OSM (`scripts/gapfill_buildings_ms.py`). Before the gap fill, three of the five 2009 survey locations had **no buildings within 1 km** in the model.

### Finding 5: the 2009 replay gets the size and the downstream trend, not the local detail

The building-level module now covers 145,978 buildings. The replay gives an Ayamama main-channel stage of 1.89 m. Point by point, at four 2009 survey locations (Gülbaz et al., 2019), the median modelled depth of flooded buildings within 1 km is 0.89, 0.38, 1.25 and 1.46 m against published 0.85, 0.87, 1.58 and 2.19 m: **MAE 0.40 m, bias −0.38 m**. The published depths are themselves calculated with a hydraulic model according to the paper's abstract. This is a calibration fit, not an independent validation, and with four points it is weak evidence: a constant depth equal to their mean gives 0.51 m. The model reproduces the downstream increase but not the 13.75 m backwater at the Çobançeşme culvert, which needs hydraulic modelling. The modelled event loss, **EUR 551 m** at today's replacement cost, is well above the USD 70–175 m reported in 2009 (nominal comparison of EUR today with USD of 2009, neither currency nor price level converted); the gap points to the valuation assumptions and is discussed in the paper.

| | |
|---|---|
| ![2009 rainfall](outputs/building_level/bl_01_rainfall_2009.png) | ![2009 depths](outputs/building_level/bl_02_depths_2009_ayamama.png) |
| ![Validation](outputs/building_level/bl_03_validation_2009.png) | ![Building EP curve](outputs/building_level/bl_04_ep_curve.png) |

### Machine learning (v0.5, experimental)

A first ML component corrects ERA5 daily rainfall with gradient-boosted trees trained on the ERA5 field around seven IBB dam gauges, followed by quantile mapping (`scripts/ml_bias_correction.py`). Tested on gauges it never saw (leave-one-dam-out), it is unbiased for annual maxima and slightly better than the fixed zonal factors overall (MAE 22.8 vs 23.4 mm), with large gains at four dams and a clear failure at Terkos. A probabilistic test (`scripts/ml_distributional.py`, v0.9.0) scores full predictive distributions with the CRPS: a log-normal EMOS-type regression and boosted quantile regression beat one gauge factor by about 13 % (not significant with seven gauges), and an area-of-applicability check flags Terkos, where every method fails, in advance. Two benchmarks were added in v0.10 (in progress): an empirical quantile-mapping baseline (the single-period form of QDM) does slightly worse than one gauge factor, the distributional methods beat it by about 16 % (at the edge of significance), and a quantile reliability diagram shows all methods close to calibrated, so the gain comes from sharper distributions. On 594 declustered heavy-rain days (`scripts/ml_distributional_pot.py`) with leakage-proof validation (one dam and one year left out at a time, `CV=dam-year`), boosted quantile regression beats a climatological reference by 11 % in CRPS (90 % interval 3–19 %) and EMOS by 8 % (1–14 %); neither shows a significant gain for rain of 40 mm and more, and quantile mapping loses. Plain leave-one-dam-out roughly doubled the boosted model's skill through same-day information from neighbouring dams. The full leakage-proof benchmark (`scripts/ml_benchmark.py`; ten methods including the model's zonal factor, isotonic distributional regression and a censored shifted gamma EMOS; dam × year bootstrap; two-way cluster-robust and Diebold–Mariano tests with Holm and Benjamini–Hochberg adjustment; area of applicability; gauge quality control in `scripts/gauge_qc.py`) shows that on heavy-rain days a parametric EMOS regression on ERA5 predictors gains over a gauge climatology (censored normal +12.1 %, 95 % interval 4.3–19.6 %, p = 0.007 unadjusted, exploratory; censored shifted gamma +16.2 %, 5.5–26.0 %), with gains up to about 30 mm; quantile boosting, the forest and isotonic regression are not significant after adjustment, and plain leave-one-dam-out validation nearly triples the boosted model's apparent skill. No method shows a significant gain for rain of 40 mm and more or for annual maxima. Neither one gauge factor nor the model's zonal factor beats climatology, and quantile mapping is worse. ERA5 had less than 10 mm on 27 % of gauge days with 40 mm or more. Seven gauges are too few for a reliable spatial model, so the zonal factors stay in use; the roadmap is more stations, then ML emulators of the flood-depth and WRF steps.

![ML bias correction](outputs/figures/ml_bias_correction.png)

### Point versus grid-cell rainfall (v0.7)

A gauge measures a point; ERA5 averages a cell of about 588 km², so part of the gauge/ERA5 gap is scale, not error. Areal reduction factors (ARF) from the UK Flood Studies Report formula and, independently, from the 1 km WRF fields of six Istanbul storms agree for daily rainfall (0.908 and 0.906): the scale effect is a factor of **1.10**, so of the daily factor of 1.69 (European side) about 1.53 is ERA5's own error. For one-hour rainfall the scale effect alone is **1.5–1.7**, so a daily factor must not be applied to hourly intensities (`scripts/areal_reduction.py`; robustness checks in `scripts/areal_reduction_checks.py`). The building module now reduces catchment rainfall by the daily ARF of each river system (Ayamama 0.949), which lowers its AAL from EUR 108.6 m to 91.6 m and its 1-in-200 loss from EUR 1,538 m to 1,420 m; the portfolio model, evaluated at points, is unchanged. See Section 5.8 of the paper.

![Areal reduction factors](outputs/figures/areal_reduction.png)

### Regional reanalysis: CERRA-Land and a CERRA-driven WRF run (v0.8.0)

CERRA-Land (Copernicus, 5.5 km) corrects its daily precipitation with gauges. Against the seven dam gauges (2011–2023) the gauge/reanalysis factor falls from 1.41 (ERA5) to **1.08 on the Asian side** (90 % CI 0.94–1.22, consistent with no bias) but only from 1.69 to **1.53 on the European side** (1.31–1.81). CERRA-Land separates reported flood days best (ROC AUC 0.86, gauges 0.82, ERA5 0.81) and exceeds 40 mm on 26 % of them (gauges 29 %, ERA5 6 %), but its rainfall field is smoother than real rain (24 h ARF at 0.25° 0.97 against 0.91) and it still misses the 2009 convective core (`scripts/download_cerra_land.py`, `scripts/cerra_land_vs_dams.py`).

A WRF run of 2009 driven by CERRA above the surface (`BC=cerra bash wrf/02_run_case.sh ist2009r`) is the wettest ensemble member (237 mm/day) and gives the highest value near Olimpiyat (34.6 mm within 10 km; seven ERA5 members 17.9–31.1; observed 175.2), but it places the core over the Sea of Marmara. A finer driving state does not fix the location error; the next step is data assimilation. See Section 5.9 of the paper and [`wrf/README.md`](wrf/README.md).

| | |
|---|---|
| ![CERRA-Land vs dam gauges](outputs/figures/cerra_land_vs_dams.png) | ![2009 ensemble with the CERRA member](outputs/wrf/ensemble/ens_2009_members.png) |

### Storm location as a random variable: stochastic storm transposition (v0.9)

Convection-permitting WRF reproduces the intensity of Istanbul's convective storms but not where they fall (no 2009 ensemble member puts more than 44 mm on the portfolio; about 240 mm fell at Çatalca). Stochastic storm transposition (SST; Wright et al. 2013, 2017) treats the location as random instead: real storms from a long catalogue are moved across a region in which the rainfall climate is the same up to a scale factor.

* **Region:** a SLAM homogeneity test (FitzGerald et al. 2026) on CERRA-Land annual maxima, with a shape-only variant (L-CV, L-skewness, L-kurtosis) so that storms can be moved and rescaled (`scripts/slam_istanbul.py`).
* **Catalogue:** the 410 largest non-overlapping storms of 1985–2025 (10 a year on average; `scripts/cerra_storm_catalog.py`). In the hybrid catalogue the days with a WRF 1 km run (2009 with eight members, 2011, 2015, 2016, 2017) take the WRF field (`scripts/wrf_hybrid_catalog.py`).
* **Rescaling:** storms are scaled by the ratio of the rainfall climatology at the target and the source (index ratio, capped 0.5–2). Inside Istanbul the climatology follows distance to the Black Sea, not elevation (`scripts/orography_check.py`; gradient-boosting map, block CV R² 0.90, `scripts/stochastic_rescaling.py`).
* **Gauge correction:** CERRA-Land is lower than the dam gauges on the European side; the correction is applied as a fixed factor or as a magnitude-dependent factor held within the observed range. WRF parts are not corrected.

At the seven dam gauges SST reproduces each cell's own 41-year record (ratio 0.87–0.98 for 2–20-year events; `scripts/sst_frequency.py`). Portfolio losses, 50,000 years (`scripts/sst_losses.py`, EUR m, largest event of the year):

| Hazard | AAL | 1-in-100 | 1-in-200 | TVaR 99.5 % |
|---|---|---|---|---|
| Current model (ERA5 GEV, copula 40 km) | 1.19 | 16.7 | 21.9 | 39.8 |
| Current model, copula 66 km | 1.19 | 18.6 | 24.5 | 46.1 |
| SST, CERRA only, fixed gauge factor | 1.85 | 19.4 | 22.7 | 25.7 |
| SST hybrid, fixed gauge factor | 1.85 | 20.2 | 23.7 | 30.9 |
| SST hybrid, magnitude-dependent factor | 3.52 | 30.1 | 34.3 | 39.9 |
| SST hybrid, no gauge correction | 0.39 | 7.0 | 9.2 | 20.3 |

The two hazard structures agree on the 1-in-200 loss within sampling uncertainty (SST EUR 24.0 m, 5–95 % 19.7–26.4 m from resampling catalogue years; `scripts/sst_uncertainty_season.py`). They are not independent: both are scaled to the same dam gauges, so the agreement shows that the result does not depend on how storms are placed, not that the scaling is right. The hybrid catalogue is a sensitivity test, not a better estimate. Warm- and cold-season storms give similar 1-in-200 losses on their own; convective storms shape the extreme tail. The gauge/CERRA ratio grows with event size beyond sampling noise, but this is the point-versus-cell scale effect, not CERRA missing large storms (`scripts/gauge_ratio_null_test.py`). SST gives a higher average annual loss because several damaging storms can occur in one year; the current model has the heavier tail because SST is bounded by the largest storm in the catalogue. The gauge correction moves the 1-in-200 loss by a factor of about four, far more than the choice of method or correlation length. The October 2026 storm (WRF, in place) gives EUR 12.7 m, about a 1-in-30-year loss on the hybrid curve.

| | |
|---|---|
| ![SLAM homogeneous regions](outputs/figures/slam_istanbul.png) | ![SST losses](outputs/figures/sst_losses.png) |

### Surface water: can news reports map drainage capacity? (v0.9; negative result)

The review's second point was to let the surface, not the storm, carry the local signal. Open surface data (ESA WorldCover, GHSL, Copernicus DEM) were summarised for 248 CERRA-Land cells (`scripts/surface_features.py`), and 2,419 localised news reports of floods (Groundsource, 2001–2025) were used to estimate, cell by cell, the daily rain above which reports rise, with a model whose baseline absorbs how often a place is reported at all (`scripts/surface_water_ml.py`). No threshold can be identified: report rates rise smoothly from 0.5 mm (about 50 times the dry-day rate above 40 mm), 17 % of report days are dry across the city, and surface features do not predict the differences between cells (spatial-block CV R² about 0). Built-up area and population are nearly the same map at 5.5 km, so reporting bias cannot be separated from imperviousness. A repeat with half-hourly satellite rainfall (GPM IMERG, 2001–2023; `scripts/download_imerg.py`, `scripts/surface_water_imerg.py`) does no better, and a power test shows that with about 25 report days per cell the method could not map thresholds even if they existed (`scripts/surface_water_power_test.py`): the largest 1 h or 30 min rain separates reported flood days less well than the CERRA-Land daily total (ROC AUC 0.76 and 0.75 against 0.78), and no threshold appears. The model therefore keeps its fixed drainage capacity; street-scale hourly rainfall (AKOM gauges, radar), cause-coded complaints or observed flood extent are needed.

### Validation against reported floods (v0.6, experimental)

Google's open Groundsource dataset (CC BY 4.0) holds flood reports extracted from news articles; 2,772 fall in Istanbul in 2009–2024 (`scripts/groundsource_validation.py`). ERA5 ranks flood days as well as the dam gauges (ROC AUC 0.81 on days with three or more reports) but under-states their rainfall: it exceeded 40 mm on 6 % of these flood days in 2011–2024, the gauges on 29 %. By district, reported floods concentrate in the dense centre (Fatih, Beyoğlu, Şişli), where the model's HAND flood zones see almost no risk (`scripts/groundsource_districts.py`, Spearman 0.01 against the model's district AAL): the model captures stream-corridor flooding but not surface-water flooding when drainage is overwhelmed. See Section 5.7 of the paper.

![Validation against reported floods](outputs/figures/groundsource_validation.png)

## Validation status

The model is fit for **portfolio steering and scenario analysis**. It is not yet fit for pricing individual risks or for an internal-model capital figure.

| Component | Status | Evidence |
|---|---|---|
| Rainfall frequency | Partly validated | Matched-period gauges, 7 sites in 6 cells, 2011–2023 |
| ERA5 on single events | Tested, weak | MGM hourly 2009: ratios 0.1–6.3; core misplaced |
| Spatial dependence | Partly validated | Radar 2009 (22 km), gauges (34–51 km) |
| 2009 rainfall footprint (building-level replay) | Observed input, interpolated | 18 station totals; inverse-distance weighting smooths the storm core. The portfolio scenario uses a stylised field instead |
| Rainfall → depth | Calibrated on 2009 only | Point-wise MAE 0.40 m at 4 sites; depth check for Oct 2026 needs AKOM and Sentinel-1 data |
| Hazard on an independent event | Tested | Oct 2026: ERA5 within 1.4–3.3× of reported totals; model return periods 20–115 yr (ERA5 field) |
| Depth → damage | Not validated for Turkey | JRC Europe curves |
| Exposure | Illustrative portfolio; OSM gaps filled in the Ayamama basin only | Microsoft footprints |

## Data and licences

| Data | Used for | Licence / terms | In this repo |
|---|---|---|---|
| ERA5 hourly precipitation (Copernicus C3S, via CDS) | Hazard | Copernicus licence; contains modified Copernicus Climate Change Service information | Yes (`data/hazard/era5_raw`) |
| Copernicus GLO-30 DEM | HAND flood-zone index | Copernicus DEM licence | Yes (`data/raw/rasters_COP30.tar.gz`) |
| OpenStreetMap buildings and waterways | Exposure, streams | ODbL, © OpenStreetMap contributors | Yes |
| Microsoft Global ML Building Footprints (release 2026-02-03) | OSM gap fill, Ayamama basin | ODbL | Yes (`data/raw/ayamama_buildings_ms_gapfill.geojson`) |
| IBB daily dam rainfall 2011–2024; AKOM AWOS station list | ERA5 bias, footprint size | IBB Open Data Licence (data.ibb.gov.tr) | Yes (`data/ibb/`) |
| MGM hourly gauges and Istanbul radar, September 2009 | Event check, storm footprint | MGM data supplied for research; **not redistributed** | No (derived tables only) |
| JRC global depth–damage functions (Huizinga et al., 2017) | Vulnerability | JRC technical report | Values in code |
| Station values from publications (MGM records, 2009 totals) | Bias check, 2009 replay | Cited publications | Yes |
| OSM Nominatim geocoding | 2009 survey locations | ODbL | Coordinates in code |
| Groundsource flood reports (Google Research, Zenodo doi:10.5281/zenodo.18647054) | Validation, surface-water test | CC BY 4.0 | No (151 MB; derived tables only) |
| geoBoundaries Türkiye ADM2 | District outlines | CC BY 4.0 | Yes (`data/raw/istanbul_districts_geoboundaries.geojson`) |
| CERRA-Land daily precipitation, 1985–2025 (Copernicus C3S) | Storm catalogue, SST, gauge comparison (v0.8–0.9) | Copernicus licence | Annual maxima yes; 205 MB grid no (`scripts/download_cerra_land.py --wide`) |
| GPM IMERG Final half-hourly, 0.1° (NASA GES DISC, via NOAA AOML ERDDAP) | Surface-water test with sub-daily rain (v0.9) | NASA open data | No (`scripts/download_imerg.py`, no account) |
| ESA WorldCover 2021 v200 (doi:10.5281/zenodo.7254221) | Land cover, surface water (v0.9) | CC BY 4.0 | No (`scripts/download_surface_data.py`); per-cell table yes |
| JRC GHSL built-up surface and population 2020 (R2023A) | Built-up share, population (v0.9) | CC BY 4.0 | No (`scripts/download_surface_data.py`); per-cell table yes |
| Copernicus DEM GLO-30 tiles east of 29.3E (AWS open data) | Slope, depressions (v0.9) | Copernicus DEM licence | No (`scripts/download_surface_data.py`) |

Files too large for GitHub (over 100 MB) or kept by their providers are downloaded again by the scripts named above; `data/README.md` lists every file with its source, licence, size and script. Only derived tables are committed.

---

## Model architecture

```mermaid
flowchart LR
  A[ERA5 hourly precipitation<br/>1950-2025] --> B[Annual-max daily rainfall<br/>32 cells, gauge-based zonal factors<br/>x1.69 Europe / x1.41 Asia]
  B --> C[GEV, L-moments<br/>regional shape k = -0.142]
  C --> D[50,000-year event set<br/>Gaussian copula 40 km, 400 mm cap]
  D --> E[Rainfall -> depth<br/>drainage threshold / HAND]
  X[Exposure<br/>OED portfolio or OSM buildings] --> E
  E --> F[JRC depth-damage<br/>+ Beta uncertainty]
  F --> G[Deductible / limit]
  G --> H[EP curve, AAL, VaR, TVaR<br/>co-TVaR, climate, sensitivity]
  D -.-> O[Oasis LMF files]
  F -.-> K[CLIMADA bridge]
```

| Module | File | Method |
|---|---|---|
| Hazard | `src/hazard.py`, `src/gev.py` | Annual maxima → GEV per cell (L-moments, regional shape) → Gaussian-copula event set → cap and climate scaling |
| Exposure | `src/exposure.py` | 39 districts → 1,505 OED locations (illustrative) |
| Vulnerability | `src/vulnerability.py` | Rainfall–depth transfer; JRC European depth-damage curves; Beta secondary uncertainty |
| Financial and metrics | `src/financial.py` | Deductible and limit; EP, AAL, VaR, TVaR, co-TVaR |
| Building level | `src/building_level.py`, `run_building_level.py` | OSM valuation, HAND flood zones, 2009 replay |
| Oasis export | `src/oasis_export.py` | Footprint, vulnerability, bins, keys (first 10,000 years) |
| CLIMADA bridge | `scripts/climada_bridge.py` | Same event set and impact functions in CLIMADA |

## Quick start

```bash
pip install -r requirements.txt
# or, for the exact tested versions: pip install -r requirements-lock.txt
python run_model.py                       # portfolio model, ~10 s
python run_building_level.py              # building-level model + 2009 replay (calibration event), ~20 s
python scripts/era5_bias_check.py         # ERA5 vs stations (Figure 1)
python scripts/bias_matched_period.py     # v0.3 ERA5 factors from IBB dam gauges
python scripts/ml_bias_correction.py      # v0.5 experimental: ML (boosted trees + quantile mapping) ERA5 correction, leave-one-dam-out
python scripts/ml_distributional.py       # v0.9.0/v0.10: probabilistic corrections scored with the CRPS, QDM baseline, reliability, area of applicability
python scripts/ml_distributional_pot.py   # v0.10: the same on 594 heavy-rain days, threshold-weighted CRPS (writes outputs/tables/dam_daily_era5.csv)
CV=dam-year python scripts/ml_distributional_pot.py   # leakage-proof validation (about 13 min on 2 cores)
python scripts/ml_benchmark.py            # v0.10: full leakage-proof benchmark, three samples (about 10 min on 2 cores)
python scripts/arf_uncertainty.py         # v0.10: bootstrap interval of the WRF-based ARF
python scripts/groundsource_validation.py # v0.6 experimental: rainfall vs news-derived flood reports (needs data/external/groundsource, see data/README.md)
python scripts/groundsource_districts.py  # v0.6 experimental: reported floods by district vs the model's district AAL
python scripts/areal_reduction.py         # v0.7: point vs grid-cell rainfall, ARF from FEH and 1 km WRF (needs wrf/cases/*/wrf/rain10min_d03_*.nc)
python scripts/areal_reduction_checks.py  # v0.7: robustness of the ARF (threshold, spin-up, leave-one-storm-out, ensemble)
python run_building_level.py --arf wrf    # v0.7 sensitivity: catchment ARF from WRF instead of FEH (or --arf none)
python scripts/era5_event_check.py        # ERA5 on event days, stations per ERA5 cell
python scripts/scenario_2009_check.py     # stylised 2009 scenario vs the 2009 station totals, depth baseline (~25 s)
python scripts/loss_by_rainfall_input.py  # losses by rainfall input side by side (collects existing outputs, seconds)
python scripts/pxr_comparison.py          # ERA5 and dam gauges against the published ERA5 IDF product PXR-4 (downloads 183 MB once)
python scripts/sensitivity_uncertainty.py # one-at-a-time sensitivity runs
python scripts/epistemic_uncertainty.py   # 40-run uncertainty ensemble (~3 min)
python scripts/plot_uncertainty.py        # tornado chart
```

Scripts that need MGM data not included in the repo: `scripts/era5_vs_mgm_2009.py` (hourly gauges) and `scripts/radar_2009_footprint.py` (radar).

All assumptions are in `config.json`.

### Re-download ERA5 (optional)

The processed annual maxima (`data/hazard/era5_annual_max.csv`) and the raw hourly files (`data/hazard/era5_raw/`) are included. To rebuild them, create a free Copernicus CDS account and accept the ERA5 licence. Then run:

```bash
pip install cdsapi xarray netCDF4 dask
python scripts/download_era5.py --start 1950 --end 2025   # Windows: scripts\era5_windows.bat
python scripts/process_era5.py
```

## Repository layout

```
├── run_model.py / run_building_level.py   entry points
├── config.json                            all assumptions
├── src/                                   hazard, exposure, vulnerability, financial, building level, plots, Oasis export
├── scripts/                               ERA5 download and processing, bias check, sensitivity, CLIMADA bridge
├── data/hazard/                           ERA5 raw (NetCDF) and annual maxima, 2009 station totals, MGM records
├── data/raw/                              OSM buildings and waterways, Copernicus DEM (inputs to the building module)
├── data/exposure/                         illustrative portfolio (OED) and processed building table
├── oasis/                                 Oasis LMF model files and keys
├── outputs/                               tables and figures
└── docs/                                  paper (md, pdf), model card
```

Data sources and licences are listed in [`data/README.md`](data/README.md).

## Limitations and roadmap

* Rainfall–depth proxy instead of hydraulic routing; daily rather than hourly rainfall.
* ERA5 factors come from 7 dam gauges over 13 years; the upper quantiles (ratio about 1.8) suggest the station-scale tail is heavier than the factor-scaled ERA5 tail.
* The main model keeps one dominant event per year; the SST version (v0.9) has several storms a year but is bounded by the largest storm in its 41-year catalogue.
* The climate scaling (7 %/°C) is a stress test, not a projection.
* Damage curves are not calibrated to Turkish claims; the portfolio is illustrative; the OSM gap fill covers the Ayamama basin only.

Next steps:

- [x] October 2026 event: ERA5 hazard check (done in v0.3)
- [ ] October 2026 event: AKOM hourly gauges and Sentinel-1 flood extent for a depth check
- [ ] Quantile mapping by season and duration with full MGM and AKOM hourly series; IDF curves for 1–24 h
- [ ] Projections from EURO-CORDEX and MGM, matched to SSP and period
- [x] Areal reduction factor for catchment rainfall (v0.7)
- [ ] Istanbul areal reduction factors from AKOM gauges or radar; hourly ARF for an hourly hazard
- [ ] Catchment-level rainfall–stage calibration with WRF-Hydro or a 2D hydraulic model
- [ ] Hourly intensity in the hazard
- [x] Storm location as a random variable: stochastic storm transposition with a hybrid CERRA-Land/WRF catalogue (v0.9)
- [ ] SST hazard in the main model and the simulator's loss engine; storm-type split (convective vs organised)
- [x] Surface-water drainage map from news reports and open surface data: not identifiable with daily 5.5 km rainfall (v0.9)
- [x] Half-hourly satellite rainfall (IMERG) in the surface-water test: no gain over daily totals (v0.9)
- [ ] Street-scale hourly rainfall (AKOM gauges or radar) for the surface-water module
- [ ] Oasis LMF run and CLIMADA cross-check
- [ ] Heatwave module

## Key references

Full list in the paper.

* Hersbach, H. et al. (2020). The ERA5 global reanalysis. *QJRMS* 146, 1999–2049. doi:10.1002/qj.3803
* Hosking, J.R.M., Wallis, J.R. (1997). *Regional Frequency Analysis.* Cambridge University Press. doi:10.1017/CBO9780511529443
* Huizinga, J., de Moel, H., Szewczyk, W. (2017). *Global flood depth-damage functions.* JRC, EUR 28552 EN. doi:10.2760/16510
* Gülbaz, S. et al. (2019). Flood modeling of Ayamama River watershed in Istanbul, Turkey. *J. Hydrol. Eng.* 24(1). doi:10.1061/(ASCE)HE.1943-5584.0001730
* Yucel, I. (2015). Assessment of a flash flood event using different precipitation datasets. *Natural Hazards* 79, 1889–1911. doi:10.1007/s11069-015-1938-9
* Nobre, A.D. et al. (2011). Height Above the Nearest Drainage. *J. Hydrol.* 404, 13–29. doi:10.1016/j.jhydrol.2011.03.051
* Wright, D.B., Smith, J.A., Villarini, G., Baeck, M.L. (2013). Estimating the frequency of extreme rainfall using weather radar and stochastic storm transposition. *J. Hydrol.* 488, 150–165. doi:10.1016/j.jhydrol.2013.03.003
* Wright, D.B., Mantilla, R., Peters-Lidard, C.D. (2017). A remote sensing-based tool for assessing rainfall-driven hazards (RainyDay). *Environ. Model. Softw.* 90, 34–54. doi:10.1016/j.envsoft.2016.12.006
* Wright, D.B., Holman, K.D. (2019). Rescaling transposed extreme rainfall within a heterogeneous region. *J. Hydrol. Eng.* 24(6). doi:10.1061/(ASCE)HE.1943-5584.0001781
* Zhou, Z., Smith, J.A., Wright, D.B., Baeck, M.L., Yang, L., Liu, S. (2019). Storm catalog-based analysis of rainfall heterogeneity and frequency in a complex terrain. *Water Resour. Res.* 55, 1871–1889. doi:10.1029/2018WR023567
* FitzGerald, B., Wright, D., Yan, L., Dietrich, A.H., Sebastian, A. (2026). An L-moments-based hypothesis test to identify homogeneous storm transposition regions. *J. Hydrol.* 675, 135617. doi:10.1016/j.jhydrol.2026.135617
* Aznar-Siguan, G., Bresch, D.N. (2019). CLIMADA v1. *GMD* 12, 3085–3097. doi:10.5194/gmd-12-3085-2019
* İBB (2026). Statement of 15 October 2026 with AKOM Meteoroloji station totals for 13–15 October; full text reproduced by [ForInvest](https://www.foreks.com/haber/detay/6ad0b9d0390e6a39236ff436/FRKS/tr/ibb-istanbul-da-son-84-yilin-en-yuksek-yagis-rekoruna-ulasildi-15-10-26/) and [Evrensel/ANKA](https://www.evrensel.net/haber/6005085/son-84-yilin-en-yuksek-seviyesi-istanbula-aylik-toplam-yagisin-4-kati-bir-gunde-dustu).
* İstanbul Valiliği (2026). Statement of 14 October 2026 (2,518 emergency calls, 1,277 flooding reports), [Anadolu Ajansı wire](https://www.foreks.com/haber/detay/6acfc24524008d7d43743184/AA/tr/istanbul-da-saganak-nedeniyle-2-bin-518-ihbar-yapildi-14-10-26/).
* MGM (2026). İstanbul'da Afet Koordinasyon Toplantısı Düzenlendi, press release, 15 October 2026. [https://www.mgm.gov.tr/FILES/Haberler/2026/15-10-afet.pdf](https://www.mgm.gov.tr/FILES/Haberler/2026/15-10-afet.pdf); October 2026 areal precipitation report: [https://mgm.gov.tr/veridegerlendirme/yagis-raporu.aspx?b=a](https://mgm.gov.tr/veridegerlendirme/yagis-raporu.aspx?b=a)
* EIOPA (2022). Application guidance on running climate change materiality assessment and using climate change scenarios in the ORSA.

## Licence and attribution

Code: MIT. Building footprints and waterways © OpenStreetMap contributors, ODbL. The project contains modified Copernicus Climate Change Service information (ERA5) and modified Copernicus DEM data. Station rainfall values are taken from the publications cited.

---

© 2026 cyamanlar · [github.com/cyamanlar](https://github.com/cyamanlar) · MIT License · istanbul-flood-cat-model v0.10.4
