# Probabilistic Pluvial Flood Catastrophe Model for Istanbul

Working paper · January 2027 · Version 0.10.4 (1 January 2027: literature (Sampson et al. 2014, Green et al. 2026, Courty et al. 2019), PXR-4 check, losses by rainfall input, Section 5.6 cleaned; version 0.10.3 on 26 December 2026: ARF definition, WRF details and the 1 km WRF rain fields archived on Zenodo; version 0.10.2 on 26 December 2026: year-cluster wild bootstrap and fixed-day ARF; version 0.10.1 on 25 December 2026: few-cluster tests, selection check and scale/error uncertainty, Section 5.6; version 0.10.0 on 25 December 2026: benchmark of rainfall corrections with one gauge and one year held out; version 0.9.0 on 20 December 2026; first revised as version 0.3 on 22 November 2026; Section 5.6 on machine learning added 2 December 2026; Section 5.7 on validation against reported floods added 4 December 2026; Section 5.8 on point and areal rainfall added 5 December 2026; Section 5.9 on the CERRA regional reanalysis added 11 December 2026 (v0.8.0); Section 5.10 on stochastic storm transposition added 14 December 2026 and Section 5.11 on surface water 15 and 19 December 2026; internal review revisions 19–20 December 2026 (v0.9.0); Sections 3–7 brought up to date and uncertainty band widened after an independent audit, 5 December 2026) · Open code and data (MIT licence)

*Subtitle:* ERA5 hazard, building-level exposure and a replay of the September 2009 flash flood

## Abstract

This paper builds an open, end-to-end probabilistic catastrophe model for pluvial and flash flood in Istanbul and appraises it as a model-validation reviewer would. Its outputs are those an insurer uses: the exceedance probability (EP) curve, the average annual loss (AAL) and the 1-in-200-year loss that Solvency II uses for capital. The hazard is ERA5 annual-maximum daily rainfall for 1950–2025 (76 years, 32 grid cells at 0.25°), fitted with a generalised extreme value (GEV) distribution with a regional shape parameter, and turned into a 50,000-year stochastic event set with spatial correlation. Exposure is an illustrative EUR 5 bn property portfolio across 39 districts and, at building level, 145,978 buildings in western Istanbul (OpenStreetMap with Microsoft footprints filling its gaps). Flood zones come from a height-above-nearest-drainage (HAND) index on the 30 m Copernicus DEM, and damage from the JRC European depth-damage functions.

ERA5 misplaces Istanbul's convective storms: on 8–9 September 2009 the gauge/ERA5 ratio over the same 48 hours ranged from 1.5 to 6.3 on the European side and fell below 1 on the Asian side. Against 2,772 news-derived flood reports for 2009–2024 (Google's Groundsource dataset), ERA5 ranks flood days as well as the dam gauges do, but on days with three or more reports in 2011–2024 it exceeded 40 mm on only 6 % of them, against 29 % for the gauges. Part of any gauge/ERA5 gap is not an error: a gauge measures a point, ERA5 the mean of a 588 km² cell. A gauge-corrected 5.5 km reanalysis (CERRA-Land) removes the bias on the Asian side (factor 1.08) but not on the European side (1.53). CERRA-Land's daily precipitation analysis (MESCAN) assimilates in-situ gauge observations; whether any of the municipal dam gauges are among them is not documented, so the comparison is not fully independent. Areal reduction factors from the UK Flood Studies Report and, independently, from 1 km WRF simulations of six Istanbul storms agree that this scale effect accounts for a factor of 1.10 in daily rainfall but 1.5–1.7 in hourly rainfall. Its long-run bias is smaller: over 2011–2023 the mean annual maximum daily rainfall at independent IBB dam gauges is 1.69 times ERA5 on the European side (90 % CI 1.43–1.99, resampling whole years) and 1.41 times on the Asian side (1.11–1.78). With these zonal factors, a 40 km correlation length taken from radar and gauges, and a 40-run ensemble over all uncertain inputs, the illustrative portfolio has a central AAL of EUR 1.8 m (90 % range 0.7–4.2 m) and a central 1-in-200 loss of EUR 34 m (21–54 m); the Monte Carlo error of 50,000 years is only ±0.8 m. Under the model's 7 %/°C assumption, +2.5 °C raises the AAL by 119 % and the 1-in-200 loss by 49 %; doubling the values in flood-prone zones raises the 1-in-200 loss more than that. Treating the storm location as a random variable, by stochastic storm transposition of a 41-year CERRA-Land storm catalogue with 1 km WRF structure for five events, gives a 1-in-200 loss of EUR 24.0 m (5–95 % 19.7–26.4 m from resampling the catalogue years) against 21.9–24.5 m in the main model; both are scaled to the same dam gauges, so the agreement shows that the result does not hinge on how storms are placed, not that the scaling is right. The gauge correction moves that loss by a factor of about four. All loss figures refer to an illustrative portfolio with a terrain-based depth proxy and are not validated against observed losses: they are sensitivities, not a risk estimate for any real portfolio.

The drainage threshold, the ERA5 correction and the storm footprint dominate the uncertainty, followed by which locations lie in flood-prone zones. At building level, filling OpenStreetMap gaps with Microsoft footprints doubles the buildings in the Ayamama basin; the 2009 replay, the event the depths were calibrated to, then fits four published depths with a mean absolute error of 0.40 m (0.51 m for a constant depth) and cannot represent culvert blockage. The model is a research prototype and scenario tool, not a pricing tool. The paper closes with a validation scorecard and prioritised recommendations; the v0.3 revision note below lists what changed after expert review.

**Keywords:** catastrophe modelling; flash flood; ERA5; bias correction; GEV; HAND; Solvency II; Istanbul; Ayamama

## Revision note – v0.3 (22 November 2026)

This version responds to an expert review of v0.2. The method is unchanged in structure; four inputs were re-estimated with official open data, and the results are now reported with their uncertainty. Where Sections 5–7 quote v0.2 numbers, the values below supersede them. The full list of changes is in `CHANGELOG.md`.

**What changed and why**

| Item | v0.2 | v0.3 | Evidence |
|---|---|---|---|
| ERA5 → station-scale factor | 1.8 everywhere | 1.69 European side, 1.41 Asian side, 1.55 Bosphorus column; P5–P95 ×0.82–1.22 (whole years resampled; ×0.89–1.13 in the first v0.3 release, which resampled dam-years independently) | IBB dam gauges vs ERA5, same years 2011–2023, 7 gauges in 6 cells, 91 station-years |
| Basis of the v0.2 factor | 5 MGM all-time records; 2009 comparison | — | The 5 records sit in only 3 ERA5 cells; the 2009 comparison used the ERA5 annual maximum (31 Oct and 12 Sep 2009), not the event days |
| Spatial correlation length | 60 km | 40 km (tested 20–60 km) | MGM radar, 2009 storm: e-folding about 22 km; dam gauges: daily 51 km, annual maxima 34 km |
| Building exposure, Ayamama basin | 77,819 OSM buildings | + 68,159 Microsoft footprints with no OSM overlap | OSM held about one third of the buildings in the basin |
| 2009 validation | One stage and one depth against 5 points | Point by point; channel stage and building depth separated; 2009 labelled the calibration event | Gülbaz et al. (2019) locations geocoded with OSM Nominatim |
| Uncertainty | One-at-a-time sensitivity | 40-run ensemble of all uncertain inputs, reported separately from Monte Carlo error | `scripts/epistemic_uncertainty.py` |

**ERA5 on single storms.** Against MGM hourly gauges on 8–9 September 2009, the gauge/ERA5 ratio over the same 48 hours is 1.5–6.3 on the European side and below 1 on the Asian side (Şile 0.47, Gebze 0.09). On the AKOM gauges the event-day ratio reaches 9.8 at Olimpiyat. ERA5 places the convective core in the wrong place. This matters for event replays and for the spatial structure of the event set, but the frequency model needs the long-run ratio of distributions, which is much smaller (1.4–1.7).

**Results (illustrative EUR 5 bn portfolio, gross of a 1 % deductible)**

| Metric | Central (P50) | 90 % range | Reference run | Monte Carlo error (±, 90 %) | v0.2 |
|---|---:|---:|---:|---:|---:|
| AAL (EUR m) | 1.8 | 0.7–4.2 | 1.19 | 0.03 | 2.08 |
| 1-in-200 loss (EUR m) | 34 | 21–54 | 21.9 | 0.8 | 32.2 |
| TVaR 99.5 % (EUR m) | 59 | 34–81 | 39.8 | 3.4 | 63.7 |

The model uncertainty is about 40 times the sampling error of 50,000 years. In the ensemble, the ERA5 factor (rank correlation with the 1-in-200 loss 0.71), the drainage threshold (−0.41) and the footprint size (0.40) explain most of the spread. The central value is above the reference run because the reference portfolio is one of the least flood-exposed realisations; portfolio realisation alone moves the reference 1-in-200 loss between EUR 22 m and 41 m.

Under this model's assumption of +7 % rainfall per °C, the AAL of the example portfolio rises 61 % at +1.5 °C and 119 % at +2.5 °C, and the 1-in-200 loss 26 % and 49 %. This is a stress test, not a projection for Istanbul. In the simulator, doubling the share of values in flood-prone zones raises the 1-in-200 loss by more than +2.5 °C does: land use matters at least as much as warming.

**Building level and 2009.** With the gap fill the building module covers 145,978 buildings (EUR 160 bn). At four 2009 survey locations the median modelled depth of flooded buildings within 1 km is 0.89, 0.38, 1.25 and 1.46 m against 0.85, 0.87, 1.58 and 2.19 m published: MAE 0.40 m, bias −0.38 m (calibration event; a constant depth gives 0.51 m). The model reproduces the downstream increase, not the 13.75 m culvert backwater at Çobançeşme. The 2009 replay costs EUR 551 m at today's replacement cost, far above the USD 70–175 m reported in 2009 (currency and price level not converted); the valuation assumptions (unit costs applied to every footprint) are the most likely cause. The 2009 event is about 1-in-28 years on the building-level EP curve (1-in-23 before the areal reduction factor of Section 5.8 was added). The portfolio model's 1-in-680 years belongs to a different, stylised storm and is not comparable (Section 6.1).

**Extreme-value checks.** The bootstrap 90 % interval of the GEV 100-year daily rainfall is about ±15 % per cell. A Mann-Kendall test finds no trend in ERA5 annual maxima (2 of 32 cells significant at 5 %; regional mean p = 0.38), unlike the rising station extremes reported for Istanbul (Şen and Aksu, 2021), which ERA5 may smooth out. A peaks-over-threshold GPD fit gives 100-year levels within −15 % to +12 % of the GEV (median ratio 0.98). Losses throughout are insured losses of the illustrative portfolio after the deductible, not economic losses.

**Independent event: October 2026.** ERA5 caught the 13–15 October 2026 storm far better than 2009: station totals reported by İBB/AKOM (10 stations, İBB 2026) are 1.4–3.3 times ERA5 in the same cells, and ERA5 has its largest day since 1950 in the 41.25N 28.75E cell. With the v0.3 factors the model gives this field return periods of 20–115 years by cell, and the illustrative portfolio would lose about EUR 14 m (about 1-in-70 years). The 186 mm that MGM reported for 24 hours (MGM 2026) would be a 650–770-year value at the Bosphorus cells; the wettest of dozens of gauges is rarer than a single point, but the gap also suggests the tail there is too light. ERA5 errors depend on storm type: organised systems are resolved much better than stationary convective cells.

**Still open.** Depth validation for October 2026 (AKOM gauges, Sentinel-1 flood extent); quantile mapping by season and duration with full hourly MGM and AKOM series; hydraulic routing (SWMM and HEC-RAS 2D) in Ayamama; projections from EURO-CORDEX and MGM; local damage curves.


## 1. Introduction

Istanbul's flash floods are short, local and costly, and insurers need them priced and capitalised. The city holds about 16 million people on steep coastal topography, and rapid urbanisation has sealed many small catchments. Short-duration extreme rainfall can exceed urban drainage capacity within an hour.

The benchmark event is the flood of 8–9 September 2009. Station totals reached 204 mm at Çatalca on 8 September and 175 mm at Olimpiyat on 9 September. The Ayamama stream, which drains about 74 km² of the European side, flooded the İkitelli industrial zone and the residential districts downstream (Gülbaz et al., 2019). With gauge rainfall as input, a hydrological model gave a peak discharge of 264.7 m³/s on 9 September, above the 500-year flood (Yucel, 2015).

Flood risk is of direct interest to insurers for three reasons:

- Flood sits in private property policies, so it is an accumulation risk the insurer must control itself.
- Solvency II calibrates the capital requirement to the 99.5 % value-at-risk, the 1-in-200-year loss, and EIOPA asks insurers to test climate-change scenarios in the ORSA (EIOPA, 2022).
- Extreme daily rainfall at Istanbul stations has increased (Şen and Aksu, 2021), and convection-permitting simulations project much larger future extremes (Önol et al., 2026).

Catastrophe models have four modules: hazard, exposure, vulnerability and finance (Mitchell-Wallace et al., 2017). Open frameworks now exist for each, notably Oasis LMF and CLIMADA (Aznar-Siguan and Bresch, 2019). No open, documented model of this kind is available for Istanbul flood.

This study has four objectives:

1. Build a reproducible hazard–exposure–vulnerability–finance model for Istanbul pluvial flood, using open data only.
2. Quantify how well ERA5 represents Istanbul's rainfall extremes, and correct it.
3. Calibrate the building-level depths to the September 2009 event and test how much the fit shows.
4. Report the EP curve, AAL, 1-in-200 loss and a climate stress test in the form insurers use.

## 2. Literature review

The literature shows that Istanbul flood modelling has focused on single events and forecasting, not on probabilistic loss. This section covers rainfall, hydrology and loss modelling in turn.

### 2.1 Numerical weather prediction of Istanbul heavy rainfall

- **WRF simulations of Istanbul events.** Çağlar, Tan and Unal (2011) tested WRF-ARW precipitation forecasts for the 23 June 2010 flash flood near the ITÜ Maslak campus. They showed that quantitative precipitation forecasting remains the weak link for urban flash floods.
- **The September 2009 flood in NWP models.** HIRLAM, HARMONIE and WRF-ARW forecasts of the 8–9 September 2009 rainfall were evaluated by Toros et al. (2010, 2018).
- **Urban effects.** Dönmez et al. (2023) compared urban and non-urban land cover in WRF for a record Istanbul rainfall event. Urban land cover raised rainfall within city borders by 6 % with ERA5 forcing and 21 % with FNL forcing.
- **Synoptic drivers.** İpek Şenbek, Kadıoğlu and Tan (2026) classified the synoptic patterns behind extreme precipitation in the western Black Sea region for 1995–2024.
- **Future extremes.** Önol, Kelebek and Şahinoğlu (2026) ran 1 km convection-permitting WRF ensembles. Maximum 24-hour precipitation over Istanbul rose from 210 mm in the reference period to 290 mm and 435 mm in two future periods.

### 2.2 Coupled hydrometeorological modelling and WRF-Hydro

- **WRF-Hydro.** The NCAR WRF-Hydro system couples WRF with distributed land-surface, overland and channel routing (Gochis et al., 2020). In the Turkish Black Sea region, Yucel et al. (2015a) found that streamflow skill depended mainly on whether WRF placed the storm correctly. Calibrating with WRF rainfall cut runoff errors by 22.2 %. Givati et al. (2016) compared one-way and two-way coupled WRF-Hydro in the eastern Mediterranean.
- **The 2009 Ayamama event.** Yucel (2015) drove HEC-HMS with gauge, radar, satellite (Hydro-Estimator) and WRF rainfall. Gauge rainfall gave a peak flow above the 500-year flood (264.7 m³/s). Radar and WRF gave only a 25-year flood (150 m³/s). Gülbaz et al. (2019) built EPA SWMM and HEC-RAS models of the Ayamama watershed and reported flood depths of 0.85 m (İkitelli OSB) to 2.19 m (Evren), and 13.75 m at Çobançeşme, where a highway culvert blocked the flow.
- **Mediterranean flash floods elsewhere.** Coupled atmosphere–hydrology chains were applied to the Gard 2002 event (Chancibault et al., 2006), the PREVIEW project (Vincendon et al., 2009), Genoa 2011 (Hally et al., 2015) and Volos 2006 (Papaioannou et al., 2019). Rozalis et al. (2010) used an uncalibrated model with radar rainfall. Younis et al. (2008) showed the value of high-resolution forecasts for flash-flood warning, and Kobold and Brilly (2006) applied the HBV model. Recent work couples atmospheric and hydrodynamic models for inundation (Chi et al., 2025; Kim et al., 2026).

### 2.3 Probabilistic loss modelling

- **Extreme value statistics.** Annual maxima are fitted with the GEV distribution, usually by L-moments, which are robust for short records (Hosking, 1990; Hosking and Wallis, 1997).
- **Flood zones and damage.** The HAND index locates floodplains from a DEM alone (Nobre et al., 2011). The JRC global depth–damage functions give damage ratios by occupancy (Huizinga et al., 2017).
- **Catastrophe models and climate.** Industry practice is summarised by Mitchell-Wallace et al. (2017), and CLIMADA provides an open Python implementation (Aznar-Siguan and Bresch, 2019). Rainfall extremes scale with temperature at about 7 %/°C or more (Lenderink and van Meijgaard, 2008), and annual maximum daily rainfall is increasing worldwide (Westra et al., 2013).
- **Rainfall input in catastrophe models.** Sampson et al. (2014) built an open flood catastrophe model for Dublin and drove the same model with gauge, gauge-adjusted radar, ERA-Interim and CMORPH rainfall. ERA-Interim gave lower losses at all return periods, and the uncertainty from the rainfall data outweighed that from the hazard and vulnerability modules. Their rainfall was uniform over each catchment, and no areal reduction or reanalysis-specific correction was applied.
- **Reanalysis rainfall extremes and areal reduction.** Courty et al. (2019) derived global GEV parameters of ERA5 annual maxima for durations of 1–360 h (the PXR dataset; not read in full). Green et al. (2026) built gauge-based intensity–duration–frequency curves from 24,394 hourly gauges (GSDR-IDF) and compared them with the ERA5-based PXR return levels after dividing those by areal reduction factors of 0.64, 0.76, 0.82 and 0.89 for 1, 3, 6 and 24 h. Citing earlier work, they note that gridded reanalyses underestimate short-duration extremes even after this adjustment, especially in the tropics.

### 2.4 Research gap

Three gaps remain. First, the Istanbul studies above simulate or forecast single events; none turns the hazard into an EP curve, AAL and 1-in-200 loss for a portfolio, and none tests ERA5 rainfall extremes against Istanbul gauges for that purpose. Second, global comparisons of reanalysis and gauge extremes (Green et al., 2026) divide by fixed areal reduction factors taken from the literature; they do not estimate the factors for the place studied, and they do not separate scale from reanalysis error with an uncertainty for a city's own gauges. Istanbul is also outside their network: the GSDR-IDF data portal shows no gauge within about 1,500 km of the city (regional frequency analysis layer, 1 h duration, checked 27 December 2026). Third, Sampson et al. (2014) showed that the choice of rainfall data dominates the losses of a flood catastrophe model, but they compared uncorrected datasets; whether a statistical correction recovers the extremes at gauges it has not seen was not tested. This study estimates the areal reduction factor locally from the Flood Studies Report formula and 1 km WRF fields, splits the Istanbul gauge/ERA5 gap into scale and error with uncertainty, benchmarks probabilistic corrections without leakage, and carries the corrected hazard into an open loss model.

## 3. Study area and data

The study area is Istanbul province, 40.7–41.6°N and 27.9–29.95°E, with the building-level analysis on the European side west of the Bosphorus. All inputs are open data.

| Dataset | Source | Resolution / period | Use |
| --- | --- | --- | --- |
| ERA5 hourly total precipitation | Copernicus Climate Data Store (Hersbach et al., 2020) | 0.25°, hourly, 1950–2025 (76 years, 32 cells) | Annual-maximum daily rainfall, GEV fit, stochastic event set |
| Station daily records | MGM official climate statistics | 5 stations, all-time daily maxima | First (v0.2) bias check |
| Dam gauge daily rainfall | IBB open data | 7 water-supply dams, 2011–2024 | Zonal bias factors (v0.3), ML test, flood-day check |
| 8–9 September 2009 station totals | HIRLAM Newsletter 56 (2010), Table 2 | 18 MGM and AKOM stations | 2009 rainfall footprint, bias check |
| Building footprints | OpenStreetMap (ODbL); Microsoft Global ML Building Footprints (ODbL) | 77,819 OSM buildings + 68,159 Microsoft footprints = 145,978 | Building-level exposure |
| Waterways and river systems | OpenStreetMap | Ayamama, Haramidere, Alibey and 1,132 smaller streams | Flood-zone (HAND) index |
| Digital elevation model | Copernicus DEM GLO-30 | 1 arc-second (\~30 m) | Ground and stream elevations |
| Flood depths, 2009 | Gülbaz et al. (2019) | 5 locations on the Ayamama | Calibration and depth check |

ERA5 was downloaded year by year through the CDS API and summed to daily totals. The station all-time records used are Bahçeköy 145.8 mm (24 September 2006), Florya 112.5 mm (4 October 1942), Kumköy 179.4 mm (13 September 2009), Kireçburnu 128.9 mm (28 September 2017) and Şile 199.3 mm (17 October 1985).

## 4. Methodology

The model follows the four standard modules of a catastrophe model: hazard, exposure, vulnerability and finance. A building-level module replaces the district assumptions with DEM-based flood zones. All code is in Python (NumPy, pandas, Matplotlib) and runs on a laptop in under 30 seconds.

### 4.1 Hazard: extreme rainfall

For each ERA5 cell, the annual maximum daily rainfall series (n = 76) is fitted with the GEV distribution in Hosking's parameterisation:

```math
F(x) = \exp\left\{ -\left[ 1 - \frac{k (x - \xi)}{\alpha} \right]^{1/k} \right\}, \qquad k \neq 0
```

The location ξ, scale α and shape k are estimated by L-moments (Hosking, 1990). k < 0 gives a heavy upper tail. The T-year return level is:

```math
x_T = \xi + \frac{\alpha}{k} \left[ 1 - \left( -\ln\left(1 - \tfrac{1}{T}\right) \right)^{k} \right]
```

**Bias correction.** ERA5 annual maxima are multiplied by a factor b before fitting. b is the ratio of mean annual maxima, gauge to ERA5, at seven IBB dam gauges over the same years, 2011–2023: 1.69 for cells west of 28.75° E, 1.41 for cells east of 29.25° E and their mean, 1.55, for the Bosphorus column (`scripts/bias_matched_period.py`, `outputs/tables/bias_zonal_factors.csv`; v0.2 used 1.8 everywhere). ERA5 daily totals are UTC calendar days, the gauges' days run 07–07 local time; as the factor is estimated and applied on the same ERA5 product the mapping is consistent, but an independent recomputation from the hourly files gives 1.66 (European) and 1.39 (Asian) with UTC days and 1.66 and 1.32 with 07–07 days, a sensitivity well inside the intervals below.

**Point and areal rainfall.** A gauge measures rainfall at a point; ERA5 gives the mean over a cell of about 21 × 28 km. Because heavy rain is patchy, the areal extreme is smaller than the point extreme even for a perfect reanalysis. The ratio is the areal reduction factor (ARF), which falls with area and rises with duration (NERC, 1975; Bell, 1976; Svensson and Jones, 2010). The gauge/ERA5 factor b therefore contains two parts, b = (1/ARF) × residual ERA5 bias, and the corrected rainfall is point-scale rainfall. Where the model needs catchment rainfall, the point-scale value is multiplied by the ARF for the catchment area (Section 5.8):

```math
\mathrm{ARF}(A, D) = 1 - b_A\, D^{-a_A}
```

with D in hours, A in km² and the coefficients a_A, b_A of Keers and Wescott (1977) as tabulated in Kjeldsen (2007).

**Regional shape and physical bound.** Seventy-six years fix the GEV location and scale of each cell well, but not its tail shape. Cell-by-cell estimates of k ranged from −0.02 to −0.25, and a shape of −0.25 implies daily totals above 1,000 mm at the 1-in-50,000-year level, which is not physical. Following the index-flood idea of regional frequency analysis (Hosking and Wallis, 1997), all cells share the mean shape, k = −0.142, and location and scale are re-estimated with that shape. Simulated daily rainfall is capped at 400 mm, about twice the highest official MGM daily record in the province (199.3 mm, Şile, 1985). Sections 5.5 and 6.4 test both choices.

**Stochastic event set.** 50,000 years are simulated, with one dominant rainfall event per year. Hazard sampling and the illustrative portfolio use separate random streams, so each can be varied on its own. Spatial dependence between cells is a Gaussian copula with exponential decay over distance d:

```math
\rho(d) = \exp\left(-\frac{d}{L}\right), \qquad L = 40\ \text{km}
```

**Climate scaling.** Under warming ΔT, rainfall intensities scale with the Clausius–Clapeyron rate of 7 %/°C:

```math
P' = P \, (1 + 0.07)^{\Delta T}
```

### 4.2 Exposure

- **Portfolio model.** A hypothetical property book of EUR 5 bn is split over 39 districts by population and a commercial-value multiplier, then into 1,505 locations. Each location has an occupancy (residential, commercial, industrial), a building–contents–business-interruption split, and a flood-prone flag (2.5 %, 6 % or 12 % of locations by district class). It is exported in the Oasis Open Exposure Data (OED) format.
- **Building-level model.** Each of the 145,978 buildings (77,819 from OpenStreetMap and 68,159 Microsoft footprints that fill its gaps) is valued as footprint × storeys × replacement cost (EUR 650, 850 and 550 per m² for residential, commercial and industrial), plus contents (30 %, 50 % and 70 % of building value). Only the ground floor and basement are exposed, a share of min(1, 1.25 / storeys). Total value is EUR 160 bn.

### 4.3 Vulnerability

**Portfolio model.** Daily rainfall P is converted to water depth with a drainage threshold C:

```math
h = a \cdot \text{amp} \cdot \max(0,\, P - C)
```

Flood-prone locations use C = 70 mm and a = 0.008 m/mm, with a lognormal local amplification. Standard locations use C = 140 mm and a = 0.0015 m/mm.

**Building-level model.** For each building, a HAND-type index is the ground elevation above the most hazardous stream point within 1.5 km, plus a head loss of 3 m per km of distance d. Named rivers (Ayamama, Haramidere, Alibey) respond to catchment-average rainfall, small streams to local rainfall. The stream stage S and building depth h are:

```math
S = f_{\text{class}} \cdot 0.03 \cdot \max(0,\, P - 40), \qquad h = \max\left(0,\; S - \left[ z_b - z_s + 3\, d_{\text{km}} \right] \right)
```

The class factor f is 1.0 for main stems, 0.6 for rivers and canals, 0.25 for streams and 0.15 for drains. The Copernicus DEM is a surface model, so a 3 × 3 minimum filter (about 90 m) approximates ground level.

**Damage.** Depth above first-floor height (0.15 m residential, 0.10 m other) is converted to a mean damage ratio with the JRC European curves (Huizinga et al., 2017). In the portfolio model, the damage ratio carries Beta-distributed secondary uncertainty with a coefficient of variation of 0.4.

### 4.4 Financial module and risk metrics

Per location, ground-up loss is TIV × damage ratio. Gross loss applies a deductible of 1 % of TIV and a limit of 100 % of TIV. From the annual gross losses L:

```math
\text{AAL} = \frac{1}{N} \sum_{i=1}^{N} L_i, \qquad \text{VaR}_{99.5\%} = Q_{0.995}(L), \qquad \text{TVaR}_{99.5\%} = E\left[ L \mid L \geq \text{VaR}_{99.5\%} \right]
```

VaR 99.5 % is the 1-in-200-year loss used in Solvency II. Tail risk is allocated to districts by co-TVaR: each district's mean loss in the years beyond VaR 99.5 %.

### 4.5 Validation design

- The ERA5 annual maxima are compared with MGM all-time records (as 1-in-75-year ERA5 levels) and with the 2009 station totals.
- The observed 2009 rainfall is replayed by inverse-distance weighting of 18 station totals published in HIRLAM Newsletter 56 (2010, Table 2) (the larger of 8 and 9 September). Modelled depths on the Ayamama are compared with Gülbaz et al. (2019), and event loss with the reported economic loss.
- Sensitivity runs vary each assumption alone (Section 5.5), and a 40-run ensemble varies all of them together.

## 5. Results

### 5.1 ERA5 against station observations

ERA5 extremes are well below station extremes in Istanbul, and the 2009 flash flood is barely visible in ERA5. The first check (v0.2) compared five MGM all-time records with ERA5 levels and the 2009 station totals:

| Comparison | Stations | Station / ERA5 ratio, median | Range |
| --- | --- | --- | --- |
| MGM all-time daily record vs ERA5 1-in-75-year level | 5 | 2.0 | 1.4–2.6 |
| 8–9 Sept 2009 station total vs ERA5 2009 maximum | 17 | 1.6 | 0.2–6.3 |

The 2009 ratios are largest at the convective core: Olimpiyat 175 mm vs 28 mm (6.3×), Çatalca 204 mm vs 43 mm (4.8×) and Hadımköy 114 mm vs 28 mm (4.1×). East of the Bosphorus, where little rain fell, ERA5 is higher than the stations. The five records sit in only three ERA5 cells and compare a record with a modelled return level, so the model's factors come from a matched-period comparison instead.

![ERA5 vs station rainfall in Istanbul](../outputs/figures/06_era5_vs_stations.png)

*Figure 1. ERA5 (0.25°) against MGM station rainfall: all-time daily records vs the ERA5 1-in-75-year level (left), and 8–9 September 2009 station totals vs the ERA5 2009 maximum in the same cell (right).*

**Matched-period factors.** Over the same years, 2011–2023, the mean annual maximum daily rainfall at seven IBB dam gauges is compared with the ERA5 annual maximum of the cell that contains each dam (91 dam-years):

| Zone | Dams | Dam-years | Gauge / ERA5 | 90 % CI, dam-years resampled | 90 % CI, whole years resampled |
| --- | --- | ---: | ---: | --- | --- |
| European side (west of 29° E) | Terkos, Büyükçekmece, Sazlıdere, Alibey | 52 | 1.69 | 1.51–1.90 | 1.43–1.99 |
| Asian side | Ömerli, Darlık, Elmalı | 39 | 1.41 | 1.21–1.64 | 1.11–1.78 |
| Bosphorus column | mean of the two | – | 1.55 | – | – |

The dams see the same storms each year, so the interval that resamples whole years is the honest one; it is 40–55 % wider and sets the ensemble's ±band of ×0.82–1.22 (Section 5.5). The ratio also changes along the distribution: for the pooled annual maxima it is 1.30 at the 25th percentile, 1.49 at the median and 1.84 at the 75th, and gauge and ERA5 rank the years only weakly alike (Spearman 0.35). A single factor per zone is therefore a first-order correction (Section 6.3). With the regional GEV shape (k = −0.142), the corrected 1-in-200 daily rainfall ranges from 131 mm to 193 mm across the 32 cells. Without any factor, the reference portfolio's AAL would be EUR 0.10 m instead of 1.19 m and its 1-in-200 loss EUR 5.2 m instead of 21.9 m.

### 5.2 Portfolio results

The reference run of the illustrative EUR 5 bn portfolio has an AAL of EUR 1.19 m and a 1-in-200 loss of EUR 21.9 m, 0.44 % of insured value (gross of a 1 % deductible, 50,000 simulated years). The 40-run ensemble over all uncertain inputs puts the central 1-in-200 loss at EUR 34 m (90 % range 21–54 m; revision note).

| Metric | Gross loss (EUR m) | % of TIV |
| --- | --- | --- |
| AAL | 1.19 | 0.024 |
| 1-in-10 | 3.35 | 0.07 |
| 1-in-25 | 7.96 | 0.16 |
| 1-in-50 | 12.1 | 0.24 |
| 1-in-100 | 16.7 | 0.33 |
| **1-in-200 (VaR 99.5 %)** | **21.9** | **0.44** |
| 1-in-500 | 30.9 | 0.62 |
| TVaR 99.5 % | 39.8 | 0.80 |
| Stylised extreme storm shaped after 2009 (hand-set rainfall) | 35.5 | ≈ 1-in-680 years |

![Exceedance probability curve](../outputs/figures/03_ep_curve.png)

*Figure 2. Exceedance probability curve of the illustrative portfolio under current climate, +1.5 °C and +2.5 °C (ERA5 with the zonal factors, 50,000 years).*

In the portfolio model, the district ranking depends mainly on which locations carry a flood-prone flag, an exposure assumption rather than a hazard result. In the reference realisation, five districts carry 45 % of TVaR 99.5 %. The building-level module (Section 5.3) gives the data-driven view of where flood depth concentrates.

| District | TIV (EUR m) | AAL (‰ TIV) | Co-TVaR 99.5 % (EUR m) |
| --- | --- | --- | --- |
| Esenyurt | 297 | 0.43 | 5.2 |
| Küçükçekmece | 239 | 0.33 | 3.4 |
| Bahçelievler | 186 | 0.54 | 3.3 |
| Arnavutköy | 94 | 2.34 | 3.1 |
| Bağcılar | 223 | 0.31 | 2.9 |

![Tail risk by district](../outputs/figures/04_tail_risk_by_district.png)

*Figure 3. Contribution of each district to TVaR 99.5 % (co-TVaR).*

**Climate stress test.** Losses grow faster than rainfall, because damage starts only above the drainage threshold:

| Scenario | Rainfall intensity | AAL (EUR m) | 1-in-200 (EUR m) |
| --- | --- | --- | --- |
| Current climate | — | 1.19 | 21.9 |
| +1.5 °C | +10.7 % | 1.91 (+61 %) | 27.6 (+26 %) |
| +2.5 °C | +18.4 % | 2.61 (+119 %) | 32.7 (+49 %) |

![Climate stress test](../outputs/figures/05_climate_stress_test.png)

*Figure 4. AAL and 1-in-200 loss under the climate scenarios.*

### 5.3 Building-level replay of September 2009 (calibration event)

The rainfall–stage coefficient was tuned to this event (Section 6.3), so the comparison below measures the calibration fit; it is not an independent validation. According to their abstract, Gülbaz et al. (2019) calculated the event's flood depths with EPA SWMM and checked the models against field observations and event reports, so their depths are called *published* rather than *observed* here. The catchment-average rainfall on the Ayamama system was 103 mm, which gives a main-channel stage of 1.89 m.

| Quantity | Gülbaz et al. (2019), 2009 event | This model, 2009 replay |
| --- | --- | --- |
| Depth at İkitelli OSB, Atatürk, İnönü, Evren | 0.85, 0.87, 1.58, 2.19 m | Main-channel stage 1.89 m |
| Depth at flooded buildings on the Ayamama | Watermarks \~1 m (Atatürk), \~2 m (Evren) | 1,577 buildings; median 0.75 m, 90th percentile 1.68 m, maximum 1.88 m |
| Çobançeşme | 13.75 m, highway culvert blocked | Not reproduced: needs a hydraulic model |

![Modelled 2009 flood depths in the Ayamama valley](../outputs/building_level/bl_02_depths_2009_ayamama.png)

*Figure 5. Modelled water depth at buildings in the Ayamama valley for the observed 8–9 September 2009 rainfall (OpenStreetMap and Microsoft footprints).*

![2009 validation](../outputs/building_level/bl_03_validation_2009.png)

*Figure 6. Modelled Ayamama depths against the 2009 depths of Gülbaz et al. (2019).*

Point by point, at the four survey locations, the median modelled depth of flooded buildings within 1 km is 0.89, 0.38, 1.25 and 1.46 m against 0.85, 0.87, 1.58 and 2.19 m published: mean absolute error 0.40 m, bias −0.38 m. A constant depth equal to the mean of the four values has an error of 0.51 m (0.68 m when each point is predicted from the other three), so the fit is only slightly better than no model at all, and four points cannot separate the two. With Çobançeşme included the error is 2.83 m. Across western Istanbul, 4,514 buildings flood in the replay, with an economic loss of EUR 551 m at today's replacement cost. The reported economic loss in 2009 was USD 70–175 m in 2009 prices, so the modelled figure is three to eight times the reported one. This is a nominal comparison of EUR today with USD of 2009, neither currency nor price level converted, and it sets the loss of the modelled western catchments against a reported total; unit replacement costs applied to every footprint are the most likely cause.

### 5.4 Building-level stochastic results

On 145,978 buildings worth EUR 160 bn, 22,793 can flood at all. With the catchment areal reduction factor of Section 5.8, the economic AAL is EUR 91.6 m, the 1-in-100 loss EUR 1,084 m and the 1-in-200 loss EUR 1,420 m. On this curve the 2009 replay (EUR 551 m) sits at about 1-in-28 years. The portfolio model's 1-in-680 years refers to a stylised storm with hand-set rainfall, not to this replay (Section 6.1).

### 5.5 Uncertainty and sensitivity

The 1-in-200 loss is most sensitive to the rainfall bias correction and to exposure detail; hazard sampling noise is small. Each assumption below was varied with all others at the reference values (50,000 years; `outputs/tables/sensitivity_uncertainty.csv`).

| Assumption | Values tested | AAL (EUR m) | 1-in-200 (EUR m) |
| --- | --- | --- | --- |
| Reference run | zonal factors, 40 km | 1.19 | 21.9 |
| ERA5 factor multiplier | ×0.82 / ×1.22 | 0.44 / 2.97 | 13.5 / 35.1 |
| Portfolio realisation (flood-prone flags, location sizes) | 6 draws | 1.19–1.88 | 21.9–41.2 |
| Drainage capacity, flood-prone zone | −20 % / +20 % | 2.25 / 0.67 | 27.0 / 17.4 |
| Depth coefficient | −20 % / +20 % | 0.84 / 1.55 | 17.1 / 26.8 |
| Correlation length | 20 / 60 km | 1.18 / 1.19 | 17.9 / 24.0 |
| Correlation length | 30 / 120 km | 1.18 / 1.19 | 20.2 / 27.7 |
| Secondary uncertainty CV | 0 / 0.8 | 1.18 / 1.20 | 21.5 / 22.7 |
| GEV shape | cell-by-cell | 1.12 | 20.9 |
| Rainfall cap | 300 / 600 mm | 1.17 / 1.19 | 21.6 / 21.9 |
| Hazard sampling | 4 random seeds | 1.16–1.21 | 20.9–22.5 |
| Simulation length | 10,000 years | 1.18 | 22.2 |

Three points matter for a model user:

- **Correlation drives the tail, not the mean.** Changing the correlation length from 20 to 120 km leaves the AAL unchanged but moves the 1-in-200 loss by −18 % to +26 %.
- **Drainage capacity drives frequency.** A 20 % lower capacity raises the AAL by 89 % but the 1-in-200 loss by only 23 %.
- **Random streams must be separated.** In v0.2 the event set and the illustrative portfolio were drawn from one random stream, and the AAL appeared to vary from EUR 2.0 m to 3.9 m between seeds; the variation came from the portfolio, not the hazard. With separate streams, hazard sampling noise is about ±3 %. Regional shape and the 400 mm cap change the results by less than 6 % and remove implausible rainfall from the event set. TVaR 99.5 % still needs at least 50,000 years: at 10,000 years it is EUR 34.5 m against 39.8 m.

![Uncertainty tornado](../outputs/figures/07_uncertainty_tornado.png)

*Figure 7. Range of the 1-in-200 gross loss when each assumption is varied alone. Orange line: reference run (EUR 21.9 m).*

### 5.6 Machine-learning correction of ERA5 (experimental)

The zonal factors of Section 5.1 correct ERA5 with one number per side of the Bosphorus. A first machine-learning (ML) test asks whether the ERA5 field itself carries enough information to correct each location separately (`scripts/ml_bias_correction.py`).

**Method.** For each of the seven IBB dam gauges (2011–2024, 94 complete dam-years), twelve predictors are taken from ERA5 rainfall alone: the daily total in the gauge's cell on the day, the day before and the day after; the total over a 07–07 local-time day; the maximum and mean over the 3 × 3 neighbouring cells; the maximum hourly rate; the number of wet hours; the month; and the cell's latitude and longitude. Gradient-boosted regression trees (scikit-learn, Poisson loss) predict the gauge's daily rainfall. Because such a model predicts a conditional mean, it smooths extremes: alone it under-estimates annual maxima by about 30 %. Its output is therefore mapped onto the gauges' distribution of daily rainfall by empirical quantile mapping. Every score is leave-one-dam-out: the model and the mapping are fitted without the gauge on which they are tested.

**Results.** The table below compares the annual-maximum daily rainfall, the quantity the hazard module fits.

*Annual-maximum daily rainfall at the held-out dam gauges, 94 dam-years.*

| Correction | Gauge/corrected ratio of means | MAE (mm) | Correlation | MAE on days ≥ 20 mm (mm) |
|---|---:|---:|---:|---:|
| None (raw ERA5) | 1.54 | 27.4 | 0.21 | 18.9 |
| Zonal factors, v0.3 (in-sample) | 0.98 | 23.4 | 0.24 | 17.0 |
| One factor, held-out dam excluded | 1.00 | 23.5 | 0.20 | 16.8 |
| Quantile mapping of ERA5 | 0.99 | 24.1 | 0.24 | 18.6 |
| Boosted trees alone | 1.46 | 23.4 | 0.23 | 17.3 |
| Boosted trees + quantile mapping | 1.01 | 22.8 | 0.26 | 17.1 |

The ML correction is unbiased and has the lowest error, but the gain over the zonal factors is about 3 %, and those factors were estimated from the same gauges, so they are flattered. The gain is uneven: against the zonal factors, the error falls by 34 % at Darlık, 25 % at Elmalı, 20 % at Ömerli and 13 % at Alibey, but more than doubles at Terkos (31 against 13 mm), the northern coastal gauge, which no other gauge resembles. On heavy days there is no gain.

![ML bias correction](../outputs/figures/ml_bias_correction.png)

*Figure 8. Left: annual-maximum daily rainfall at the seven dam gauges against corrected ERA5, fixed zonal factors (grey) and ML with quantile mapping (blue), each tested on a gauge left out of fitting. Right: mean absolute error per gauge.*

**Interpretation.** ERA5's error has a spatial pattern that ML can partly learn, but seven gauges are too few for the model to generalise to locations unlike those it was trained on. The zonal factors therefore remain the model's correction; the ML-corrected annual maxima for all 32 cells, 1950–2025 (`outputs/tables/era5_annual_max_ml.csv`, median ML/ERA5 ratio 1.51, close to the zonal factors), are kept as an alternative hazard for the uncertainty ensemble. The decisive input is more stations: the IBB/AKOM automatic weather stations would multiply the training locations. Beyond bias correction, the same approach can emulate the slow steps of the chain: a convolutional network trained on hydraulic simulations for building-level flood depth, and a generative model trained on convection-permitting WRF runs to produce many plausible storm footprints, which is where GPU computing becomes necessary.

**Earlier versions (v0.9.0 to v0.10 drafts).** Earlier versions tested probabilistic corrections on the annual maxima and then on 594 heavy-rain days with plain leave-one-dam-out validation, with quantile mapping and reliability diagrams added along the way. Those numbers are superseded by the benchmark below: the seven dams share storms, so leaving out only the dam let same-day rain at neighbouring gauges into the training set and inflated the skill of flexible models, and a duplicated 31 December in the daily ERA5 table reduced the 594 days to 589. The earlier results remain in the CHANGELOG and in the Zenodo releases v0.9.1 and v0.10.0.

**Leakage-proof benchmark (v0.10).** The recommendations of three independent reviews are implemented in one test (`scripts/ml_benchmark.py`). Validation leaves out one dam and one year at a time (91 folds), so that neither the held-out gauge nor same-day rain at the other gauges is seen; it measures skill at an ungauged site in a held-out year, not map accuracy (Wadoux et al., 2021). Every method uses ERA5 predictors only; the dam coordinates, which act as dam identifiers with seven dams, were removed. The reference is the climatology of the training gauges, and a seasonal climatology (training gauges within one calendar month of the target day) is a second reference. The baselines are one gauge factor and the model's own zonal factor (European, Asian and Bosphorus cells, re-estimated in each fold and applied to the cell value), each with a log-normal spread fitted by minimum CRPS, and quantile mapping (EQM, the single-period form of QDM) with its spread fitted in the same way. The distributional methods are isotonic distributional regression on the ERA5 value alone (IDR; Henzi et al., 2021), which needs no tuning; a censored-normal EMOS and a censored shifted gamma EMOS (CSG; Scheuerer and Hamill, 2015), both with all ERA5 predictors, a ridge penalty and closed-form CRPS in millimetres, the CSG with its variance linear in its mean (adapted from Baran and Nemoda, 2016, who link it to the ensemble mean); quantile gradient boosting; and a quantile regression forest (Meinshausen, 2006). Hyperparameters were fixed in advance. CRPS and threshold-weighted CRPS (Gneiting and Ranjan, 2011; 40 mm and, as a sensitivity, 20, 30 and 50 mm) are integrated from each predictive CDF on a 0.5 mm grid. Intervals are 95 % two-way (dam × year) block bootstraps. The main test is the wild cluster bootstrap over years described below. A two-way cluster-robust z for the mean score difference, clustered by dam and by date, which weights every case as the skill score does, and Diebold–Mariano tests on date means (Diebold and Mariano, 1995) are sensitivities. Both are run for every pair of methods, with Holm's family-wise and the Benjamini–Hochberg false-discovery-rate adjustments (as in Benjamini and Hochberg, 1995) over all pairs of each sample and score. Three samples are used, all on the 07–07 local day; the heavy-rain threshold (each cell's 98th percentile) and the declustering use ERA5 only, over all years. The main comparison is the censored-normal EMOS against climatology on heavy-rain days. It was not pre-registered: the heavy-rain sample replaced the annual maxima after these showed no significant difference, and the sample definition and the list of methods were fixed over several rounds of analysis and review (the CSG form, the zonal factor, IDR and the seasonal climatology were added after the second review). All tests in this section are therefore exploratory. The method, the sample definition and the test are now fixed for confirmation on independent gauges (Turkish State Meteorological Service stations, requested) and on dam data from 2024 onward. A bug in the daily ERA5 table was fixed before this run: 31 December appeared twice with partial totals, because each yearly ERA5 file ends at 00 UTC on 1 January (91 duplicate dam-days removed; earlier numbers changed by less than 0.01 in skill).

**Gauge quality.** The dam gauges (2011–2023, dam-years with at least 330 readings) have no negative values, no large totals after gaps that would mark multi-day accumulations, two runs of three identical small values, and one isolated heavy day (Sazlıdere, 21 August 2015, 48 mm with less than 5 mm at the other dams and in ERA5), which may be local convection and is kept; seven days exceed 100 mm. Wet-day totals correlate with the mean of the other dams at 0.61–0.76 (Spearman). The gauges are not reported to WMO, and ERA5 assimilates no rain gauges outside the United States (Hersbach et al., 2020), so they are independent of ERA5 (`scripts/gauge_qc.py`).

**Results.** On the 589 heavy-rain days (149 distinct dates), the main comparison holds: the censored-normal EMOS gains +0.121 in CRPS skill against climatology (95 % interval +0.043 to +0.196; wild cluster bootstrap over years, the main test, p = 0.007; 0.06 after Holm adjustment over the nine methods) and beats the seasonal climatology (p = 0.001). The CSG EMOS gains most, +0.162 (+0.055 to +0.260; p = 0.016 over years), but, like the quantile regression forest (+0.104, +0.022 to +0.185; p = 0.032), it is not significant after Holm adjustment over the methods (0.13 and 0.22); the asymptotic two-way cluster-robust test, which over-rejects with so few clusters, would call both significant. Quantile boosting (+0.087, −0.021 to +0.191) and IDR (+0.046, −0.089 to +0.154) are not significant. One gauge factor (+0.072, −0.072 to +0.198), the zonal factor (+0.012) and the seasonal climatology (+0.012) do not beat climatology, and quantile mapping is worse (−0.113). The EMOS family is better calibrated (mean departure from the diagonal 0.016–0.022, pointwise bands) than the factors (0.067–0.068) and quantile boosting (0.072). The gain falls with the threshold: the threshold-weighted skill of the censored-normal EMOS is +0.134 at 20 mm and +0.115 at 30 mm (p = 0.005 over years), +0.080 at 40 mm (p = 0.049 unadjusted, Holm 0.43; −0.005 to +0.181) and +0.049 at 50 mm (not significant), and no pairwise difference at 40 mm survives adjustment. On all 12,563 days with at least 0.5 mm of ERA5 rain every method beats climatology after Holm adjustment, led by the CSG EMOS (+0.307, +0.271 to +0.346) and IDR (+0.290); for 40 mm and more the CSG (+0.092, +0.008 to +0.202), the censored-normal EMOS (+0.050) and quantile boosting (+0.050) have intervals at or above zero but none survives Holm adjustment, and quantile mapping loses (−0.463). On the 91 annual maxima no method beats climatology (−0.06 to −0.28); with the cluster-robust test several, the EMOS family and the forest included, are worse than climatology before adjustment. At held-out dams the 2-, 5- and 10-year annual-maximum levels are within 12–14 % of the gauges on average for the climatology, the forest, quantile boosting and the censored-normal EMOS, against 19 % for the CSG, 23 % for the zonal factor, 24 % for one factor and 27 % for quantile mapping. ERA5 also misses heavy rain outright: of 131 gauge days with 40 mm or more, 27 % had less than 10 mm in ERA5 (median 21.0 mm), and only 58 % fall in the heavy-rain sample selected on ERA5.

**Leakage, applicability and day convention.** With the same predictors but plain leave-one-dam-out validation, quantile boosting appears to gain +0.238 instead of +0.087 and the forest +0.191 instead of +0.104, whereas the EMOS forms change little (+0.134 and +0.186 instead of +0.121 and +0.162): same-day information from neighbouring dams nearly triples the apparent skill of the flexible models. In an area-of-applicability check (Meyer and Pebesma, 2021; unweighted standardised ERA5 predictors, threshold from training cases' nearest neighbours at other dams), 6.3 % of heavy-rain cases (37) lie outside the training predictor space, spread over all dams (2–11 %; Terkos 4 %, so the earlier Terkos flag, which came from the dam coordinates, no longer applies). Outside it the EMOS family keeps or gains skill (CSG +0.36), while the factors, IDR and quantile mapping lose (−0.06 to −0.49), as expected for methods that cannot extrapolate (Henzi et al., 2021). The zonal ratios of mean annual maxima depend slightly on the day convention: with ERA5 on the gauges' 07–07 day they are 1.66 (European side) and 1.32 (Asian side), against 1.66 and 1.39 on the UTC day used by the hazard module (`day_convention_zonal_ratio` in `ml_benchmark.json`; the model's 1.69 and 1.41 come from a separate annual-maximum extraction, Section 5.1); the Asian-side factor may therefore be about 5 % high.

**Season.** At ECMWF, up-scaling gauges removes most of the model's winter overestimation of light rain but not its summer, convective error (Haiden et al., 2018). In Istanbul the gauge/ERA5 ratio on ERA5-wet days is similar in the cold (October–March, 1.06) and warm half-year (1.03), but every method gains less in the warm half (CSG +0.22 against +0.36). On heavy-rain days, which are selected on ERA5, ERA5 exceeds the gauge in the warm half (ratio 0.75; summer 0.55): the factors, IDR and quantile mapping then lose against climatology, and in summer (56 days) the seasonal climatology gains about as much (+0.12) as the regressions (+0.11 to +0.16), so there the regressions add little beyond the season. Summer heavy-rain signals in ERA5 are often misplaced rather than too weak, which no fixed factor can correct; with 56 days this is indicative only.

*Few clusters, selection and scale uncertainty (v0.10.1).* With seven dam clusters, asymptotic cluster-robust tests can over-reject, so the comparisons with climatology were repeated with the wild cluster bootstrap-t with the null imposed (Cameron et al., 2008; `scripts/wild_cluster_bootstrap.py`). Year clusters are primary, because the same storm reaches all dams on the same day; dam clusters (six-point weights, Webb, 2023) are secondary. The censored-normal EMOS stays significant without adjustment (p = 0.007 over years, Holm 0.06; 0.005 over dams) and beats the seasonal climatology (p = 0.001); the threshold-weighted gain is significant for 20 and 30 mm (p = 0.005) and not after adjustment for 40 mm. The WRF ARF on fixed UTC days (0.909) equals the sliding 24 h value (0.906; `scripts/arf_fixed_day.py`). Over years, every method beats climatology on ERA5-wet days, none does on annual maxima, and among the distributional methods only the censored shifted gamma EMOS is significantly better than quantile boosting after adjustment (p = 0.005, Holm 0.029). Because a 1 km model resolves features only down to about seven grid lengths (Skamarock, 2004), the WRF ARF is probably biased towards 1, so the scale effect is a lower bound. The split also depends on the ARF definition: storm by storm, the WRF ARF for an ERA5 cell is 0.99 for 24 h (range over storms 0.98–1.00) and 0.65 for 1 h (0.55–0.74; `outputs/tables/arf_summary.json`), so the daily scale effect of 1.10 appears only with the multi-storm (annual-maximum) definition, in which the largest point totals and the largest cell totals may come from different storms; this is the definition that matches the gauge/ERA5 ratio of annual maxima and the fixed-area FSR factor. The low gauge/ERA5 ratio of the heavy-rain sample in summer (0.55) is a selection effect of choosing days on ERA5: on days chosen the same way on the gauge the summer ratio is 3.69 (`scripts/selection_check.py`). A joint bootstrap of years, cells and ARF source gives ERA5's own error as 1.53 (1.29–1.82) on the European side, where scale explains 19 % (13–29 %) of the log gap (`scripts/scale_error_uncertainty.py`).

In short: a parametric distributional regression on ERA5 predictors adds modest skill on heavy-rain days at gauges it has not seen, up to about 30 mm (significant without adjustment; exploratory until confirmed on independent gauges); flexible machine learning is not better and gains mostly through leakage when validation allows it; no method shows a significant gain for 40 mm and more or for annual maxima; and the fixed factors used in catastrophe models, this model's zonal factor included, do not beat a gauge climatology for heavy rain.

![Leakage-proof benchmark: (a) CRPS skill against climatology with 95 % dam × year intervals for three samples and ten methods (fixed daily table); (b) reliability on heavy-rain days](../outputs/figures/ml_benchmark.png)




### 5.7 Validation against reported floods (experimental)

Sections 5.1–5.6 test rainfall against rainfall. Whether heavy rain actually coincides with flooding had been checked for one event, September 2009. A second, independent check uses Groundsource (Google Research, 2026), an open dataset (CC BY 4.0) of 2.6 million flood reports extracted with a large language model from news articles in more than 150 countries, 2000–2026; its authors estimate a precision of about 75 % (`scripts/groundsource_validation.py`). The dataset holds dates and areas, not article text, so its local precision was checked against rain instead (`scripts/groundsource_plausibility_audit.py`): of 604 Istanbul report days in 2009–2024, 21 % had less than 2 mm on the day or the day before in both ERA5 and the dam gauges, 31 % of single-report days but only 7.5 % of days with three or more reports. Those dry days are date errors, floods without rain or false extractions; the analyses below therefore use days with three or more reports as flood days.

**Method.** Reports whose location centroid falls within the Istanbul box (27.95–29.95° E, 40.80–41.60° N) are kept: 3,048 records, of which 2,772 fall in 2009–2024, the years with both news coverage and ERA5 on disk. A day counts as a flood day if it has at least one report (604 days) or, to limit false positives, at least three (214 days). For each day, the rainfall signal is the maximum daily total (07–07 local time) on that day or the day before, over the ERA5 cells and, for 2011–2024, over the seven IBB dam gauges. Skill is measured by the area under the ROC curve (AUC), which asks only whether flood days rank above other days, and by hit rate, false-alarm ratio and critical success index (CSI) at fixed thresholds.

**Results.** Flood reports peak in June–September, the convective season. Both sources rank flood days equally well: AUC 0.81 for ERA5 and the gauges on days with three or more reports, 0.70 and 0.68 with any report. They differ in magnitude. On flood days the median rainfall is 14.1 mm in ERA5 against 22.6 mm at the gauges, a ratio close to the zonal factors of Section 5.1.

*Days with three or more flood reports, 2011–2024 (172 flood days with gauge data).*

| Threshold | ERA5 hit rate | Gauge hit rate | ERA5 CSI | Gauge CSI |
|---:|---:|---:|---:|---:|
| 20 mm | 0.36 | 0.52 | 0.13 | 0.15 |
| 30 mm | 0.18 | 0.40 | 0.11 | 0.18 |
| 40 mm | 0.06 | 0.29 | 0.05 | 0.18 |
| 50 mm | 0.03 | 0.20 | 0.03 | 0.16 |

The largest event days show the gap most clearly: on 23 June 2020, the day with the most reports (95), ERA5 shows 7 mm and the gauges 101 mm; on 9 July 2022, 22 mm against 178 mm. On 18 July 2017, the reverse holds (ERA5 100 mm, gauges 56 mm), as the storm fell away from the dams.

![Validation against reported floods](../outputs/figures/groundsource_validation.png)

*Figure 9. Left and centre: Istanbul flood reports in Groundsource by year and by month. Right: maximum daily rainfall on the day or the day before, on days with three or more reports (flood) and on all other days, for ERA5 and the dam gauges, 2011–2024.*

**Interpretation.** ERA5 knows when it rains in Istanbul but not how hard: it ranks flood days correctly yet stays below flood-producing totals on most of them. This supports correcting its magnitude rather than replacing it, and gives the first evidence beyond 2009 that the corrected hazard is aimed at the right days. The dataset has limits: reports follow news coverage, which grows after 2014 and favours dense districts; locations are areas, not points; and it records occurrence, not depth or damage. It cannot therefore validate the loss module, and it ends in early 2026, before the October 2026 event.

**Where floods are reported.** The reports also test the model's geography (`scripts/groundsource_districts.py`). Reports describing a localised area (≤ 50 km²) are placed in the district containing their centroid, using geoBoundaries district outlines: 2,332 reports for 2009–2025. The model's district ranking does not match them: the Spearman rank correlation between reported flood days and the portfolio's AAL per mille is 0.01. The mismatch is concentrated in the dense historic centre. Fatih, Beyoğlu, Şişli and Beşiktaş are among the twelve districts with the most reported flood days (50–96 each), yet the model gives them an AAL of about 0.01 ‰, because on the 30 m DEM their steep streets have almost no low-lying land near a drainage line. Flooding there is more likely surface water in streets, underpasses and basements when the drainage system is overwhelmed, which a HAND index does not represent (the dataset holds dates and areas, not descriptions, so this is an interpretation). News attention also favours these districts: flood days rank-correlate with the portfolio's insured values at 0.46. Normalising by exposure does not remove the mismatch: flood days per EUR bn of insured value rank-correlate negatively with the AAL per mille (−0.38, p = 0.02), and the partial rank correlation of flood days and AAL given insured value is −0.19 (`scripts/groundsource_exposure_check.py`). Insured value is the model's own exposure proxy, not population, so media bias cannot be ruled out, and the dataset itself is described in a preprint that has not yet been peer reviewed.

![Reported floods by district](../outputs/figures/groundsource_districts.png)

*Figure 10. Left: reported flood days per 100 km² by district, 2009–2025 (Groundsource reports ≤ 50 km²). Right: reported flood days against the model's AAL per mille by district.*

This is the clearest gap the validation has found: the model captures flooding along stream corridors (Ayamama, Kağıthane, Küçükçekmece) but misses surface-water flooding in the dense centre. Closing it needs a drainage-capacity term or a 2D surface-flow model on a finer DEM, and, as a data-driven route, an ML classifier of flood occurrence trained on these reports with rainfall, terrain and urban form as predictors.

### 5.8 Point and areal rainfall: how much of the ERA5 gap is scale?

Part of the gap between gauges and ERA5 would remain even if ERA5 were perfect, because a gauge samples a point and ERA5 averages a cell. Section 5.1 corrected the two together. This section separates them (`scripts/areal_reduction.py`, checks in `scripts/areal_reduction_checks.py`).

**Method.** Two independent estimates of the ARF for an ERA5 cell (median area 588 km²) are compared. The first is the Flood Studies Report formula above, derived from UK gauge networks. The second uses the 1 km, 10-minute WRF fields of the six simulated Istanbul storms (2009, 2011, 2015, 2016, 2017, 2026; first 6 h of each run excluded as spin-up). For an area A and duration D, the ARF is the largest areal D-hour total divided by the mean, over the 1 km cells in A, of each cell's largest D-hour total, a ratio of averages as in the US Weather Bureau definition, whereas NERC (1975) averaged ratios (Svensson and Jones, 2010). Two versions differ in which maxima are compared. Within a single storm, all point maxima fall in nearly the same window once D approaches the storm's length, so this ARF tends to 1 and is only an upper bound. Pooling the six storms lets a point's maximum and the area's maximum come from different storms, as they do for the annual maxima behind the gauge/ERA5 factor; this pooled version is the estimate used. Only areas whose mean point maximum exceeds a heavy-rain threshold (15 mm in 1 h to 40 mm in 24 h) are kept; the result is the mean over the 32 ERA5 cells inside the 1 km domain.

*ARF for an ERA5 cell (588 km²). WRF: mean over 32 cells, range across cells in brackets.*

| Duration | FEH (UK gauges) | WRF, six storms pooled | WRF, single storm (upper bound) | Point/cell factor 1/ARF |
|---:|---:|---:|---:|---:|
| 1 h | 0.68 | 0.58 (0.38–0.83) | 0.65 | 1.46–1.72 |
| 3 h | 0.79 | 0.74 (0.50–0.96) | 0.84 | 1.26–1.34 |
| 6 h | 0.84 | 0.83 (0.56–0.98) | 0.92 | 1.19–1.21 |
| 12 h | 0.88 | 0.88 (0.73–1.00) | 0.96 | 1.14 |
| 24 h | 0.908 | 0.906 (0.72–1.00) | 0.99 | 1.10 |

**Validation.** The two independent estimates agree at the daily duration to within 0.002 and at 12 h to within 0.002. They part at short durations, where the Istanbul storms reduce more strongly than the UK formula (0.58 against 0.68 at 1 h), as expected for convective storms of small extent. The pooled ARF is robust: across halving or raising the heavy-rain threshold by half, excluding 0, 6 or 12 h of spin-up, leaving out each storm in turn and replacing the 2009 run by each of the seven ensemble members, the daily ARF stays within 0.90–0.93 and the hourly within 0.53–0.61. The FEH implementation is continuous at the table's area limits and falls with area and rises with duration as it should. Across areas (Figure 11, left), WRF reduces less than FEH below about 100 km²; WRF's effective resolution is several grid lengths, so it is smoother than nature at these scales and its small-area ARFs are biased towards 1. FEH is therefore used where the model needs an ARF, and WRF as a sensitivity.

![Areal reduction factors](../outputs/figures/areal_reduction.png)

*Figure 11. Left: ARF by area and duration, WRF 1 km pooled over six storms (dots, square areas) and FEH (dashed). Centre: ARF for an ERA5 cell. Right: the daily gauge/ERA5 factor split into the point/cell scale effect (1/ARF) and ERA5's own error.*

**Decomposition.** The daily factor of Section 5.1 splits as follows (FEH and WRF give the same result to two decimals):

| Side | Gauge/ERA5 (90 % CI) | Scale effect 1/ARF | Residual ERA5 bias (90 % CI) | Share of the log gap due to scale |
|---|---:|---:|---:|---:|
| European | 1.69 (1.43–1.99) | 1.10 | 1.53 (1.30–1.81) | 19 % |
| Asian | 1.41 (1.11–1.78) | 1.10 | 1.28 (1.01–1.62) | 28 % |

A bootstrap over the 32 ERA5 cells (`scripts/arf_uncertainty.py`) gives a 90 % interval of 1.08–1.13 for the daily scale factor and 1.62–1.84 for the hourly one; cells are spatially correlated and only six storms enter, so these intervals are lower bounds on the uncertainty. Two qualifications apply. ERA5's effective resolution is coarser than its grid, so it behaves like an average over a larger area; for four cells (2,352 km²) the daily scale effect would be 1.15 instead of 1.10, and the residual bias correspondingly smaller. And the ARF falls with rarity, which the FEH formula ignores; the pooled storms are rarer than a mean annual maximum, so 1.10 is if anything an upper estimate for the mean annual maximum. Within these limits, the scale effect explains about a fifth to a third of the daily gap and ERA5's own error the rest: even an ideal cell average would sit well below the gauges because ERA5 does not resolve convection. For hourly rainfall the picture reverses: the scale effect alone is a factor of 1.5–1.7, so a daily factor must not be applied to hourly intensities.

**Effect on the model.** The portfolio model evaluates rainfall at points and is unchanged. The building module, however, drove the water level of the Ayamama, Haramidere and Alibey systems with the catchment mean of point-scale rainfall, which overstated catchment rainfall (Section 6.3). It now multiplies that mean by the daily ARF for each catchment: 0.949 for Ayamama (74 km², Gülbaz et al., 2019), 0.959 for Haramidere and 0.940 for Alibey (areas of 38 and 124 km², estimated from the mapped channel network scaled to Ayamama's published area). The 2009 replay uses interpolated station rainfall, already an areal estimate, and is unchanged.

*Building-level stochastic results, 145,978 buildings (EUR 160 bn).*

| Catchment rainfall | AAL (EUR m) | 1-in-100 (EUR m) | 1-in-200 (EUR m) | 2009 replay return period |
|---|---:|---:|---:|---:|
| Point-scale, no ARF (v0.6) | 108.6 | 1,183 | 1,538 | about 23 years |
| FEH ARF (reference, v0.7) | 91.6 | 1,084 | 1,420 | about 28 years |
| WRF ARF (sensitivity) | 101.1 | 1,141 | 1,488 | – |

The ARF lowers the building-level AAL by 16 % and the 1-in-200 loss by 8 %; the effect is larger for frequent events because a small reduction in rainfall matters most close to the 40 mm stage threshold. The resulting return period is not comparable with the portfolio model's stylised scenario, which uses different rainfall (Section 6.1).

### 5.9 A regional reanalysis: CERRA-Land and a CERRA-driven WRF run (v0.8.0)

Two questions follow from Sections 5.1 and 5.8: does a finer reanalysis whose rainfall is corrected with gauges close the gap, and does a finer driving state help WRF place the 2009 storm?

**Data.** CERRA (Copernicus European Regional ReAnalysis) is produced with HARMONIE-ALADIN at 5.5 km with 3D-Var assimilation and ERA5 lateral boundaries. CERRA-Land adds the MESCAN daily precipitation analysis, which corrects CERRA's first guess with in-situ gauges. Daily CERRA-Land precipitation for 1985–2025 was read for the same Istanbul box from the Copernicus analysis-ready store (0.05° remapping, 18 × 41 cells; `scripts/download_cerra_land.py`) and compared with the dam gauges, the ARF and the Groundsource flood days (`scripts/cerra_land_vs_dams.py`). The CERRA-Land value is stored on the day its 24-hour window ends; shifting it by one day raises the daily correlation with the gauges from 0.22 to 0.75.

*Gauges, ERA5 and CERRA-Land (2011–2023 for the factors; 172 flood days with three or more reports).*

| Measure | Gauges | ERA5 | CERRA-Land |
|---|---:|---:|---:|
| Gauge/reanalysis factor, European side (90 % CI) | – | 1.69 (1.43–1.99) | 1.53 (1.31–1.81) |
| Gauge/reanalysis factor, Asian side (90 % CI) | – | 1.41 (1.11–1.78) | 1.08 (0.94–1.22) |
| 24 h ARF at 0.25° (FEH 0.908) | – | – | 0.971 |
| Flood days above 40 mm | 28.5 % | 6.4 % | 25.6 % |
| ROC AUC, flood days | 0.815 | 0.81 | 0.857 |
| 8–9 Sep 2009, Çatalca / Olimpiyat | 240 / 175 mm | – | about 94 / 52 mm |

![CERRA-Land against the dam gauges](../outputs/figures/cerra_land_vs_dams.png)

*Figure 12. Left: annual-maximum daily rainfall at the dams against CERRA-Land, 2011–2023. Right: 24-hour areal reduction factor computed from CERRA-Land at 0.25°.*

On the Asian side the CERRA-Land factor is consistent with 1; on the European side most of the gap remains, and CERRA-Land annual maxima rarely exceed 35 mm where gauges reach 100–178 mm. Its ARF of 0.971 shows a field smoother than real rainfall (effective resolution coarser than 5.5 km), and the 2009 convective core is still missed. Its flood-day skill is the highest, but the maximum of 738 cells is compared with seven dams, which favours it. A plausible cause of the European-side result is a low density of Thracian gauges in MESCAN; this could not be checked.

**CERRA-driven WRF.** The 2009 re-initialisation (8 Sep 12 UTC) was re-run with CERRA pressure-level analyses (21 levels, 1000–50 hPa, 3-hourly) above the surface and ERA5 surface and soil fields, all else as in Section 4 (`BC=cerra` in `wrf/02_run_case.sh`). On 9 September it gives 34.6 mm as the best value within 10 km of Olimpiyat (seven ERA5-driven members 17.9–31.1 mm; observed 175.2 mm), an Ayamama basin mean of 8.5 mm (3.0–11.3; about 150 observed) and a European-side median ratio of 0.37 (0.25–0.55). It is the wettest member (237 mm/day) but places the core over the Sea of Marmara (40.57° N, 28.38° E), near the southern edge of the 1 km domain.

![2009 ensemble with the CERRA member](../outputs/wrf/ensemble/ens_2009_members.png)

*Figure 13. 9 September 2009 rainfall in the 1 km domain: seven ERA5-driven members and the CERRA-driven run (red box: Ayamama).*

A finer driving state does not fix the location error of the stationary convective core. The error is systematic across physics, stochastic and boundary perturbations, which points to data assimilation (radar and gauges) rather than resolution as the next step. CERRA-Land is a better daily hazard input than ERA5 on the Asian side, not yet on the European side.

### 5.10 Storm location as a random variable: stochastic storm transposition (v0.9)

Sections 5.1 and 5.9 show that neither reanalysis nor convection-permitting WRF places Istanbul's convective cores: WRF gives their intensity but not their position. Stochastic storm transposition (SST; Wright et al. 2013, 2017, 2020) turns this from a weakness into an assumption: observed storms are moved at random across a region in which the rainfall climate is the same up to a scale factor, so the hazard at a site no longer depends on where past storms happened to fall.

**Is there an elevation effect to correct for?** Inside Istanbul, no: CERRA-Land median annual maxima do not follow the 30 m Copernicus DEM (Spearman 0.06, p = 0.42), nor does the six-storm WRF composite (0.07). They follow distance to the Black Sea: the northern strip is about 30 % wetter than the Marmara coast (`scripts/orography_check.py`). A gradient-boosting model of the location parameter of log-normal annual maxima on distance to the Black Sea, distance to the Sea of Marmara and 5 km mean elevation explains it with spatial-block cross-validated R² 0.90 (linear 0.69); the scale parameter is not predictable (R² below 0) and is held constant (`scripts/stochastic_rescaling.py`). At regional scale, storm centres cluster on the Istranca ridge and in Kocaeli–Sakarya, so orography matters for where storms form, not within the city.

**Catalogue.** CERRA-Land was read for a wider box (26.5–31.0° E, 40.3–42.2° N; 38 × 90 cells; `download_cerra_land.py --wide`). The catalogue holds the 410 largest non-overlapping storms of 1985–2025 (m = 10n, λ = 10 a year; 3 × 3-cell window mean; ±1 day separation; `scripts/cerra_storm_catalog.py`); October is the peak month and June–October holds 46 % of storms. In the hybrid catalogue, the five catalogue days with a WRF 1 km run (2009 with eight members drawn at random, 2011, 2015, 2016 and 2017) take the WRF field, averaged to the CERRA grid and summed over CERRA's 06–06 UTC window, inside the WRF domain (`scripts/wrf_hybrid_catalog.py`). Against the dam gauges WRF is not low: the ratio of sorted WRF to sorted gauge values over the seven dams is 1.08–1.13 for organised systems and 1.24–1.44 for convective ones (gauge values are annual maxima, so these are lower bounds).

**Transposition region.** The SLAM test (FitzGerald et al. 2026) compares the L-moments of composite annual maxima (5 × 5-cell blocks, 2,000 bootstrap samples, iterative Benjamini–Hochberg at q = 0.05) at each position with those at the target (`scripts/slam_istanbul.py`). Besides the full test we use a shape-only variant (L-CV, L-skewness, L-kurtosis), which tests homogeneity up to a scale factor, the assumption under which a rescaled storm may be moved. The European-side region is a narrow band along the Istranca–Black Sea–Istanbul axis (133 positions full, 146 shape-only); the Asian-side region grows from 97 to 404 positions when scale differences are allowed. The city domain is the union of the two shape-only regions (466 positions).

**Rescaling and gauge correction.** A moved storm is multiplied by exp(μ_target − μ_source), the ratio of the median annual maxima at target and source (index-ratio rescaling at the 2-year level, as Wright and Holman (2019) recommend; capped at 0.5–2 following the warning of Zhou et al. (2019)). CERRA parts are then corrected to gauge scale. The gauge/CERRA ratio grows with event size on the European side (regression of log ratio on the Gringorten normal score, slope 0.119, year-block bootstrap p = 0.009; Asian side 0.083, p = 0.057), so three versions are run: no correction, a fixed factor (ratio at the median: 1.47 European side, 1.04 Asian side) and a magnitude-dependent factor held within the range observed in 13 gauge years. WRF parts are not corrected. The rise of the ratio with event size is not a small-sample artefact: if gauge and CERRA annual maxima had the same shape, a slope this large would arise in 0.15 % of 10,000 simulations on the European side and 1.9 % on the Asian side. It is, however, fully explained by the larger spread of point rainfall: adding to CERRA the extra variability that each gauge shows reproduces it (mean simulated slope 0.14 and 0.13 against 0.12 and 0.08 observed; `scripts/gauge_ratio_null_test.py`). It is therefore the point-versus-cell scale effect, whose areal reduction grows with return period, rather than CERRA missing large storms in particular; for losses at point locations the magnitude-dependent factor is still the appropriate one.

**Rainfall frequency at the dams.** With per-dam regions (at least 100 positions) SST reproduces each CERRA-Land cell's own 41-year record (ratio 0.87–0.98 for 2–20-year events; `scripts/sst_frequency.py`). The 1-in-100 daily rainfall on the European side is 127–174 mm with the fixed factor and 156–213 mm with the magnitude-dependent one, against 133–151 mm in the main model: the gauge correction, not the transposition, carries most of the uncertainty.

*Portfolio losses, 50,000 years, EUR m (SST: largest event of the year; `scripts/sst_losses.py`).*

| Hazard | AAL | 1-in-100 | 1-in-200 | TVaR 99.5 % |
|---|---:|---:|---:|---:|
| Main model (ERA5 GEV, copula L = 40 km) | 1.19 | 16.7 | 21.9 | 39.8 |
| Main model, L = 66 km | 1.19 | 18.6 | 24.5 | 46.1 |
| SST, CERRA only, fixed factor | 1.85 | 19.4 | 22.7 | 25.7 |
| SST hybrid, fixed factor | 1.85 | 20.2 | 23.7 | 30.9 |
| SST hybrid, WRF scaled to the gauges, fixed factor | 1.78 | 19.5 | 22.6 | 25.8 |
| SST hybrid, magnitude-dependent factor | 3.52 | 30.1 | 34.3 | 39.9 |
| SST hybrid, no gauge correction | 0.39 | 7.0 | 9.2 | 20.3 |

![SST losses](../outputs/figures/sst_losses.png)

*Figure 14. Left: occurrence exceedance curves of the main model and of SST (thin lines: CERRA-only catalogue). Right: 1-in-200 loss for each hazard version.*

The two hazard structures agree on the 1-in-200 loss when the gauge correction is the same, and the agreement holds within sampling uncertainty: resampling the 41 catalogue years (50 resamples of 15,000 years) gives EUR 24.0 m with a 5–95 % range of 19.7–26.4 m, which contains the main model's 21.9 m (40 km) and 24.5 m (66 km); the AAL range is 1.6–2.8 m and TVaR 99.5 % 23.4–39.2 m (`scripts/sst_uncertainty_season.py`). The two are not independent, though: both are scaled to the same seven dam gauges (13 years), so the agreement shows that the result does not depend on how storms are arranged in space, not that the gauge scaling is right. The AAL is about 55 % higher under SST, because about two storms a year exceed the 70 mm drainage threshold somewhere in the portfolio, while the main model has one event a year. The main model has the heavier tail: SST is bounded by the largest storm in a 41-year catalogue (Dilshan et al. 2026b report the same saturation), whereas the GEV tail runs up to the 400 mm cap. The hybrid catalogue is a sensitivity test, not a better estimate: the five WRF days were chosen because they were notable, WRF exceeds the gauges on them, and they make up 1.2 % of the catalogue. Their storms add to the tail (TVaR +20 %) only if their intensity is taken at face value; scaled to the gauges their effect disappears. The between-year correlation length of annual maxima is 66 km in CERRA-Land, against the 40 km of the main model; this raises the main model's 1-in-200 loss by 12 % and is a sensitivity, since CERRA's analysis smooths rainfall.

**Seasons.** Warm-season storms (May–October, mostly convective; 178 storms, 4.3 a year) and cold-season storms (November–April, mostly frontal and cyclonic; 232 storms, 5.7 a year) were run as separate catalogues. They give similar 1-in-200 losses on their own (EUR 20.4 m and 20.8 m), the warm season 55 % of the AAL and the larger TVaR (28.7 against 24.7 m): convective storms shape the extreme tail, frontal storms the frequent losses, and neither can be left out. Storm counts per year are close to Poisson (index of dispersion 1.16; Zhou et al. 2019 keep Poisson at 1.33).

Two checks support the hybrid design. Left in place, no WRF member of 2009 puts more than 44 mm on the portfolio (about 240 mm fell at Çatalca): the model has the intensity but not the position, which SST supplies at random. The October 2026 storm, after the end of CERRA-Land and outside the catalogue, gives EUR 12.7 m in place, about a 1-in-30-year loss on the hybrid curve.

**What is new, and what is not.** SST, model-based catalogues and climatological rescaling are established (Wright et al. 2020; Yu et al. 2020; Dilshan et al. 2026a). To our knowledge (searches found none) this is the first SST-based hazard and loss estimate for Türkiye; it combines a gauge-corrected reanalysis catalogue with event-based 1 km WRF structure instead of a long convection-permitting climate run, learns the rescaling field with machine learning, justifies the region with SLAM, including a shape-only variant, and corrects to gauge scale with a magnitude-dependent factor, showing that its magnitude dependence is the point-versus-cell scale effect. Open points: SLAM was run with 2,000 bootstrap samples (FitzGerald et al. use 10,000), so positions at the edge of the regions may change; the false-rejection rate of the shape-only variant has not been simulated; and the SST hazard is not yet used in the main model and the simulator.

### 5.11 Can news reports map drainage capacity? (v0.9)

Section 5.7 showed that reported floods concentrate in the dense centre, where the HAND flood zones see little risk: surface water overwhelms drainage away from streams. The portfolio model uses one drainage capacity everywhere (70 mm/day in flood-prone zones). We asked whether reports and open surface data can replace it with a map.

**Data.** For the 248 CERRA-Land cells in the province we derived the built-up, tree, open-land and water shares (ESA WorldCover 2021, 10 m), built-up surface and residents (GHSL 2020, about 100 m), elevation, slope and closed depressions (Copernicus DEM, priority-flood filling, lakes and reservoirs excluded) (`scripts/surface_features.py`). Groundsource reports localised to 50 km² or less (2,419 reports, 747 report days, 2001–2025) were placed on the nearest cell.

**Method.** For each of the 37 cells with at least 15 report days, a hinge-logistic model links the daily probability of a report to CERRA-Land rain, logit p = a + s·max(0, R − T). The intercept a absorbs how often a place is reported at all (population, media attention); T, found by profile likelihood, would be the effective drainage threshold. Gradient boosting would then map T to surface features (`scripts/surface_water_ml.py`).

**Result: not identifiable.** Report rates rise smoothly from 0.5 mm (twice the dry-day rate) to about 50 times the dry-day rate above 40 mm, with no step; T sits at the lower bound of the search (10 mm) in 31 of 37 cells, and 17 % of report days have less than 2 mm anywhere in the city (non-rain causes or date errors). A threshold-free measure, the ratio of report rates on days with at least 15 mm and with less than 5 mm (mean 16), varies between cells more than chance (variance 2.4 times the sampling variance) but is highest in rural cells, where dry-day reports are rare, and surface features do not predict it out of sample (spatial-block CV R² −0.01). Built-up share, built-up surface and population are almost the same map at this scale (Spearman 0.97–0.98), so reporting bias cannot be separated from imperviousness by adding covariates.

**Could the method find a threshold?** A power test injects known thresholds (20–60 mm) into synthetic reports on the same 37 cells, rain days and dry-day report rates (`scripts/surface_water_power_test.py`, five replicates). Even when the threshold acts on the very rain the model sees, only 32 % of thresholds are recovered within 10 mm (correlation 0.26); with news-date errors or local rain differing from the 5.5 km cell, recovery falls further (25–29 %, correlation −0.09 to 0.22). With about 25 report days per cell the method cannot map thresholds, so the negative result is not evidence that thresholds do not exist. The pile-up of estimates on the lower bound, however, is not what thresholds of 20–60 mm would produce (6–18 % on the bound in the simulations against 84 % observed): the reports respond to small amounts of rain, as nuisance flooding (ponding, traffic) would. Reports also grow over time (Groundsource has localised Istanbul reports from 2009, and about five times more report days per year after 2017), which the model's constant baseline does not follow.

**Sub-daily rain does not help.** The test was repeated with GPM IMERG Final half-hourly rainfall (0.1°, 2001–2023, V06; NOAA's open ERDDAP copy, `scripts/download_imerg.py`), reading for each cell the largest 30 min, 1 h and 3 h rain of the report day and the day before (`scripts/surface_water_imerg.py`). CERRA-Land's daily total still separates reported flood days best (ROC AUC 0.78 for cell-days and 0.72 for city days; IMERG daily 0.76 and 0.70, largest 1 h 0.76 and 0.68, largest 30 min 0.75 and 0.67), report rates still rise without a step (threshold on the lower bound in 30–36 of 37 cells), and surface features still do not predict the differences between cells (spatial-block CV R² −0.22 to 0.06). The time step is therefore not the main limit: the reports themselves (dates, places, non-rain causes) and rainfall at 5–10 km are.

**Consequence.** The fixed drainage capacity is kept, and no ML-derived map is used. Daily 5.5 km rainfall cannot resolve the short convective bursts that overwhelm neighbourhood drainage (Section 5.9), and news dates are noisy. The test needs hourly rainfall at street scale (AKOM gauges, radar), complaints coded by cause, or observed flood extent (Sentinel-1).

## 6. Discussion

### 6.1 Coarse rainfall data and urban flash floods

The ERA5 result agrees with the forecasting literature: coarse or smoothed rainfall misses the convective core that drives urban flash floods. For the same 2009 event, Yucel (2015) found that radar and WRF rainfall produced only a 25-year flood on the Ayamama, while gauge rainfall produced a flood above the 500-year level. Here, ERA5 at 0.25° shows 28 mm where Olimpiyat measured 175 mm. Studies with WRF-Hydro reach the same conclusion: streamflow skill depends first on where and how much rain the atmospheric model places (Yucel et al., 2015a).

The underestimate is not specific to Istanbul. Lavers et al. (2022) found that ERA5 does not reproduce the highest observed daily totals although it generally places them correctly, and Lavers et al. (2024) proposed an improved daily estimate from the reanalysis. ECMWF's ecPoint post-processing (Hewson and Pillosu, 2021) turns ERA5 into point-scale rainfall distributions and, against twenty years of gauges worldwide, recovers both small and extreme totals (Pillosu et al., 2026). What this study adds is local: it splits the Istanbul gap into a scale part (1.10 for daily, 1.5–1.7 for hourly rainfall; the corresponding areal reduction factors, 0.906–0.908 at 24 h and about 0.58–0.68 at 1 h, are close to the fixed values of 0.89 and 0.64 that Green et al. (2026) applied to ERA5) and a residual ERA5 error (1.53 on the European side), and carries both into a loss model. ERA5-ecPoint may already close much of this gap without local gauges; until it has been scored on the same cases as the local correction, the local correction cannot be said to improve on it. That comparison is fixed in advance as hypothesis H4 of `CONFIRMATION_PLAN.md`. An independent ERA5-based product gives the same picture (`scripts/pxr_comparison.py`): PXR-4 (ERA5 1979–2018, a GEV fit with a fixed shape and power-law scaling of location and scale with duration; Courty et al., 2019) has a 24 h median annual maximum within −7 % to +3 % of this study's ERA5 fixed-day medians over the 32 cells (5th–95th percentile; median ratio 0.99). The dam gauges exceed it by a median factor of 1.47 across the seven dams (1.18–1.95), and still by 1.30 after dividing PXR by the 24 h areal reduction factor of 0.89 used by Green et al. (2026). The gauges cover 2011–2023 and PXR 1979–2018, so part of the difference from the matched-period ratio (1.36 for the median) is the period. The gap is therefore not an artefact of how this study extracted ERA5, and a fixed literature ARF does not close it.

The portfolio model's 2009-style scenario must not be read as the return period of the 2009 flood. Its rainfall is set by hand: 230 mm over the Ayamama column, 180 mm to the west, 120 mm on the rest of the European side and 40 mm on the Asian side, each value filling whole ERA5 cells. Replacing it with the 18 station totals of 2009 changes the result completely (`scripts/scenario_2009_check.py`):

| Rainfall for the reference portfolio | Highest value (mm) | Loss (EUR m) | Return period on the reference curve | Ten other portfolios |
| --- | --- | --- | --- | --- |
| Stylised, hand-set field | 230 | 35.5 | ≈ 1-in-680 years | 570–1,250 |
| Wettest station in each cell | 204 | 16.2 | ≈ 1-in-94 years | 92–164 |
| Stations interpolated to each insured location | 170 | 3.5 | ≈ 1-in-10 years | – |
| Stations interpolated to the cell centres | 126 | 0.7 | ≈ 1-in-5 years | 3–6 |

The wettest-station field spreads a point maximum over a whole cell and so leans high; interpolation smooths the storm core and leans low. On observed rainfall the portfolio model therefore places 2009 somewhere between about 1-in-5 and 1-in-94 years, and the 1-in-680 figure describes a harsher, hypothetical storm. It gives no support to, and takes none from, the gauge-based estimate of a peak flow above the 500-year flood on the Ayamama (Yucel, 2015), which refers to discharge in one catchment and not to a portfolio loss.

For insurance, this matters more than any other assumption, as Sampson et al. (2014) also found for Dublin with ERA-Interim. A model built on raw reanalysis would set a technical premium about 12 times too low and a flood capital charge about 4 times too low (AAL EUR 0.10 m against 1.19 m, 1-in-200 loss 5.2 m against 21.9 m). Global reanalysis is a sound backbone for an event set, but for urban flash flood it has to be calibrated to local stations.

The same comparison across rainfall inputs, in the spirit of Sampson et al. (2014), who drove one Dublin model with four rainfall datasets, shows that the correction matters more than the dataset (`scripts/loss_by_rainfall_input.py`, illustrative portfolio, sensitivities only):

| Rainfall input | AAL (EUR m) | 1-in-200 loss (EUR m) |
| --- | --- | --- |
| ERA5, uncorrected | 0.10 | 5.3 |
| ERA5 × zonal gauge factors (reference) | 1.19 | 21.9 |
| CERRA-Land storm transposition, uncorrected | 0.27 | 7.7 |
| CERRA-Land storm transposition × fixed gauge factor | 2.08 | 25.3 |
| CERRA-Land storm transposition × magnitude-dependent gauge factor | 4.22 | 39.6 |

Uncorrected, the finer regional reanalysis raises the 1-in-200 loss only from 5.3 to 7.7 m; with the same gauge correction the two datasets agree (21.9 and 25.3 m), and the form of the correction moves the loss by a further factor of about 1.6. A run driven by the gauges alone is not possible, because seven gauges with 13 years cannot carry a city-wide event set.

### 6.2 Where WRF and WRF-Hydro fit

The statistical event set and the dynamical models answer different questions, and they complement each other.

| Approach | Strength | Limitation for insurance use |
| --- | --- | --- |
| WRF at 1–3 km (Çağlar et al., 2011; Dönmez et al., 2023; Önol et al., 2026) | Resolves convection, urban effects and future extremes | One event or a few seasons; too costly for 10,000 years |
| WRF-Hydro (Gochis et al., 2020; Yucel et al., 2015a) | Physically based runoff and channel routing | Needs calibration data; still event-based |
| SWMM / HEC-RAS on Ayamama (Gülbaz et al., 2019) | Reproduces local depths, including culvert blockage | One catchment, one event |
| This model (ERA5 + GEV + HAND) | 10,000 years, EP curve, AAL, 1-in-200, any portfolio | Rainfall-to-depth proxy; no routing |

A natural next step joins them. Convection-permitting WRF runs, or WRF-Hydro discharges, can calibrate the rainfall–stage relation for each catchment. The stochastic engine then carries that physics into 10,000 years of losses. The future-climate WRF results of Önol et al. (2026), with maximum 24-hour rainfall rising from 210 mm to 290–435 mm, suggest that the +7 %/°C scaling used here is conservative.

### 6.3 Limitations

- **Rainfall–depth proxy.** There is no hydraulic routing, river or coastal flooding, or flood defences. The Çobançeşme blockage (13.75 m) cannot be reproduced.
- **Daily, not hourly, rainfall.** Flash floods respond to hourly intensity; MGM recorded 90 mm in one hour on 9 September 2009 (Gülbaz et al., 2019). Daily totals mix short convective bursts with long frontal rain. An hourly hazard would need its own correction: the point/cell scale effect alone is 1.5–1.7 for one hour (Section 5.8).
- **One event per year.** The event set holds one dominant event per year, so occurrence and aggregate exceedance curves coincide.
- **One factor per zone.** One factor per side of the Bosphorus is applied to all return periods, though the gauge/ERA5 ratio rises from 1.30 to 1.84 between the 25th and 75th percentiles of the annual maxima (Section 5.1). It rests on 7 gauges and 13 years; its interval is wide (European side 1.43–1.99) and is carried into the ensemble. Quantile mapping with full MGM and AKOM series would correct each part of the distribution separately.
- **Building-level frequency.** The building module drives river stage with catchment-average rainfall, while the bias-corrected event set is point-scale. v0.7 applies a daily areal reduction factor per catchment (Section 5.8); the 2009 replay moves from about 1-in-23 to about 1-in-28 years there, within the 1-in-5 to 1-in-94 range the portfolio model gives for the 2009 station totals (Section 6.1).
- **Calibration and validation share one event.** The rainfall–stage coefficient was tuned to the 2009 Ayamama depths, so the same event cannot also serve as independent validation.
- **Exposure data.** The portfolio is illustrative. OpenStreetMap building coverage has gaps in parts of Bağcılar and Bahçelievler, and the DEM is a surface model that includes roofs and trees.

### 6.4 Validation scorecard

Read as a model-validation review, the model is fit for portfolio steering and scenario analysis, but not yet for pricing individual risks or for an internal-model capital figure.

| Component | Evidence available | Status | Main gap |
| --- | --- | --- | --- |
| Rainfall frequency | 76-year ERA5, regional GEV; matched-period factors from 7 dam gauges, 91 dam-years | Partly validated | One factor per zone; 13 years; no full station series |
| Point vs areal rainfall | FEH formula and 1 km WRF, six storms; agree within 0.002 for daily rainfall | Validated for daily rainfall | Hourly ARF from observations; dense gauge network |
| Spatial dependence | 40 km correlation length from 2009 radar (22 km) and dam gauges (34–51 km) | Partly validated | One radar event; more radar storms |
| 2009 rainfall footprint | 18 station totals, interpolated (building-level replay only) | Observed input, not a validation | Interpolation smooths the core; hourly intensity not used; the portfolio scenario is stylised |
| Rainfall → water depth | 2009 Ayamama depths (Gülbaz et al., 2019) | Calibrated, not independently validated | A second, independent event |
| Depth → damage | JRC European curves | Not validated for Turkey | Turkish claims data |
| Exposure | Illustrative book; OSM buildings | Not representative of a real book | Insurer data; OSM gaps |
| Financial terms | Location deductible and limit | Simplified | Policy and reinsurance structures |
| Event loss vs history | 2009: EUR 551 m modelled (building level) vs USD 70–175 m reported | Three to eight times higher (nominal; currency and price level not converted) | Valuation of buildings; conversion to one currency and price year; insured-loss data from the insurance industry |
| Flood occurrence | 2,772 news-derived flood reports, 2009–2024 (Groundsource) | Partly validated: ERA5 ranks flood days well (AUC 0.81) but under-states their rainfall | Reports, not depths; news coverage bias |
| Flood location | Same reports by district, 2009–2025 | Not matched (Spearman 0.01; −0.38 per unit of insured value): central districts flood without low-lying land | Drainage capacity; surface-water flooding |

### 6.5 Recommendations

**For underwriting, accumulation and capital:**

1. **Calibrate before pricing.** Do not price Istanbul flash flood on raw reanalysis; calibrate rainfall to MGM and municipal (AKOM) gauges.
2. **Capture flood-zone attributes at the point of sale.** Exposure detail moves the 1-in-200 loss by up to 90 %. Ground-floor height, basement use and distance to the nearest stream should be captured at underwriting.
3. **Control accumulation along stream corridors.** Corridors such as Ayamama, Kağıthane and Haramidere concentrate depth; zonal sums insured should be monitored there.
4. **Report capital as a range.** Present the 1-in-200 loss with its uncertainty band (here EUR 21–54 m) and use TVaR alongside VaR in the ORSA.
5. **Load for climate trend.** A +2.5 °C climate roughly doubles the AAL; pricing and reinsurance purchase should include a trend loading.
6. **Recognise infrastructure risk.** The Çobançeşme depth came from a blocked culvert. Culvert maintenance and drainage upgrades are risk-mitigation levers worth reflecting in pricing.

**For model development, in priority order:**

1. Quantile mapping with full MGM and AKOM daily and hourly series, replacing one factor per zone.
2. Areal reduction factors from a dense gauge or radar network for Istanbul, replacing the UK formula, and hourly factors for an hourly hazard (daily catchment ARF added in v0.7, Section 5.8).
3. A rainfall–stage relation calibrated per catchment with WRF-Hydro or a 2D hydraulic model, tested on a second, independent event.
4. Hourly intensity in the hazard, as flash floods respond to sub-daily rainfall.
5. Damage curves calibrated with Turkish claims data.
6. An independent engine check in Oasis LMF and CLIMADA, using the exported files.
7. ML bias correction trained on many more stations (Section 5.6), then ML emulators of the flood-depth and WRF steps.
8. Surface-water flooding in the dense centre (Section 5.7): a drainage-capacity term or 2D surface flow on a finer DEM, and an ML classifier of flood occurrence trained on reported floods.

## 7. Conclusions and future work

An open catastrophe model built from ERA5, OpenStreetMap and the Copernicus DEM produces insurance-grade flood metrics for Istanbul, provided the rainfall is calibrated to local stations.

1. Mean annual-maximum daily rainfall at dam gauges is 1.69 times ERA5 on the European side and 1.41 times on the Asian side. About 1.10 of that is the point-versus-cell scale and the rest ERA5's own error (Section 5.8). Without correction, the AAL is understated about 12 times and the 1-in-200 loss about 4 times.
2. With these factors, the reference run of the illustrative EUR 5 bn portfolio has an AAL of EUR 1.19 m (0.24 ‰) and a 1-in-200 loss of EUR 21.9 m (0.44 %); the ensemble's central 1-in-200 loss is EUR 34 m (90 % range 21–54 m).
3. The 2009 replay gives an Ayamama stage of 1.89 m, within the published 0.85–2.19 m, and depths with a mean absolute error of 0.40 m. This is the calibration event, and a constant depth does almost as well (0.51 m). The modelled loss is three to eight times the reported one in nominal terms. The portfolio model's 1-in-680-year scenario is a stylised storm, not the 2009 flood.
4. A +2.5 °C climate raises the AAL by 119 % and the 1-in-200 loss by 49 %.
5. The ERA5 correction, exposure detail and drainage dominate the uncertainty; the model uncertainty is about 40 times the Monte Carlo error of 50,000 years.
6. Reported floods (Section 5.7) confirm that ERA5 under-states flood-day rainfall, and show that the model misses surface-water flooding in the dense centre.
7. The gauge-corrected 5.5 km CERRA-Land reanalysis removes the bias on the Asian side (factor 1.08) but not on the European side (1.53), and a CERRA-driven WRF run still misplaces the 2009 convective core (Section 5.9).

**Future work:**

- [ ] Quantile mapping with full MGM daily series; test ERA5-Land at 0.1°
- [x] Test the gauge-corrected CERRA-Land reanalysis and a CERRA-driven WRF run (v0.8.0, Section 5.9)
- [ ] WRF boundary ensemble with NCEP FNL; radar and gauge data assimilation (WRFDA) for convective storms
- [x] Areal reduction factor for catchment rainfall in the building module (v0.7, Section 5.8)
- [ ] Istanbul areal reduction factors from AKOM gauges or radar; hourly ARF for an hourly hazard
- [ ] Calibrate the rainfall–stage relation with WRF or WRF-Hydro discharges for Ayamama and Kağıthane
- [ ] Fill OSM building gaps with open building-footprint datasets
- [ ] Run the exported files in Oasis LMF and cross-check in CLIMADA
- [ ] Retrain the ML correction (Section 5.6) on IBB/AKOM automatic weather stations; add ML emulators for flood depth and WRF storm footprints
- [ ] Compare ERA5-ecPoint (point-scale post-processing of ERA5) with the dam gauges
- [ ] Represent surface-water flooding in the dense centre (drainage capacity, finer DEM); train a flood-occurrence classifier on Groundsource reports
- [ ] Add a heatwave module from ERA5 2 m temperature

## References

- Aznar-Siguan, G., Bresch, D.N. (2019). CLIMADA v1: a global weather and climate risk assessment platform. *Geoscientific Model Development*, 12(7), 3085–3097. [doi:10.5194/gmd-12-3085-2019](https://doi.org/10.5194/gmd-12-3085-2019)
- Baran, S., Nemoda, D. (2016). Censored and shifted gamma distribution based EMOS model for probabilistic quantitative precipitation forecasting. *Environmetrics*, 27(5), 280–292. [doi:10.1002/env.2391](https://doi.org/10.1002/env.2391)
- Bell, F.C. (1976). *The areal reduction factor in rainfall frequency estimation.* Institute of Hydrology Report No. 35, Wallingford. [NORA](https://nora.nerc.ac.uk/id/eprint/5751/)
- Benjamini, Y., Hochberg, Y. (1995). Controlling the false discovery rate: a practical and powerful approach to multiple testing. *Journal of the Royal Statistical Society B*, 57(1), 289–300. [doi:10.1111/j.2517-6161.1995.tb02031.x](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x)
- Çağlar, F., Tan, E., Unal, Y.S. (2011). A high resolution flash flood event simulation in Istanbul using the WRF model. *Geophysical Research Abstracts*, 13, EGU2011-8015. [Abstract](https://meetingorganizer.copernicus.org/EGU2011/EGU2011-8015.pdf)
- Cameron, A.C., Gelbach, J.B., Miller, D.L. (2008). Bootstrap-based improvements for inference with clustered errors. *Review of Economics and Statistics*, 90(3), 414–427. [doi:10.1162/rest.90.3.414](https://doi.org/10.1162/rest.90.3.414)
- Cannon, A.J., Sobie, S.R., Murdock, T.Q. (2015). Bias correction of GCM precipitation by quantile mapping: How well do methods preserve changes in quantiles and extremes? *Journal of Climate*, 28(17), 6938–6959. [doi:10.1175/JCLI-D-14-00754.1](https://doi.org/10.1175/JCLI-D-14-00754.1)
- Chancibault, K., Anquetin, S., Ducrocq, V., Saulnier, G.-M. (2006). Hydrological evaluation of high-resolution precipitation forecasts of the Gard flash-flood event (8–9 September 2002). *Quarterly Journal of the Royal Meteorological Society*, 132, 1091–1117. [doi:10.1256/qj.04.164](https://doi.org/10.1256/qj.04.164)
- Chi, M.-H., Chen, C.-J., Kao, S.-C., Liu, J.-J. (2025). Exploring flood predictability in Taiwan through coupled atmospheric–hydrological and high-performance hydrodynamic models. *Journal of Hydrometeorology*, June 2025, 801 ff. [doi:10.1175/JHM-D-24-0126.1](https://doi.org/10.1175/JHM-D-24-0126.1)
- Copernicus DEM GLO-30 (COP-DEM\_GLO-30-DGED). European Space Agency, Copernicus Programme. [doi:10.5270/ESA-c5d3d65](https://doi.org/10.5270/ESA-c5d3d65)
- Courty, L.G., Wilby, R.L., Hillier, J.K., Slater, L.J. (2019). Intensity-duration-frequency curves at the global scale. *Environmental Research Letters*, 14(8), 084045. [doi:10.1088/1748-9326/ab370a](https://doi.org/10.1088/1748-9326/ab370a) (not read in full)
- Diebold, F.X., Mariano, R.S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics*, 13(3), 253–263. [doi:10.1080/07350015.1995.10524599](https://doi.org/10.1080/07350015.1995.10524599)
- Dilshan, W., Hiraga, Y., Wright, D.B. (2026a). Scaling of extreme precipitation with warming revealed by stochastic storm transposition of large ensemble regional climate simulations. *Journal of Hydrology*, 136962. [doi:10.1016/j.jhydrol.2026.136962](https://doi.org/10.1016/j.jhydrol.2026.136962)
- Dilshan, W., Hiraga, Y., Wright, D.B. (2026b). Rainfall frequency analysis to estimate probable maximum precipitation using stochastic storm transposition with radar–rain gauge data in Japan. *Journal of Flood Risk Management*, 19, e70251. [doi:10.1111/jfr3.70251](https://doi.org/10.1111/jfr3.70251)
- Dönmez, K., Dönmez, B., Diren-Üstün, D.H., Ünal, Y. (2023). Boundary-dependent urban impacts on timing, pattern, and magnitude of heavy rainfall in Istanbul. *Atmospheric Research*, 286, 106681. [doi:10.1016/j.atmosres.2023.106681](https://doi.org/10.1016/j.atmosres.2023.106681)
- EIOPA (2022). *Application guidance on running climate change materiality assessment and using climate change scenarios in the ORSA.* European Insurance and Occupational Pensions Authority, 2 August 2022. [EIOPA page](https://www.eiopa.europa.eu/publications/application-guidance-climate-change-materiality-assessments-and-climate-change-scenarios-orsa_en)
- FitzGerald, B., Wright, D., Yan, L., Dietrich, A.H., Sebastian, A. (2026). An L-moments-based hypothesis test to identify homogeneous storm transposition regions. *Journal of Hydrology*, 675, 135617. [doi:10.1016/j.jhydrol.2026.135617](https://doi.org/10.1016/j.jhydrol.2026.135617)
- geoBoundaries (2023). Türkiye ADM2 boundaries, gbOpen, CC BY 4.0. Runfola, D. et al. (2020), geoBoundaries: a global database of political administrative boundaries, *PLOS ONE*, 15(4), e0231866. [doi:10.1371/journal.pone.0231866](https://doi.org/10.1371/journal.pone.0231866)
- Givati, A., Gochis, D., Rummler, T., Kunstmann, H. (2016). Comparing one-way and two-way coupled hydrometeorological forecasting systems for flood forecasting in the Mediterranean region. *Hydrology*, 3, 19. [doi:10.3390/hydrology3020019](https://doi.org/10.3390/hydrology3020019)
- Gneiting, T., Raftery, A.E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the American Statistical Association*, 102(477), 359–378. [doi:10.1198/016214506000001437](https://doi.org/10.1198/016214506000001437)
- Gneiting, T., Ranjan, R. (2011). Comparing density forecasts using threshold- and quantile-weighted scoring rules. *Journal of Business & Economic Statistics*, 29(3), 411–422. [doi:10.1198/jbes.2010.08110](https://doi.org/10.1198/jbes.2010.08110)
- Gochis, D.J., Barlage, M., Cabell, R., et al. (2020). *The WRF-Hydro modeling system technical description (Version 5.1.1).* NCAR Technical Note, 107 pp. Source code: [doi:10.5281/zenodo.3625238](https://doi.org/10.5281/zenodo.3625238)
- Google Research (2026). *Groundsource: a global dataset of flood events from news.* Zenodo, CC BY 4.0. [doi:10.5281/zenodo.18647054](https://doi.org/10.5281/zenodo.18647054)
- Green, A.C., Guerreiro, S.B., Fowler, H.J. (2026). Global intensity-duration-frequency curves based on observed sub-daily rainfall (GSDR-IDF). *Scientific Data*, 13, 455. [doi:10.1038/s41597-026-06858-4](https://doi.org/10.1038/s41597-026-06858-4)
- Gülbaz, S., Kazezyılmaz-Alhan, C.M., Bahçeçi, A., Boyraz, U. (2019). Flood modeling of Ayamama River watershed in Istanbul, Turkey. *Journal of Hydrologic Engineering*, 24(1), 05018026. [doi:10.1061/(ASCE)HE.1943-5584.0001730](<https://doi.org/10.1061/(ASCE)HE.1943-5584.0001730>)
- Haiden, T., Dahoui, M., Ingleby, B., de Rosnay, P., Prates, C., Kuscu, E., Hewson, T., Isaksen, L., Richardson, D., Zuo, H., Jones, L. (2018). Use of in situ surface observations at ECMWF. *ECMWF Technical Memorandum* 834. [doi:10.21957/dj9lpy4wa](https://doi.org/10.21957/dj9lpy4wa)
- Hally, A., Caumont, O., Garrote, L., et al. (2015). Hydrometeorological multi-model ensemble simulations of the 4 November 2011 flash flood event in Genoa, Italy, in the framework of the DRIHM project. *Natural Hazards and Earth System Sciences*, 15, 537–555. [doi:10.5194/nhess-15-537-2015](https://doi.org/10.5194/nhess-15-537-2015)
- Henzi, A., Ziegel, J.F., Gneiting, T. (2021). Isotonic distributional regression. *Journal of the Royal Statistical Society B*, 83(5), 963–993. [doi:10.1111/rssb.12450](https://doi.org/10.1111/rssb.12450)
- Hersbach, H., Bell, B., Berrisford, P., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146(730), 1999–2049. [doi:10.1002/qj.3803](https://doi.org/10.1002/qj.3803)
- Hewson, T.D., Pillosu, F.M. (2021). A low-cost post-processing technique improves weather forecasts around the world. *Communications Earth & Environment*, 2, 132. [doi:10.1038/s43247-021-00185-9](https://doi.org/10.1038/s43247-021-00185-9)
- Hosking, J.R.M. (1990). L-moments: analysis and estimation of distributions using linear combinations of order statistics. *Journal of the Royal Statistical Society B*, 52(1), 105–124. [doi:10.1111/j.2517-6161.1990.tb01775.x](https://doi.org/10.1111/j.2517-6161.1990.tb01775.x)
- Hosking, J.R.M., Wallis, J.R. (1997). *Regional Frequency Analysis: An Approach Based on L-Moments.* Cambridge University Press. [doi:10.1017/CBO9780511529443](https://doi.org/10.1017/CBO9780511529443)
- Huizinga, J., de Moel, H., Szewczyk, W. (2017). *Global flood depth-damage functions: methodology and the database with guidelines.* JRC Technical Report EUR 28552 EN. [doi:10.2760/16510](https://doi.org/10.2760/16510)
- İBB – İstanbul Büyükşehir Belediyesi (2026). Statement of 15 October 2026: AKOM Meteoroloji station totals for the 13–15 October storm. Full text reproduced by ForInvest ([link](https://www.foreks.com/haber/detay/6ad0b9d0390e6a39236ff436/FRKS/tr/ibb-istanbul-da-son-84-yilin-en-yuksek-yagis-rekoruna-ulasildi-15-10-26/)) and Evrensel/ANKA ([link](https://www.evrensel.net/haber/6005085/son-84-yilin-en-yuksek-seviyesi-istanbula-aylik-toplam-yagisin-4-kati-bir-gunde-dustu)). Press copies of an official statement; the original AKOM records are not public.
- İpek Şenbek, M.C., Kadıoğlu, M., Tan, E. (2026). Synoptic drivers of extreme precipitation in the western Black Sea region: a cluster-based classification (1995–2024). *Theoretical and Applied Climatology*, 157(9), 598. [doi:10.1007/s00704-026-06527-x](https://doi.org/10.1007/s00704-026-06527-x)
- İstanbul Valiliği (2026). Statement of 14 October 2026 on emergency calls and flooding reports. Anadolu Ajansı wire ([link](https://www.foreks.com/haber/detay/6acfc24524008d7d43743184/AA/tr/istanbul-da-saganak-nedeniyle-2-bin-518-ihbar-yapildi-14-10-26/)).
- Jordan, A., Krüger, F., Lerch, S. (2019). Evaluating probabilistic forecasts with scoringRules. *Journal of Statistical Software*, 90(12). [doi:10.18637/jss.v090.i12](https://doi.org/10.18637/jss.v090.i12)
- Keers, J.F., Wescott, P. (1977). *A computer-based model for design rainfall in the United Kingdom.* Meteorological Office Scientific Paper No. 36. HMSO, London.
- Kim, M., Chang, E.-C., Oh, S.-G., Choi, S. (2026). Diagnostic method of inundation using a dynamical hydrological model. *Journal of Hydrology: Regional Studies*, 65, 103391. [doi:10.1016/j.ejrh.2026.103391](https://doi.org/10.1016/j.ejrh.2026.103391)
- Kjeldsen, T.R. (2007). *The revitalised FSR/FEH rainfall-runoff method.* Flood Estimation Handbook Supplementary Report No. 1. Centre for Ecology & Hydrology, Wallingford. [NORA](https://nora.nerc.ac.uk/id/eprint/2637/)
- Kobold, M., Brilly, M. (2006). The use of HBV model for flash flood forecasting. *Natural Hazards and Earth System Sciences*, 6, 407–417. [doi:10.5194/nhess-6-407-2006](https://doi.org/10.5194/nhess-6-407-2006)
- Lavers, D.A., Hersbach, H., Rodwell, M.J., Simmons, A. (2024). An improved estimate of daily precipitation from the ERA5 reanalysis. *Atmospheric Science Letters*, 25(3), e1200. [doi:10.1002/asl.1200](https://doi.org/10.1002/asl.1200)
- Lavers, D.A., Simmons, A., Vamborg, F., Rodwell, M.J. (2022). An evaluation of ERA5 precipitation for climate monitoring. *Quarterly Journal of the Royal Meteorological Society*, 148(748), 3152–3165. [doi:10.1002/qj.4351](https://doi.org/10.1002/qj.4351)
- Lenderink, G., van Meijgaard, E. (2008). Increase in hourly precipitation extremes beyond expectations from temperature changes. *Nature Geoscience*, 1(8), 511–514. [doi:10.1038/ngeo262](https://doi.org/10.1038/ngeo262)
- Lerch, S., Thorarinsdottir, T.L., Ravazzolo, F., Gneiting, T. (2017). Forecaster's dilemma: Extreme events and forecast evaluation. *Statistical Science*, 32(1), 106–127. [doi:10.1214/16-STS588](https://doi.org/10.1214/16-STS588)
- Meinshausen, N. (2006). Quantile regression forests. *Journal of Machine Learning Research*, 7, 983–999. [jmlr.org/papers/v7/meinshausen06a.html](https://jmlr.org/papers/v7/meinshausen06a.html)
- Meyer, H., Pebesma, E. (2021). Predicting into unknown space? Estimating the area of applicability of spatial prediction models. *Methods in Ecology and Evolution*, 12(9), 1620–1633. [doi:10.1111/2041-210X.13650](https://doi.org/10.1111/2041-210X.13650)
- MGM – Meteoroloji Genel Müdürlüğü (2026). İstanbul'da Afet Koordinasyon Toplantısı Düzenlendi. Press release, 15 October 2026. [https://www.mgm.gov.tr/FILES/Haberler/2026/15-10-afet.pdf](https://www.mgm.gov.tr/FILES/Haberler/2026/15-10-afet.pdf). October 2026 areal precipitation report: [https://mgm.gov.tr/veridegerlendirme/yagis-raporu.aspx?b=a](https://mgm.gov.tr/veridegerlendirme/yagis-raporu.aspx?b=a).
- MGM, Turkish State Meteorological Service. Official climate statistics, Istanbul (station daily rainfall records). [mgm.gov.tr](https://www.mgm.gov.tr/Veridegerlendirme/il-ve-ilceler-istatistik.aspx?m=ISTANBUL)
- Mitchell-Wallace, K., Jones, M., Hillier, J., Foote, M. (2017). *Natural Catastrophe Risk Management and Modelling: A Practitioner's Guide.* Wiley-Blackwell. ISBN 978-1-118-90604-0.
- NERC (1975). *Flood Studies Report*, Vol. II: Meteorological studies. Natural Environment Research Council, London.
- Nobre, A.D., Cuartas, L.A., Hodnett, M., et al. (2011). Height Above the Nearest Drainage – a hydrologically relevant new terrain model. *Journal of Hydrology*, 404(1–2), 13–29. [doi:10.1016/j.jhydrol.2011.03.051](https://doi.org/10.1016/j.jhydrol.2011.03.051)
- Önol, B., Kelebek, M.B., Şahinoğlu, S. (2026). Microphysics-based 1-km city-scale ensemble simulations of future extreme precipitation events over Istanbul. EGU General Assembly 2026, EGU26-11191. [Abstract](https://meetingorganizer.copernicus.org/EGU26/EGU26-11191.html)
- OpenStreetMap contributors. Buildings and waterways, Istanbul. Open Database License (ODbL). [openstreetmap.org](https://www.openstreetmap.org)
- Papaioannou, G., Varlas, G., Terti, G., et al. (2019). Flood inundation mapping at ungauged basins using coupled hydrometeorological–hydraulic modelling: the catastrophic case of the 2006 flash flood in Volos City, Greece. *Water*, 11, 2328. [doi:10.3390/w11112328](https://doi.org/10.3390/w11112328)
- Pillosu, F.M., Hewson, T.D., Gascón, E., Vučković, M., Prudhomme, C., Cloke, H. (2026). Bridging the scale gap: enhancing point-scale rainfall estimates by post-processing ERA5. *Bulletin of the American Meteorological Society*. [doi:10.1175/BAMS-D-25-0019.1](https://doi.org/10.1175/BAMS-D-25-0019.1)
- Rozalis, S., Morin, E., Yair, Y., Price, C. (2010). Flash flood prediction using an uncalibrated hydrological model and radar rainfall data in a Mediterranean watershed under changing hydrological conditions. *Journal of Hydrology*, 394, 245–255. [doi:10.1016/j.jhydrol.2010.03.021](https://doi.org/10.1016/j.jhydrol.2010.03.021)
- Sampson, C.C., Fewtrell, T.J., O'Loughlin, F., Pappenberger, F., Bates, P.B., Freer, J.E., Cloke, H.L. (2014). The impact of uncertain precipitation data on insurance loss estimates using a flood catastrophe model. *Hydrology and Earth System Sciences*, 18(6), 2305–2324. [doi:10.5194/hess-18-2305-2014](https://doi.org/10.5194/hess-18-2305-2014)
- Scheuerer, M., Hamill, T.M. (2015). Statistical postprocessing of ensemble precipitation forecasts by fitting censored, shifted gamma distributions. *Monthly Weather Review*, 143(11), 4578–4596. [doi:10.1175/MWR-D-15-0061.1](https://doi.org/10.1175/MWR-D-15-0061.1)
- Şen, K., Aksu, H. (2021). İstanbul için standart süreli gözlenen en büyük yağışların eğilimleri (Trend analysis of observed standard-duration maximum precipitation for Istanbul). *Teknik Dergi*, 32(1), 10495–10514. [doi:10.18400/tekderg.647558](https://doi.org/10.18400/tekderg.647558)
- Skamarock, W.C. (2004). Evaluating mesoscale NWP models using kinetic energy spectra. *Monthly Weather Review*, 132(12), 3019–3032. [doi:10.1175/MWR2830.1](https://doi.org/10.1175/MWR2830.1)
- Svensson, C., Jones, D.A. (2010). Review of methods for deriving areal reduction factors. *Journal of Flood Risk Management*, 3, 232–245. [doi:10.1111/j.1753-318X.2010.01075.x](https://doi.org/10.1111/j.1753-318X.2010.01075.x)
- Toros, H., Geertsema, G., Cats, G. (2010). Evaluation of Hirlam and Harmonie precipitation forecasts for the İstanbul flash flood event of September 2009. *HIRLAM Newsletter*, 56, 37–46.
- Toros, H., Kahraman, A., Tilev-Tanrıöver, Ş., Geertsema, G., Cats, G. (2018). Simulating heavy precipitation with HARMONIE, HIRLAM and WRF-ARW: a flash flood case study in İstanbul, Turkey. *European Journal of Science and Technology*, 13, 1–12. [doi:10.31590/ejosat.417535](https://doi.org/10.31590/ejosat.417535)
- Vincendon, B., Ducrocq, V., Dierer, S., et al. (2009). Flash flood forecasting within the PREVIEW project: value of high-resolution hydrometeorological coupled forecast. *Meteorology and Atmospheric Physics*, 103, 115–125. [doi:10.1007/s00703-008-0315-6](https://doi.org/10.1007/s00703-008-0315-6)
- Wadoux, A.M.J.-C., Heuvelink, G.B.M., de Bruin, S., Brus, D.J. (2021). Spatial cross-validation is not the right way to evaluate map accuracy. *Ecological Modelling*, 457, 109692. [doi:10.1016/j.ecolmodel.2021.109692](https://doi.org/10.1016/j.ecolmodel.2021.109692)
- Webb, M.D. (2023). Reworking wild bootstrap-based inference for clustered errors. *Canadian Journal of Economics*, 56(3), 839–858. [doi:10.1111/caje.12661](https://doi.org/10.1111/caje.12661)
- Westra, S., Alexander, L.V., Zwiers, F.W. (2013). Global increasing trends in annual maximum daily precipitation. *Journal of Climate*, 26(11), 3904–3918. [doi:10.1175/JCLI-D-12-00502.1](https://doi.org/10.1175/JCLI-D-12-00502.1)
- Wright, D.B., Holman, K.D. (2019). Rescaling transposed extreme rainfall within a heterogeneous region. *Journal of Hydrologic Engineering*, 24(6), 06019001. [doi:10.1061/(ASCE)HE.1943-5584.0001781](https://doi.org/10.1061/(ASCE)HE.1943-5584.0001781)
- Wright, D.B., Mantilla, R., Peters-Lidard, C.D. (2017). A remote sensing-based tool for assessing rainfall-driven hazards. *Environmental Modelling & Software*, 90, 34–54. [doi:10.1016/j.envsoft.2016.12.006](https://doi.org/10.1016/j.envsoft.2016.12.006)
- Wright, D.B., Smith, J.A., Villarini, G., Baeck, M.L. (2013). Estimating the frequency of extreme rainfall using weather radar and stochastic storm transposition. *Journal of Hydrology*, 488, 150–165. [doi:10.1016/j.jhydrol.2013.03.003](https://doi.org/10.1016/j.jhydrol.2013.03.003)
- Wright, D.B., Yu, G., England, J.F. (2020). Six decades of rainfall and flood frequency analysis using stochastic storm transposition: review, progress, and prospects. *Journal of Hydrology*, 585, 124816. [doi:10.1016/j.jhydrol.2020.124816](https://doi.org/10.1016/j.jhydrol.2020.124816)
- Younis, J., Anquetin, S., Thielen, J. (2008). The benefit of high-resolution operational weather forecasts for flash flood warning. *Hydrology and Earth System Sciences*, 12, 1039–1051. [doi:10.5194/hess-12-1039-2008](https://doi.org/10.5194/hess-12-1039-2008)
- Yu, G., Wright, D.B., Li, Z. (2020). The upper tail of precipitation in convection-permitting regional climate models and their utility in nonstationary rainfall and flood frequency analysis. *Earth's Future*, 8, e2020EF001613. [doi:10.1029/2020EF001613](https://doi.org/10.1029/2020EF001613)
- Yucel, I. (2015). Assessment of a flash flood event using different precipitation datasets. *Natural Hazards*, 79(3), 1889–1911. [doi:10.1007/s11069-015-1938-9](https://doi.org/10.1007/s11069-015-1938-9)
- Yucel, I., Onen, A., Yilmaz, K.K., Gochis, D.J. (2015a). Calibration and evaluation of a flood forecasting system: utility of numerical weather prediction model, data assimilation and satellite-based rainfall. *Journal of Hydrology*, 523, 49–66. [doi:10.1016/j.jhydrol.2015.01.042](https://doi.org/10.1016/j.jhydrol.2015.01.042)
- Zhou, Z., Smith, J.A., Wright, D.B., Baeck, M.L., Yang, L., Liu, S. (2019). Storm catalog-based analysis of rainfall heterogeneity and frequency in a complex terrain. *Water Resources Research*, 55, 1871–1889. [doi:10.1029/2018WR023567](https://doi.org/10.1029/2018WR023567)

## Appendix A. Code availability and reproducibility

All results can be reproduced from the repository `istanbul-flood-cat-model` (MIT licence) with Python 3.10+ and NumPy, pandas and Matplotlib. Each release is archived on Zenodo: [doi:10.5281/zenodo.25612122](https://doi.org/10.5281/zenodo.25612122) (all versions); the 1 km WRF rainfall fields behind the areal reduction factors are [doi:10.5281/zenodo.25655185](https://doi.org/10.5281/zenodo.25655185); version 0.10.3, the code behind all results in this version, is [doi:10.5281/zenodo.25657371](https://doi.org/10.5281/zenodo.25657371); version 0.10.1 (benchmark and first few-cluster tests) is [doi:10.5281/zenodo.25647671](https://doi.org/10.5281/zenodo.25647671); version 0.10.0 is [doi:10.5281/zenodo.25626359](https://doi.org/10.5281/zenodo.25626359); version 0.9.1 is [doi:10.5281/zenodo.25612123](https://doi.org/10.5281/zenodo.25612123).

| Step | Command | Output |
| --- | --- | --- |
| Download ERA5 (Windows) | `scripts\era5_windows.bat` | 76 yearly NetCDF files, annual maxima CSV |
| ERA5 vs stations | `python scripts/era5_bias_check.py` | Ratio table, comparison figure |
| Matched-period factors | `python scripts/bias_matched_period.py` | Section 5.1 factors and intervals |
| Portfolio model | `python run_model.py` | EP curve, PML table, district ranking, climate test, Oasis files |
| Building-level model | `python run_building_level.py --data-dir <OSM and DEM folder>` | 2009 replay, building EP curve |

v0.9 (Sections 5.10–5.11), in order: `python scripts/download_cerra_land.py --wide` (Copernicus CDS key), `scripts/cerra_storm_catalog.py`, `scripts/slam_istanbul.py`, `scripts/stochastic_rescaling.py`, `scripts/wrf_hybrid_catalog.py` (needs the WRF case output), `scripts/sst_frequency.py`, `scripts/sst_losses.py`, `scripts/sst_uncertainty_season.py`, `scripts/gauge_ratio_null_test.py`; surface water: `scripts/download_surface_data.py`, `scripts/surface_features.py`, `scripts/surface_water_ml.py`, `scripts/surface_water_power_test.py`, `scripts/download_imerg.py` (no account, about 6 h), `scripts/surface_water_imerg.py`.

**Data availability.** All inputs are open: ERA5 and CERRA-Land (Copernicus Climate Change Service), GPM IMERG Final (NASA GES DISC, copy on NOAA AOML ERDDAP), ESA WorldCover 2021, JRC GHSL 2020, Copernicus DEM GLO-30, OpenStreetMap, Microsoft building footprints, Istanbul Metropolitan Municipality open data and Groundsource (CC BY 4.0). Gridded files larger than GitHub's 100 MB limit are not stored in the repository; the scripts above download them again from their providers, and `data/README.md` lists each file with its source, licence, size and script. The derived tables on which the results rest are in the repository.

Uncertainty analysis (Section 5.5): `python scripts/sensitivity_uncertainty.py`, then `python scripts/plot_uncertainty.py` for Figure 7; ensemble: `python scripts/epistemic_uncertainty.py` (resumes in steps). Checks: `python tests/test_reproducibility.py`.

Key settings (`config.json`): random seed 2026 (portfolio stream 2126); 50,000 simulated years; regional GEV shape; rainfall cap 400 mm/day; correlation length 40 km; zonal bias factors 1.69 / 1.55 / 1.41 with an ensemble band of ×0.82–1.22; deductible 1 % of TIV; secondary-uncertainty CV 0.4; Clausius–Clapeyron rate 7 %/°C.

The model also exports Oasis LMF model files (footprint, vulnerability, damage and intensity bins, keys) and an OED exposure file, and includes a CLIMADA bridge script for an independent engine check. Neither external run has been carried out yet.

---

© 2026 cyamanlar · [github.com/cyamanlar](https://github.com/cyamanlar) · MIT License · istanbul-flood-cat-model v0.10.4
