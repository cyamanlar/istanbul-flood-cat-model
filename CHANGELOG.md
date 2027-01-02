# Changelog

Dates are when the change was made. Each entry says what changed, why and with which evidence.

## Unreleased – 1 January 2027 – review of 1 January: exploratory tests, pinned environment, accessibility (no change to the model or its results)

* WRF: the ist2026 run was repeated from the start; its 10-minute rainfall is bit-for-bit identical to the archived file for the 394 frames in common (to 15 October 05:50 UTC). Recorded in `wrf/WALKTHROUGH.md`, with the disk space a full run needs.

* Paper Section 5.6 and the Paper 1 manuscript: the censored-normal EMOS comparison is no longer called pre-specified. The
  heavy-rain sample replaced the annual maxima after these showed no significant difference, and the sample and the
  methods were fixed over several review rounds, so all tests are called exploratory. The EMOS gain is p = 0.007 without
  adjustment and 0.06 after Holm adjustment over the nine methods (year clusters, `wild_cluster_bootstrap.json`). The
  method, sample and test are now fixed for confirmation on independent gauges (MGM stations, requested) and on dam data
  from 2024 onward. The wild cluster bootstrap over years is named as the main test throughout; the two-way
  cluster-robust z and Diebold–Mariano tests are sensitivities.
* New `requirements-lock.txt`: exact package versions with which both test scripts passed (Python 3.10.12).
* Simulator: an Accessibility panel (text size, high contrast, letter and line spacing, stop animations; choices kept
  only in the browser) and an accessibility statement in the footer. Self-checked against WCAG 2.2 AA, not yet tested
  with disabled users; charts still lack data tables.
* `wrf/02_run_case.sh`: the default geography path no longer names a server account (`$HOME/WPS_GEOG`).
* New `CONFIRMATION_PLAN.md`, written before any MGM or post-2023 dam data is seen: the frozen EMOS analysis, the
  independent data sets, one pre-stated test per data set, decision rules (including "not confirmed") and two
  secondary questions (convective predictors for ML; observed hourly ARF). README and EGU abstract say "gains
  ... (exploratory)" instead of "beats".
* Review of 1 January (board v1.7.1, five benchmarks): `CONFIRMATION_PLAN.md` gains H4, a head-to-head CRPS comparison
  with ERA5-ecPoint on the same cases (added before any new data was seen; listed under Deviations). Paper Section 6 and
  the manuscript say that ERA5-ecPoint may already close the gap and that the local correction cannot be said to
  improve on it until this comparison is run.
* CI: GitHub Actions pinned to full commit SHAs (checkout v4.4.0, setup-python v5.6.0); workflow token read-only
  (`permissions: contents: read`).
* New `wrf/WALKTHROUGH.md`: a commented walkthrough of the ist2026 run (folder layout, scripts, case list, every
  `namelist.wps` setting, nest check, outputs, self-check questions); linked from `wrf/README.md`.
* Simulator: the exceedance-probability chart has a data table beside it (return periods 2–1000 years: scenario,
  baseline, P5, P95), in English and Turkish.

## v0.10.4 – 1 January 2027 – literature, PXR-4 check, losses by rainfall input, claims about 2009 (no change to the model or its results; Zenodo doi:10.5281/zenodo.25868872)

* Literature (review of 27 December): Sampson et al. (2014), Green et al. (2026) and Courty et al. (2019, not read in full)
  added; Section 2.4 (research gap) rewritten against them. The local areal reduction factors (0.906–0.908 at 24 h, about
  0.58–0.68 at 1 h) are compared with the fixed values Green et al. apply to ERA5 (0.89 and 0.64).
* New `scripts/loss_by_rainfall_input.py` and `outputs/tables/loss_by_rainfall_input.csv`: losses by rainfall input side
  by side (ERA5 and CERRA-Land storm transposition, uncorrected and gauge-corrected), from existing outputs.
* The 594 heavy-rain days of the earlier analysis are marked as superseded by the 589 days of the leakage-proof benchmark.
* New `scripts/pxr_comparison.py` and `outputs/tables/pxr_comparison.json`: PXR-4 (Courty et al., 2019) 24 h medians agree
  with this study's ERA5 fixed-day medians (ratio 0.93–1.03 over 32 cells); the dam gauges exceed PXR by a median 1.47,
  1.30 after the fixed 24 h ARF of 0.89 (Green et al., 2026). Only summary ratios are stored (PXR is ODbL).
* Paper Section 5.6 (review of 1 January 2027): the superseded v0.9.0–v0.10 draft paragraphs and their two figures
  (annual maxima, 594 days with leave-one-dam-out) are replaced by one paragraph that says why they were superseded.
  Significance statements now follow the primary year-cluster wild bootstrap: censored-normal EMOS p = 0.007; the CSG
  EMOS (p = 0.016) and the forest (p = 0.032) are not significant after Holm adjustment (0.13 and 0.22); twCRPS p = 0.005
  at 20 and 30 mm and 0.049 at 40 mm (Holm 0.43). The earlier "beats ... after Holm adjustment" for the CSG came from the
  asymptotic test.

* The 2009 event is described as the calibration event everywhere; "validated against 2009" is removed from the README,
  the paper, the simulator and the code comments. The four published depths are fitted with an error of 0.40 m; a
  constant depth gives 0.51 m. They are called "published", because the source calculated them with EPA SWMM.
* New `scripts/scenario_2009_check.py` and `outputs/tables/scenario_2009_check.json`: the portfolio's "2009-style" storm
  (EUR 35.5 m, about 1-in-680 years) uses hand-set rainfall. With the 2009 station totals the loss is EUR 0.7–16 m, about
  1-in-5 to 1-in-94 years. The paper no longer presents the 1-in-680 figure as consistent with Yucel (2015).
* The comparison of the EUR 551 m replay with the reported USD 70–175 m is marked as nominal: neither currency nor price
  level is converted.
* Model card brought from v0.3 to v0.10.3 (ERA5 band, ensemble ranges, areal reduction factor, validation status).
* Version labels in the simulator and `validation_data.json` set to v0.10.3; `tests/test_dashboard.py` passes again.
* `docs/paper.pdf` rebuilt with the new `scripts/build_paper_pdf.py`; equations are now typeset instead of shown as source code.

## v0.10.3 – 26 December 2026 – sixth review: ARF definition, WRF details, clarity (no new data)

Archived on Zenodo: release v0.10.3 has the DOI 10.5281/zenodo.25657371.

* Paper Section 5.6: the scale/error split depends on the ARF definition. Storm by storm the WRF ARF for an ERA5
  cell is 0.99 for 24 h (0.98–1.00) and 0.65 for 1 h (0.55–0.74); the daily scale effect of 1.10 comes from the
  multi-storm (annual-maximum) definition, which matches the gauge/ERA5 ratio of annual maxima. Values from
  `outputs/tables/arf_summary.json` (no new computation).
* 1 km WRF rain fields (13 runs, 402 MB) archived on Zenodo as a dataset, 10.5281/zenodo.25655185 (CC BY 4.0), so the ARFs and the
  scale/error split can be reproduced without rerunning WRF; linked from README, `wrf/README.md`, `data/README.md`
  and the paper.
* Paper 1 manuscript (kept outside the repository): ARF written as an equation with the multi-storm definition
  justified and the event ARF reported; 2009 sensitivity ensemble described correctly (re-initialised 8 Sep 12 UTC,
  control and six variants, one CERRA-initialised run); SST constant at its initial ERA5 value, run lengths
  36–84 h, nest time steps 45/15/5 s and WPS default MODIS land cover stated; station sources for the WRF checks
  added to the data table; zones and method abbreviations defined at first use; worked example of the scale share.

## v0.10.2 – 26 December 2026 – fifth review: year clusters, one test framework, fixed-day ARF

A fifth review found that dam clusters ignore the same-day dependence across dams (one storm reaches all dams),
that some p-values still came from the asymptotic test, and that the WRF ARF (sliding 24 h) and the gauge/ERA5
ratio (fixed days) used different windows.

* `scripts/ml_benchmark.py`: the case-level file also holds threshold-weighted CRPS at 20, 30, 40 and 50 mm.
* `scripts/wild_cluster_bootstrap.py`: year clusters are primary (Webb weights, 99,999 draws; Rademacher, all
  2^13, as a check), dam clusters secondary; CRPS and twCRPS at 20-50 mm; EMOS forms also against the seasonal
  climatology. Censored-normal EMOS vs climatology p = 0.007 (years), vs seasonal climatology p = 0.001; twCRPS
  20 and 30 mm p = 0.005, 40 mm 0.049 (Holm 0.43), 50 mm 0.22. Over years, no secondary method beats
  climatology after Holm (CSG 0.13, QRF 0.22, QGBM 0.96).
* `scripts/arf_fixed_day.py` (new) → `outputs/tables/arf_fixed_day.json`: WRF 24 h ARF on fixed UTC days 0.909
  (90 % 0.885–0.932) against 0.906 for sliding maxima; the 07-07 day cannot be formed (runs end at 00 UTC).
* `scripts/ml_benchmark.py`: `CASES_ONLY=1` writes case-level scores for all three samples
  (`ml_benchmark_cases_{pot,wet,annmax}.csv`).
* `scripts/wild_cluster_bootstrap.py`: also ERA5-wet days and annual maxima against climatology, and pairwise tests
  among the EMOS forms and the machine-learning methods. Wet days: every method beats climatology after Holm.
  Annual maxima: no method beats climatology; over years only the seasonal climatology is significantly worse
  (p = 0.001). Pairwise over years: CSG beats QGBM after Holm (p = 0.005, Holm 0.029); censored-normal EMOS vs
  QGBM/QRF p = 0.12/0.09; EMOS vs CSG p = 0.13.
* Paper 1 text (no new data): climatology defined as the sample climatology of the training gauges; annual-maximum
  sample explained (maxima can fall on different days); predictors limited to ERA5 rainfall stated; skill
  is for ungauged sites inside the network; E described as a residual that includes gauge undercatch; WRF ARF
  probably biased towards 1 because of the model's effective resolution of about seven grid lengths
  (Skamarock 2004); storm-selection caveat; return-level check limited by 13-year empirical quantiles.
* README and paper Section 5.6 updated.

## v0.10.1 – 25 December 2026 – fourth review: few-cluster inference, selection, scale/error uncertainty, map

A fourth full review of the Paper 1 manuscript asked for tests that respect the seven dam clusters, a check of the
ERA5-selected heavy-rain sample, the uncertainty of the areal reduction factor in the scale/error split, a study map
and a WRF methods section. Everything that needs no new data was done; ERA5-ecPoint and MGM hourly data are still
awaited.
Archived on Zenodo: release v0.10.1 has the DOI 10.5281/zenodo.25647671.

* `scripts/ml_benchmark.py`: writes case-level scores of the heavy-rain sample
  (`outputs/tables/ml_benchmark_cases_pot.csv`; `CASES_ONLY=1 SAMPLES=pot` writes only this file). Results unchanged.
* `scripts/wild_cluster_bootstrap.py` (new) → `outputs/tables/wild_cluster_bootstrap.json`: wild cluster bootstrap-t
  with the null imposed (Cameron et al. 2008), dam clusters with Webb six-point weights (all 6^7 vectors), year
  clusters with Rademacher weights (all 2^13). Censored-normal EMOS vs climatology: p = 0.005 (dams; Holm 0.038),
  0.007 (years; Holm 0.059). With dam clusters CSG, QRF and QGBM also beat climatology after Holm (p 0.004–0.007);
  with year clusters none does after Holm. twCRPS at 40 mm: no method after Holm. The earlier asymptotic p = 0.0001
  is replaced.
* `scripts/selection_check.py` (new) → `outputs/tables/selection_check.json`: gauge/ERA5 ratio on days selected on
  ERA5 (warm half 0.75, JJA 0.55) versus days selected the same way on the gauge (warm half 2.91, JJA 3.69). The
  low summer ratio of the benchmark sample is a selection effect, not ERA5 overestimating summer rain.
* `scripts/scale_error_uncertainty.py` (new) → `outputs/tables/scale_error_uncertainty.json`: joint bootstrap of
  years (R), ERA5 cells (WRF ARF) and the ARF source (WRF or FSR). ERA5 error 1.53 (1.29–1.82) European side,
  1.28 (1.00–1.62) Asian side; share of the log gap explained by scale 19 % (13–29 %) and 28 % (16–77 %).
* `scripts/study_area_map.py` (new) → `outputs/figures/study_area_map.png`: dams, the 32 ERA5 cells and the 1 km WRF
  domain (d03 outline from the namelist).
* Figure `ml_benchmark.png`: panel title "Leakage-proof skill" replaced by "Skill with dam and year held out" (full rerun of
  `scripts/ml_benchmark.py`; all 4,970 values in `ml_benchmark.json` identical to the previous run).
* Paper 1 manuscript: title "can and cannot recover"; WRF methods section and configuration table; study map;
  wild cluster bootstrap p-values; selection effect; ARF uncertainty propagated; CERRA-Land result marked as
  possibly in-sample; "leakage-proof" replaced by "validation that excludes shared weather"; statement on the use
  of AI-assisted tools.

## v0.10.0 – 25 December 2026 (work from 24 December) – benchmarks for the rainfall correction

Suggested by the benchmark scorecard (mentor check, 20 December 2026): compare the ML corrections with the
standard quantile-mapping baseline and show their calibration. README and paper (Section 5.6 paragraph,
Figure 8b, reference) updated on the same day.

* `scripts/ml_distributional.py`: new method `eqm`, empirical quantile mapping of ERA5 to the training gauges with a
  log-normal spread (the single-period form of QDM, Cannon et al. 2015), in the same leave-one-dam-out test.
  CRPS 18.4 mm, skill −0.04 against one gauge factor (90 % interval −0.09 to −0.003). Against this baseline
  EMOS gains +0.17 (−0.01 to +0.34) and quantile GBM +0.16 (−0.00 to +0.33). Earlier methods unchanged.
* Reliability: quantile reliability (fraction of held-out values below each predicted quantile), its mean
  departure from the diagonal (0.013 climatology, 0.024 factor, 0.033 quantile mapping, 0.035 EMOS, 0.036
  quantile GBM) and the number of levels outside the 90 % binomial band (quantile GBM 8 of 39, others 0–2).
* `scripts/ml_distributional_pot.py` (review item B: 91 annual maxima are too few): the same leave-one-dam-out
  test on 594 heavy-rain days (ERA5 at the dam's cell >= its 98th percentile, 07-07 local day, declustered by
  2 days, 2011-2023; selected on the predictor). Quantile GBM with ERA5 neighbourhood, hourly-rate, wet-hour,
  lag and season features: CRPS skill +0.20 vs one gauge factor (90 % CI 0.17-0.23), positive at all 7 dams;
  EMOS +0.08 (0.02-0.13); quantile mapping -0.23. Threshold-weighted CRPS for >= 40 mm (Gneiting and Ranjan
  2011; avoids the forecaster's dilemma, Lerch et al. 2017): quantile GBM +0.25 (0.15-0.37), EMOS +0.20
  (0.07-0.33), quantile mapping -0.51. New table `outputs/tables/dam_daily_era5.csv` (daily gauge and ERA5
  features at the dams), figure `outputs/figures/ml_distributional_pot.png`, paper paragraph and two references.
* Independent review (24 December 2026): leave-one-dam-out lets same-day gauge values at neighbouring dams
  (two dams share an ERA5 cell) reach the held-out dam. New option `CV=dam-year` leaves out one dam and one
  year (91 folds); skill now also against climatology. Quantile GBM: CRPS skill vs climatology +0.22 -> +0.11
  (90 % CI 0.03-0.19), threshold-weighted >= 40 mm +0.14 -> +0.04 (-0.01-0.07, not significant); EMOS +0.10 ->
  +0.08 (0.01-0.14). About half of the boosted model's apparent gain was leakage. Paper and README now report
  the leakage-proof numbers as the result.
* `scripts/ml_benchmark.py` (all items of the independent review that need no new data): leave-one-dam-and-
  year-out; climatology reference; calibrated quantile mapping (no variance inflation); censored-normal EMOS
  with all predictors, ridge penalty, closed-form CRPS in mm; quantile GBM (17 levels) and quantile regression
  forest with the same predictors; hyperparameters fixed in advance; CRPS and threshold-weighted CRPS
  integrated from the predictive CDF (analytic for parametric methods), tail sensitivity; dam x year
  bootstrap, Diebold-Mariano and sign tests; reliability with effective sample size; samples heavy-rain days,
  ERA5-wet days and annual maxima, all on the 07-07 day; misses; return levels at held-out dams.
  Heavy-rain days (594): censored EMOS +0.125 (90 % CI 0.057-0.191, DM p = 0.0002, 7/7 dams), twCRPS >= 40 mm
  +0.080 (0.009-0.163); QRF +0.098 (0.025-0.167); quantile GBM +0.084 (n.s.); factor +0.014; quantile mapping
  -0.117. ERA5-wet days (12,588): twCRPS >= 40 mm EMOS +0.048 (0.017-0.087), quantile GBM +0.043
  (0.006-0.080), factor -0.14, quantile mapping -0.47. Annual maxima: no method beats climatology. 27 % of
  gauge days >= 40 mm had < 10 mm in ERA5. Return levels at held-out dams: factor and quantile mapping +23 %.
* Third independent review (25 December 2026, later; no new data needed). Bug fix in
  `scripts/ml_bias_correction.py` (`era5_daily`): each yearly ERA5 file ends at 00 UTC on 1 January, so 31 December
  appeared twice with partial totals (and 1 January had a wrong previous-day value); pieces of a day are now combined
  across files. `outputs/tables/dam_daily_era5.csv` rebuilt (91 duplicate dam-days removed). Results of
  `ml_bias_correction.py` and `groundsource_validation.py` use the same function and may change slightly on those days
  when rerun. `scripts/ml_benchmark.py`: two-way (dam, date) cluster-robust test as the primary test (date-mean DM kept
  as sensitivity), one factor's spread by minimum CRPS, threshold-weighted CRPS at 20/30/40/50 mm, area of
  applicability with ERA5-only predictors, `CV=dam` option (writes `ml_benchmark_logo.json`), day-convention check of
  the zonal ratios. New `scripts/gauge_qc.py` (`gauge_qc.json`, `gauge_qc_flags.csv`). Heavy-rain days (589):
  censored-normal EMOS +0.121 (95 % CI 0.043-0.196, cluster p = 0.0001; primary), CSG +0.162 (0.055-0.260), QRF
  +0.104 (FDR only), quantile GBM +0.087 and IDR +0.046 n.s., one factor +0.072 and zonal factor +0.012 n.s.;
  twCRPS skill of EMOS +0.134 / +0.115 / +0.080 / +0.049 at 20 / 30 / 40 / 50 mm. Leave-one-dam-out: quantile GBM
  +0.238 (vs +0.087). AOA: 6.3 % of cases outside, no dam singled out (old Terkos flag came from dam coordinates).
  Zonal ratios on the 07-07 day: 1.66 / 1.32 (UTC: 1.66 / 1.39). Gauge QC: no negatives or gap accumulations, one
  isolated heavy day kept. Five key papers checked again against their PDFs; paper, README, simulator, skeleton and
  abstracts updated.
* Second independent review (25 December 2026), `scripts/ml_benchmark.py` revised: dam latitude and longitude removed
  from the predictors (dam identifiers with 7 dams); new seasonal climatology (+-1 month), the model's zonal factor
  re-estimated in each fold, isotonic distributional regression (Henzi et al. 2021) and censored shifted gamma EMOS
  (Scheuerer and Hamill 2015; variance linked to the mean, Baran and Nemoda 2016; closed-form CRPS checked against
  numerical integration); pairwise Diebold-Mariano tests on date means with Holm and Benjamini-Hochberg adjustment;
  95 % dam x year intervals; the sign test over 7 dams dropped (assumes independent dams); seasonal split.
  Heavy-rain days (594): CSG EMOS +0.166 (95 % CI 0.053-0.265), censored-normal EMOS +0.124 (0.047-0.196), both
  better than both climatologies, one factor, the zonal factor and quantile mapping after Holm; QRF +0.105
  (0.017-0.188, FDR only); quantile GBM +0.096 and IDR +0.054 not significant; CSG better than quantile GBM (Holm).
  No method significant for >= 40 mm after adjustment, none on annual maxima. Zonal factor +0.010, one factor +0.014.
  Summer heavy-rain days: ERA5 about twice the gauge, fixed factors lose. Paper Section 5.6, README and simulator
  scorecard updated; the earlier claims "only method" and "adds nothing beyond it" withdrawn.
* `scripts/arf_uncertainty.py`: daily scale factor 1/ARF 1.10 (90 % bootstrap interval over cells 1.08-1.13),
  hourly 1.72 (1.62-1.84); a lower bound on the uncertainty.
* Paper: CERRA-Land caveat (MESCAN assimilates gauge observations; dam gauges not documented as included).
* Zenodo archiving: release v0.10.0 has the DOI 10.5281/zenodo.25626359. Release v0.9.1 (tag on 547daa7, the v0.9.0 simulator update) has the DOI
  10.5281/zenodo.25612123; the concept DOI for all versions, 10.5281/zenodo.25612122, is in the README badge and
  in the paper's Appendix A.
* `outputs/figures/ml_distributional.png` is now drawn by the script (it was not reproducible from a script
  before): (a) skill at each held-out dam, (b) reliability diagram.

## v0.9.0 – 20 December 2026 (work from 14 December) – stochastic storm transposition (SST)

Suggested in review: treat the storm location as a random variable and let surface heterogeneity, not the
storm, carry the local signal. README (new section), paper (new Section 5.10, abstract, references; PDF rebuilt) and simulator (Validation tab: storm-transposition card, footer; test added) updated on the same day.

* `scripts/orography_check.py`: no elevation effect inside Istanbul (CERRA-Land median annual maximum vs
  terrain: Spearman 0.06); the gradient is with distance to the Black Sea (northern strip about 30 % wetter).
* `scripts/stochastic_rescaling.py`: magnitude-dependent gauge correction (log ratio on Gringorten normal
  score, year-block bootstrap; Europe slope 0.119, p = 0.009; Asia 0.083, p = 0.057) and a gradient-boosting
  map of the log-normal location of annual maxima (block CV R2 0.90; distance to the Black Sea dominant; the
  scale parameter is not learnable and is held constant). Between-year correlation length of annual maxima
  66 km (config 40 km), kept as a 40–66 km sensitivity range.
* `scripts/download_cerra_land.py --wide` (26.5–31.0E, 40.3–42.2N) and `scripts/cerra_storm_catalog.py`:
  41-year storm catalogue (10 n = 410 non-overlapping storms, 3x3-cell window mean; autumn dominated).
* `scripts/slam_istanbul.py`: SLAM homogeneity test (FitzGerald et al. 2026) with a new shape-only variant
  (L-CV, L-skewness, L-kurtosis: homogeneous up to a scale factor). European-side domain 133 (full) / 146
  (shape) block positions, Asian side 97 / 404.
* `scripts/sst_frequency.py`: SST rainfall frequency at the seven dam gauges (per-dam shape domain, minimum
  100 positions, index-ratio rescaling, gauge correction without extrapolation beyond the observed range).
  SST reproduces each cell's own 41-year record (ratio 0.87–0.98 at 2–20 years); the gauge correction is the
  largest uncertainty (Europe 1-in-100: 127–213 mm).
* `scripts/wrf_hybrid_catalog.py`: WRF 1 km storm days on the CERRA-Land grid, summed over CERRA's 06–06 UTC
  window. WRF matches or exceeds the dam gauges (sorted-value ratio 1.08–1.44).
* `scripts/sst_losses.py`: portfolio losses, 50,000 years, Poisson 10 storms a year, CERRA-only and hybrid
  catalogues (CERRA dates and frequency, WRF structure for 2009, 2011, 2015, 2016, 2017).
  * 1-in-200 gross loss with a fixed gauge factor: SST 22.7 m EUR (hybrid 23.7), current copula model 21.9
    (40 km) / 24.5 (66 km): two independent hazard methods agree.
  * AAL about 55 % higher under SST (several damaging storms a year); tail heavier in the current model
    (TVaR 39.8 vs 25.7–30.9 m EUR), since SST is bounded by the largest catalogue storm.
  * Gauge correction dominates the spread: 1-in-200 7.5 (none) to 34 m EUR (magnitude dependent).
  * In place, no WRF member of 2009 puts more than 44 mm on the portfolio (observed about 240 mm at
    Catalca): the model gives the intensity, not the position, which SST supplies at random.
    October 2026 in place: 12.7 m EUR, about 1-in-30 years on the hybrid curve.
* Surface water (15 December 2026; the review's second point, local signal from the surface):
  * `scripts/download_surface_data.py` fetches open surface data (ESA WorldCover 2021, GHSL built-up
    surface and population 2020, Copernicus DEM tiles east of 29.3E) into `data/external/surface/` (not in the repo).
  * `scripts/surface_features.py`: per CERRA-Land cell in the province (248 cells) built-up, tree, open and
    water shares, built-up surface, population, elevation, slope, closed depressions (priority-flood fill,
    lakes and reservoirs excluded). Built-up, built-up surface and population are almost the same map at
    5.5 km (Spearman 0.97–0.98), so reporting bias and imperviousness cannot be separated by covariates.
  * `scripts/surface_water_ml.py`: drainage threshold per cell from 2,419 localised Groundsource reports
    (2001–2025) with a hinge-logistic model whose intercept absorbs reporting propensity, then ML on surface
    features. Negative result: report rates rise smoothly from 0.5 mm with no step (rate at >= 40 mm about
    50 times the dry rate); the threshold sits at the lower bound (10 mm) in 31 of 37 cells; 17 % of report
    days have under 2 mm anywhere in the city. A threshold-free wet/dry rate ratio varies between cells
    (variance 2.4 times noise) but is highest in rural cells, and surface features do not predict it
    (spatial-block CV R2 about 0). The fixed drainage capacity of the main model is kept. Daily 5.5 km
    rainfall and news dates cannot resolve neighbourhood drainage; hourly gauge or radar rainfall, cause-coded
    complaints or observed flood extent are needed.
* Sub-daily rainfall (19 December 2026): `scripts/download_imerg.py` fetches GPM IMERG Final half-hourly
  rainfall (0.1 deg) for the Istanbul box from NOAA's open ERDDAP copy (no account; V06 2001–2023, V07
  2024–Aug 2025; 9,009 days, a repeated day is dropped), and `scripts/surface_water_imerg.py` repeats the
  test with the largest 30 min, 1 h and 3 h rain. Intensity does not help: CERRA-Land's daily total
  separates reported flood days best (ROC AUC 0.78 for cell-days, 0.72 for city days), IMERG daily 0.76/0.70,
  IMERG 1 h 0.76/0.68, 30 min 0.75/0.67; report rates still rise without a step (threshold on the lower
  bound in 30–36 of 37 cells), and surface features still do not predict the cell differences (CV R2
  −0.22 to 0.06). The limit is the reports (dates, places, non-rain causes) and the 5–10 km rain, not only
  the daily time step.
* Revision after an internal review (19 December 2026):
  * R1 `scripts/gauge_ratio_null_test.py`: the rise of the gauge/CERRA ratio with event size is not a sampling
    artefact (same-shape null: p = 0.0015 Europe, 0.019 Asia; 10,000 simulations) but is fully explained by the
    larger spread of point rainfall (simulated slope 0.14/0.13 against 0.12/0.08 observed): a scale effect, not
    CERRA missing large storms. The magnitude-dependent factor stays, with this interpretation.
  * R2 `scripts/surface_water_power_test.py`: with about 25 report days per cell the threshold method recovers
    only 32 % of injected 20–60 mm thresholds within 10 mm even in the ideal case (25–29 % with date or rain
    errors), so the negative result does not show that thresholds are absent; but the observed pile-up on the
    lower bound (84 %) is unlike what such thresholds give (6–18 %): reports respond to small rain amounts.
  * R3 text: "independent methods" replaced (both hazards share the gauge scaling); hybrid catalogue framed as a
    sensitivity test; Groundsource report growth (from 2009, about five times more report days after 2017),
    Poisson dispersion (1.16) and SLAM bootstrap size (2,000) noted.
  * R4 `scripts/sst_uncertainty_season.py`: year-block bootstrap of the catalogue: 1-in-200 EUR 24.0 m
    (5–95 % 19.7–26.4 m), AAL 2.1 m (1.6–2.8), TVaR 99.5 % 31.3 m (23.4–39.2); the main model's 21.9–24.5 m lies inside.
  * R5 same script: warm-season (May–Oct) and cold-season storms give similar 1-in-200 losses alone (20.4 and
    20.8 m); the warm season carries 55 % of the AAL and the larger TVaR (28.7 against 24.7 m).
  * `scripts/sst_losses.py` gains `SST_SETUP_ONLY=1` (set up without writing outputs); results unchanged.
* Second internal review (19 December 2026, editor's reading):
  * References checked against Crossref (37 DOIs, none retracted). Fixed: Hally et al. (2015) DOI and pages
    (nhess-15-537-2015, 537-555); DOI added for Ipek Senbek et al. (2026); peer-reviewed Toros et al. (2018)
    added next to the 2010 newsletter and cited in Section 2.1.
  * ERA5 literature: Lavers et al. (2022, 2024), Hewson and Pillosu (2021) and Pillosu et al. (2026, ERA5-ecPoint)
    added to Section 6.1; the local contribution is the scale/error split; an ERA5-ecPoint comparison is listed
    as future work.
  * `scripts/groundsource_exposure_check.py`: the district mismatch survives normalising by exposure (flood days
    per EUR bn insured value vs AAL per mille: Spearman -0.38, p = 0.02; partial given insured value -0.19).
* Editor's review (20 December 2026):
  * `scripts/ml_distributional.py`: predictive distributions scored with the CRPS, leave-one-dam-out (91
    dam-years). One gauge factor with log-normal spread 17.7 mm; EMOS-type log-normal regression 15.3 mm
    (skill +0.13, 90 % CI -0.04 to +0.31); boosted quantile regression 15.4 mm (+0.13) but 78 % coverage of
    its 90 % intervals; training-gauge climatology 15.9 mm. Area of applicability (Meyer and Pebesma 2021)
    flags Terkos (DI 2.65 > 1.23), where every method fails. Zonal factors stay in use.
  * `scripts/groundsource_plausibility_audit.py`: 21 % of Istanbul report days have < 2 mm in ERA5 and the
    gauges (31 % of single-report days, 7.5 % of days with three or more reports).
  * Loss figures labelled as sensitivities of an illustrative portfolio, not validated against observed
    losses (README, paper abstract).
  * `requirements.txt` lists all packages the scripts import (scipy, xarray, netCDF4, openpyxl, shapely,
    rasterio, pyarrow).
  * Simulator: loss-status note in the footer, Groundsource plausibility in the validation caveat, new
    scorecard row for the probabilistic rainfall correction, flood-location row with the exposure check.

## v0.8.0 – 11 December 2026 – CERRA-Land and a CERRA-driven WRF run

Suggested in review: test a 5.5 km regional reanalysis whose daily precipitation is corrected with gauges.

* Paper Section 5.9, README, simulator footer and poster updated to v0.8.0.
* Simulator Validation tab: new CERRA-Land card (correction factors, flood-day shares and AUC for gauges, ERA5 and CERRA-Land), built from `outputs/tables/cerra_land_summary.json`.

* `scripts/download_cerra_land.py` reads CERRA-Land daily precipitation (MESCAN 24 h analysis, 5.5 km, remapped to 0.05 deg in the Copernicus analysis-ready store) for the Istanbul box, 1985 onwards, with the user's own CDS key at run time; `--test` prints September 2009.
* `scripts/cerra_land_vs_dams.py` compares it with the dam gauges (2011–2023 annual maxima, zonal factors with year-block intervals, best day offset), the areal-reduction factor at 0.25 deg (FEH 0.908) and Groundsource flood days (share above 40 mm, AUC). Results (outputs/tables/cerra_land_summary.json, outputs/figures/cerra_land_vs_dams.png):
  * gauge/CERRA-Land factors: Europe 1.53 (90 % CI 1.31–1.81; ERA5 1.69), Asia 1.08 (0.94–1.22; ERA5 1.41): the Asian side is unbiased, the European side keeps most of ERA5's error;
  * CERRA-Land's date marks the end of its 24 h window: shifting one day raises the daily correlation with the gauges from 0.22 to 0.75;
  * areal reduction at 0.25 deg 0.971 against FEH 0.908: the field is smoother than real rainfall (effective resolution coarser than 5.5 km);
  * Groundsource flood days (>= 3 reports): 25.6 % above 40 mm (gauges 28.5 %, ERA5 6.4 %), AUC 0.857 (gauges 0.815, ERA5 0.81); the box maximum over 738 cells is compared with 7 dams, which favours CERRA-Land;
  * 8–9 September 2009: about 94 mm at Çatalca (observed 240 mm) and 52 mm at Olimpiyat (175 mm): the convective core is still missed.
* WRF: `BC=cerra bash wrf/02_run_case.sh <case>` runs with CERRA pressure-level analyses (29 levels, 3-hourly, `wrf/01c_download_cerra_for_wrf.py`, `wrf/Vtable.CERRA`) above the surface and ERA5 surface and soil fields (`wrf/Vtable.ERA5.SFC`); output in `cases/<case>_cerra`. First target: September 2009, where every ERA5-driven member missed the Ayamama core.
  * Result (11 Dec 2026, `ist2009r_cerra`, 1 km, 9 Sep 2009): Olimpiyat best within 10 km 34.6 mm (ERA5 members 17.9–31.1 mm, observed 175.2 mm); Ayamama basin mean 8.5 mm (ERA5 members 3.0–11.3, observed about 150); European-side median ratio 0.37 (0.25–0.55). The run is the wettest member (237 mm/day) but puts the core over the Sea of Marmara (40.57 N, 28.38 E), near the southern edge of the 1 km domain. A 5.5 km initial and boundary state does not place the stationary convective core: the error is not mainly due to the coarse ERA5 driving fields. Next: FNL members and radar/gauge assimilation (WRFDA).
  * Technical: ungrib reads only the first time of a multi-time CERRA GRIB2 file, so `02_run_case.sh` splits CERRA by time (`grib_copy -w dataTime=`) before ungrib; metgrid levels are read without a pipe that `pipefail` would stop on; `07_ensemble_summary.py` adds the CERRA run as a member.

## v0.7.4 – 5 December 2026 – simulator: full-model range and building module

* Loss curve: the full model's 1-in-200 loss over its 40-run ensemble (median EUR 34 m, 90 % range 21–54 m, today's climate) is drawn next to the browser curve, so the two can be compared; zone shading and district bars use the hazard palette.
* New **Buildings** tab (`#bl`) for the building-level module: 145,978 buildings, EUR 160 bn, 22,793 within reach of flood water, AAL EUR 91.6 m and 1-in-200 EUR 1,420 m with the catchment areal reduction; September 2009 depths at four survey points, modelled against observed (MAE 0.40 m, bias −0.38 m; Çobançeşme culvert blockage not reproduced); 2009 replay loss EUR 551 m against USD 70–175 m reported; AAL without reduction 108.6, WRF 101.1, UK formula 91.6.
* `scripts/build_validation_data.py` adds the ensemble and building-level numbers from `outputs/`; `tests/test_dashboard.py` checks them and opens all five tabs.

## v0.7.3 – 5 December 2026 – simulator design: everyday impact

* New look for the simulator: calm, light palette in which only hazards and changes carry colour (yellow → dark red for danger, red for worse, green for better); neutral lever groups.
* Illustrated Istanbul street in heavy rain at the top. Its water level follows the chosen scenario (1-in-200 loss relative to today); labelled as an illustration, not a depth forecast.
* New section "What water depth means on the street": 15 cm, 30 cm, 50 cm and 1 m with danger levels, the hazard to people and cars (US National Weather Service flood safety guidance) and the damage share the model assigns (JRC European depth–damage curves: home 18 % at 50 cm, 36 % at 1 m; shop 12 % at 50 cm); the September 2009 flood (31 deaths, 0.85–2.19 m along the Ayamama; MGM, NASA Earth Observatory, Gülbaz et al. 2019) and a safety message. Turkish and English.
* `tests/test_dashboard.py` passes; no script errors in either language on desktop or mobile width.
* The simulator now always opens in English; Turkish is one click away (TR button or `?lang=tr`).

## v0.7.2 – 5 December 2026 – dashboard: validation and scale tabs, automated checks

* Simulator: new **Validation** tab (share of reported flood days whose rain exceeds a chosen threshold, dam gauges versus ERA5, 10–80 mm; maps of reported flood days per 100 km² and model AAL by district, Spearman 0.01; validation scorecard) and **Scale (ARF)** tab (areal reduction factor by area and duration, UK Flood Studies Report formula versus pooled 1 km WRF; split of the gauge/ERA5 factor into scale 1.10 and residual ERA5 error with year-block intervals). Turkish and English; tabs open by link (`#val`, `#arf`).
* `scripts/build_validation_data.py` builds the tabs' data from the repository outputs (Groundsource days and districts, ARF tables, zonal factors) into `docs/simulator/validation_data.json` and embeds it in the page; it asserts the published 40 mm shares (28.5 % gauges, 6.4 % ERA5).
* `tests/test_dashboard.py`: the embedded data must match `config.json` and the output tables; with `--browser`, every tab opens in Turkish and English in headless Chromium without script errors and the ARF tool shows 0.908 for an ERA5 cell at 24 h.
* GitHub Actions workflow `.github/workflows/checks.yml` runs both test files on every push.

## Unreleased (v0.7.1) – 5 December 2026 – fixes from an independent audit

An independent re-computation of the headline numbers from raw inputs (separate code, stated assumptions, assertions) reproduced 14 of 16 claims exactly and the zonal factors once grouped as in v0.3. It found the following, now fixed.

* Paper Sections 3–7 and Appendix A still showed v0.2 numbers (factor 1.8, 60 km, AAL EUR 2.1 m, 1-in-200 EUR 32.2 m, +113 %, 77,819 buildings, 2009 at 1-in-260 years), contradicting the headline. They now show the v0.3+ results: reference run AAL EUR 1.19 m, 1-in-200 EUR 21.9 m, +61 % / +119 %, 145,978 buildings, 2009 at about 1-in-680 years; raw ERA5 understates the AAL about 12 times (not 20) and the 1-in-200 loss about 4 times (not 6).
* The zonal factors were typed into `config.json`; `scripts/bias_matched_period.py` now computes them (dams west / east of 29° E) and writes `outputs/tables/bias_zonal_factors.csv`. Values unchanged: 1.69 / 1.41.
* Their 90 % intervals resampled dam-years independently, although the seven dams see the same storms. Resampling whole years widens them to 1.43–1.99 (European side) and 1.11–1.78 (Asian side). The ensemble band becomes ×0.82–1.22 (was ×0.89–1.13); `scripts/epistemic_uncertainty.py`, `sensitivity_uncertainty.py`, `plot_uncertainty.py` and the simulator now read it from `config.json`. Ensemble: AAL EUR 1.8 m (0.7–4.2), 1-in-200 EUR 34 m (21–54), TVaR EUR 59 m (34–81); the ERA5 correction now leads the rank correlations (0.71).
* `outputs/tables/climate_stress_test.csv` labelled the +1.5 °C row as 2.0 (all columns were rounded); fixed in `run_model.py`.
* New sensitivity case: raw ERA5 (AAL EUR 0.10 m, 1-in-200 EUR 5.2 m). Areal-reduction decomposition intervals now use the year-block intervals (residual ERA5 bias, European side 1.53, 1.30–1.81).
* Documented, not changed: ERA5 days are UTC days and the gauges' days 07–07 local; the factor is estimated and applied on the same ERA5 product, and 07–07 days would move the Asian factor from 1.39 to 1.32 in an independent recomputation.
* Simulator (`docs/simulator/index.html`): embedded model data rebuilt; ERA5 band ×0.82–1.22 read from the data; ensemble range 21–54 m; raw-ERA5 preset ×0.64 (cell-weighted mean of 1/factor, was 0.62); version line v0.7.1. Checked in a headless browser: no script errors, band 13.5–36.1 m matches the full model's 13.5–35.1 m.
* `tests/test_reproducibility.py`: input units and grid, factors vs gauge table, FEH values, output sanity, and an optional full re-run (`--rerun`) that must reproduce the EP curve exactly.

## Unreleased (v0.7) – 5 December 2026 – point versus grid-cell rainfall

Following an advisor's comment that a model's grid-cell average always shows lower rainfall than a gauge.

* `scripts/areal_reduction.py`: areal reduction factors (ARF) for an ERA5 cell (588 km²) from the Flood Studies Report formula (Keers and Wescott, 1977, as tabulated in Kjeldsen, 2007) and, independently, from the 1 km, 10-minute WRF fields of six storms. ARFs computed within single storms tend to 1 for long durations (all point maxima fall in the same window), so the storms are pooled. Daily ARF: FEH 0.908, WRF 0.906; hourly: 0.68 and 0.58. Of the daily gauge/ERA5 factor, 1.10 is scale and the rest is ERA5's own error (European side 1.53, 90 % CI 1.37–1.72; Asian side 1.28, 1.11–1.49). Outputs: `outputs/tables/arf_*.csv|json`, `outputs/figures/areal_reduction.png`.
* `scripts/areal_reduction_checks.py`: FEH implementation checks; pooled ARF under threshold ×0.5/×1.5, spin-up 0/6/12 h, leave-one-storm-out and each 2009 ensemble member (daily 0.90–0.93, hourly 0.53–0.61), `outputs/tables/arf_checks.csv`.
* Building module: catchment rainfall of the named river systems is multiplied by the daily FEH ARF (Ayamama 74 km² 0.949, Haramidere 0.959, Alibey 0.940; `config.json` → `building_level.hazard.areal_reduction`), because the bias-corrected event set is point-scale. AAL EUR 108.6 m → 91.6 m, 1-in-100 1,183 → 1,084 m, 1-in-200 1,538 → 1,420 m; 2009 replay unchanged; `--arf none` reproduces v0.6 exactly, `--arf wrf` gives AAL 101.1 m. `feh_arf()` in `src/building_level.py` is the single implementation.
* Working paper: Section 4.1 paragraph and formula, new Section 5.8 with two tables and Figure 11, revision note, abstract, limitations, scorecard, recommendations, references (NERC 1975, Bell 1976, Keers and Wescott 1977, Kjeldsen 2007, Svensson and Jones 2010); PDF regenerated. README section.
* Repository text: removed an institution name from two comments and a personal path from `wrf/06_run_ensemble.sh`.

## Unreleased (v0.6) – 4 December 2026 – validation against reported floods

* `scripts/groundsource_districts.py`: places localised reports (≤ 50 km²) in the 39 districts (geoBoundaries outlines, saved to `data/raw/istanbul_districts_geoboundaries.geojson`). Reported flood days do not follow the model's district AAL (Spearman 0.01): Fatih, Beyoğlu, Şişli and Beşiktaş report many floods but have almost no low-HAND land, so the model misses surface-water flooding in the dense centre. Outputs: `outputs/tables/groundsource_districts*.csv|json`, `outputs/figures/groundsource_districts.png`.
* Working paper: new Section 5.7, abstract sentence, scorecard row, recommendation and future-work item; PDF regenerated. README section added.
* `scripts/groundsource_validation.py` (experimental): compares daily rainfall with 2,772 Istanbul flood reports (2009–2024) from Google's news-derived Groundsource dataset. On days with at least 3 reports (2011–2024, 172 days), the dam gauges exceeded 40 mm on 29 % of flood days against 6 % for ERA5 (critical success index 0.18 vs 0.05); both separate flood days from other days equally well by ranking (ROC AUC 0.81). Outputs: `outputs/tables/groundsource_*.csv|json`, `outputs/figures/groundsource_validation.png`.

## Unreleased (v0.5) – 2 December 2026 – first machine-learning component

* Working paper: new Section 5.6 (method, results table, Figure 8, interpretation), a model-development recommendation and a future-work item; PDF regenerated.
* `scripts/ml_bias_correction.py` (experimental, not used by `run_model.py`): gradient-boosted trees learn a correction of ERA5 daily rainfall from the ERA5 field around each of the 7 IBB dam gauges (2011–2024, 94 dam-years), followed by quantile mapping onto the gauge distribution; validated leave-one-dam-out (`outputs/tables/ml_bias_summary.json`, `ml_bias_cv.csv`, `outputs/figures/ml_bias_correction.png`).
* Result for annual-maximum daily rainfall, the quantity the hazard module fits: ML + quantile mapping is unbiased (ratio of means 1.01) with a mean absolute error of 22.8 mm, against 23.4 mm for the v0.3 zonal factors (which were estimated from these same gauges, so in-sample) and 23.5 mm for one factor re-estimated without the held-out dam; correlation 0.26 vs 0.24. The gain is concentrated at four dams (Darlık −34 %, Elmalı −25 %, Ömerli −20 %, Alibey −13 % vs the zonal factor) but the method is much worse at Terkos (31 vs 13 mm), the northern coastal gauge, and gives no gain on heavy days (MAE 17.1 vs 17.0 mm).
* The trees alone predict a conditional mean and under-estimate annual maxima by about 30 %; quantile mapping is what makes them usable for extremes.
* Conclusion: with 7 gauges ML can learn part of the spatial pattern of ERA5's error but does not yet generalise reliably, so the zonal factors stay in the model. Next: train on the IBB/AKOM automatic weather stations (many more locations), then use the ML-corrected annual maxima (`outputs/tables/era5_annual_max_ml.csv`, median ML/ERA5 ratio 1.51, close to the zonal factors) as an alternative hazard in the uncertainty ensemble.

## Unreleased (v0.4) – 24 November 2026 – atmospheric model, more events, regional climate models

Following an advisor's suggestions: couple an atmospheric model with urban hydrology, test on more extreme events, use climate simulations for projections.

* `wrf/`: WRF-ARW re-run package (9/3/1 km, optional 333 m over Ayamama; ERA5 boundaries; Noah-MP with urban canopy), cases in `wrf/events.csv`, scripts to download ERA5, run WPS/WRF, compare WRF rainfall with stations and pass it through the cat model and the Ayamama building module. No WRF results yet.
* **First WRF run, 2009 (25 November 2026)**, 9/3/1 km, 60 h, on a university WRF server (`outputs/wrf/ist2009/`). 8 September (Çatalca storm): reproduced in time and intensity; 180 mm within 10 km of Çatalca over two days (observed 240 mm; ERA5 missed it); domain peaks 208 mm/day, 99 mm/h, 30 mm/10 min. 9 September (Ayamama/Olimpiyat storm): missed; WRF places that day's rain on the Asian side and the Black Sea coast, 9 mm at Olimpiyat (observed 175 mm) and 20 mm over the Ayamama basin, so the building replay floods almost nothing. Median WRF/observed two-day ratio 0.44 at the nearest grid point, 0.79 within 10 km. Next: re-initialise at 8 Sep 12 UTC and run a small ensemble.
* **WRF run, October 2026 (26 November 2026)**, 9/3/1 km, 84 h (`outputs/wrf/ist2026/`). The organised system is reproduced well: event totals at the 10 IBB/AKOM stations have a median WRF/observed ratio of 1.01 (range 0.58 Eyüpsultan – 1.75 Arnavutköy), against 1.4–3.3× underestimation by ERA5. Peaks 305 mm/day, 108 mm/h, 35 mm/10 min; Ayamama basin mean 123 mm; illustrative portfolio loss EUR 7.5 m (about 1-in-23). Building replay floods 5,613 buildings in the Ayamama box (not validated: no published 2026 depths). Conclusion so far: WRF is reliable for organised systems, while the location of stationary convective cells (2009) is uncertain.
* **2009 re-initialised run `ist2009r` (start 8 Sep 12 UTC):** the 9 September Ayamama core is still missed (Olimpiyat 7 mm vs 175 mm observed; Ayamama basin 5 mm). The initial time is not the cause; a 6-member physics/stochastic ensemble (`wrf/06_run_ensemble.sh`, `wrf/ensemble/`) is queued.
* **2009 ensemble, first members (28 November 2026)** (`outputs/wrf/ensemble/`): e2 Morrison and e5 (no convection scheme at 3 km) also miss the 9 September Ayamama core (Olimpiyat within 10 km: 29 mm vs 175 mm observed; Ayamama basin mean 11 and 7 mm vs about 150 mm). MYNN members e3/e4 crashed at the first step on this WRF build (SIGABRT in mynn_bl_driver) and are replaced by MYJ members e3b/e4b. ist2015 was stopped externally at 29 Sep 14 UTC (no model error) and is re-queued. e6 (SKEBS, seed 11) misses it too (Olimpiyat 27 mm, Ayamama 8 mm): the location error is systematic, not random. Working hypothesis: the trigger is missing from the ERA5 initial and boundary fields; next steps are NCEP FNL initial conditions and WRFDA assimilation of radar and gauges.
* **Simulator: new "WRF events" tab (29 November 2026)** (`docs/simulator/index.html`, also at `#wrf`): the six WRF events with type (organised / convective), peak daily, hourly and 10-minute rainfall and verification, the 7-member 2009 ensemble against the Olimpiyat gauge, and what it means for warnings. Display only: WRF does not yet enter the AAL, 1-in-200 or TVaR figures, which are unchanged.
* **2009 ensemble complete, 7 members (29 November 2026)** (`wrf/07_ensemble_summary.py`, `outputs/wrf/ensemble/ens_2009_summary.csv`, `ens_2009_members.png`): the last members e3b (MYJ PBL) and e4b (Morrison + MYJ) also miss the 9 September Ayamama core (Olimpiyat within 10 km 22 and 30 mm, Ayamama basin mean 3.0 and 8.6 mm, vs 175 and about 150 mm observed). All 7 members place 9 September rain away from the basin, most on the Asian side (domain maxima 74–201 mm/day). The table is now produced by one script for all members; e5 Olimpiyat 29.1 → 31.1 mm and the European-side median ratios change slightly as a result. Conclusion unchanged: a systematic initial-condition problem, not physics; next FNL initial conditions and WRFDA.
* **Extra events 2015-09-29 and 2016-11-28, and a pattern across all six events (29 November 2026)** (`outputs/wrf/extra/wrf_vs_era5_extra_events.csv`): organised systems agree with ERA5 or gauges (2016 cell correlation 0.80, 2011 0.65, 2026 gauge ratio 1.01); convective days do not (2015 correlation 0.01 with WRF peaks of 331 mm/day and 161 mm/h, 2017 0.20, 2009 Ayamama core missed in every member). WRF is reliable for organised systems; for convective storms it produces the intensity but not the location. ist2015 re-run completed after an external stop.
* **Extra events 2017-07-18 and 2011-08-11 (27 November 2026)**, compared with ERA5 only (no station data yet; `outputs/wrf/extra/`): 2011 (organised): WRF and ERA5 agree on the pattern (cell correlation 0.65), WRF more intense (206 vs 126 mm/day). 2017 (summer convective): patterns disagree (0.20); WRF peaks of 435 mm/day and 231 mm/h are offshore and need gauge data before use.
* `wrf/05_run_queue.sh`: downloads several cases, removes the CDS key, then runs them one after another; new case `ist2009r` (2009 re-initialised at 8 Sep 12 UTC).
* WRF fixes found on the shared server: the WPS `Vtable.ECMWF` there holds GFS codes, so the package ships its own `wrf/Vtable.ECMWF.ERA5`; MPI tasks 24 (28 physical cores); the run script stops on the first error and links only model tables, never other users' files.
* `scripts/extreme_event_catalogue.py`: the 25 largest independent ERA5 rainfall days 1950–2026 over Istanbul (`outputs/tables/extreme_event_catalogue.csv`). 8–9 September 2009 is not among them, which shows how ERA5 misses convective storms.
* `scripts/cordex_change_factors.py`: EURO-CORDEX EUR-11 change factors for annual-maximum daily rainfall per cell (three GCM-RCM pairs, 2041–2070 and 2071–2100 vs 1981–2010) to replace the fixed 7 %/°C scaling. Not run yet.

## v0.3.1 – 22 November 2026 – sources for October 2026

* **October 2026 station totals now come from one official statement.** Before: values from two news articles with different time windows (dunya.com, cnbce.com). Now: the İBB statement of 15 October 2026 (AKOM Meteoroloji data), for one event total, 7 → 10 stations (Olimpiyat, AKOM Kâğıthane and Çekmeköy Ömerli added, with coordinates from the IBB AWOS list). ERA5 ratio 1.2–3.2× → **1.4–3.3×**; return periods and the portfolio loss do not use these values and are unchanged.
* The 186 mm/24 h and 273 mm figures are cited to the MGM press release of 15 October 2026; the 1,277 flooding reports to the İstanbul Valiliği statement (AA wire). Where an institution has not published the statement on its own site, the link goes to a full-text copy (AA wire, ForInvest, Evrensel/ANKA) and is labelled as such; news articles with their own figures are no longer used.

## v0.3 – 22 November 2026 – review revision

Response to an expert review of v0.2. All data used are official or open sources; MGM data supplied for research are used for analysis only and are not redistributed.

### Hazard
* **ERA5 correction: single factor 1.8 → zonal factors 1.69 (European side) and 1.41 (Asian side), Bosphorus column 1.55.** Estimated from IBB dam gauges vs ERA5 over the same years 2011–2023 (7 gauges, 6 cells, 91 station-years; `scripts/bias_matched_period.py`, `outputs/tables/bias_matched_period.csv`). The factor now has an uncertainty range (P5–P95 = ×0.89–×1.13) that enters the results. *Why:* the v0.2 factor rested on all-time records at 5 stations in 3 cells and on one event-day comparison that used the wrong ERA5 day.
* **ERA5 on single events re-checked with event-day values.** `scripts/era5_event_check.py` compares ERA5 on the event days (UTC and 06–06 UTC) with the 2009 station totals and lists stations per ERA5 cell. `scripts/era5_vs_mgm_2009.py` repeats the check with MGM hourly gauges over identical 48-hour windows (ratios 1.5–6.3 on the European side, below 1 on the Asian side).
* **Correlation length 60 km → 40 km**, tested at 20–60 km. Evidence: MGM radar, 2009 storm, e-folding about 22 km (`scripts/radar_2009_footprint.py`); dam gauges, daily rainfall about 51 km and annual maxima about 34 km.

### Exposure and validation
* **OSM gap fill in the Ayamama basin** with 68,159 Microsoft Global ML Building Footprints (ODbL) that do not overlap OSM (`scripts/gapfill_buildings_ms.py`). OSM held about one third of the buildings in the box.
* **Point-by-point 2009 validation** at the five survey locations (Nominatim-geocoded; `outputs/building_level/validation_2009_pointwise.csv`): MAE 0.40 m, bias −0.38 m for the median depth at four locations; the Çobançeşme culvert backwater is reported as not representable. Channel stage and building depth are reported separately.
* **2009 is now labelled the calibration event.**
* **Independent hazard check with 13–15 October 2026** (ERA5 10–20 Oct 2026 downloaded from CDS, `data/events/era5_tp_2026-10-10_20.nc`; `scripts/event_2026_return_period.py`): reported totals are 1.4–3.3× ERA5; ERA5 has its largest day since 1950 in one cell; model return periods 20–115 years by cell; portfolio loss about EUR 14 m (about 1-in-70). The reported 186 mm/24 h would be a 650–770-year value in the model at the Bosphorus, which points to a light tail there. Depth validation for 2026 still needs AKOM and Sentinel-1 data.

### Uncertainty
* **40-run epistemic ensemble** (`scripts/epistemic_uncertainty.py`): central values and 90 % ranges, reported separately from the Monte Carlo error of the 50,000-year run.
* New sensitivity cases: ERA5 correction P5/P95, correlation 20/60 km, v0.2 settings (reproduce the v0.2 results exactly: AAL 2.08, 1-in-200 32.2 EUR m).

### Extreme-value diagnostics
* `scripts/extreme_value_diagnostics.py`: bootstrap 90 % CI of the GEV 100- and 200-year levels (about ±15 %), Mann-Kendall stationarity test (no significant trend in ERA5 annual maxima), POT/GPD cross-check (100-year levels within −15 % to +12 % of the GEV).
* Loss definitions stated explicitly: insured loss of the illustrative portfolio after the deductible, before reinsurance; not economic loss.

### Results (illustrative EUR 5 bn portfolio)
| | v0.2 | v0.3 reference run | v0.3 central (90 % range) |
|---|---:|---:|---:|
| AAL (EUR m) | 2.08 | 1.19 | 1.6 (0.9–3.9) |
| 1-in-200 (EUR m) | 32.2 | 21.9 | 34 (24–49) |
| TVaR 99.5 % (EUR m) | 63.7 | 39.8 | 53 (40–77) |

Of the change in the reference 1-in-200 loss (32.2 → 21.9), the ERA5 factors account for 32.2 → 24.0 and the shorter correlation length for the rest. The central value is higher than the reference run because the reference portfolio is one of the least flood-exposed realisations.

### Communication
* Simulator: Turkish and English, P5–P95 band, new ERA5 lever (multiplier around the gauge-based factors), research-prototype notice, removed the sentence "ERA5 sees about half of station extremes".
* Climate results are worded as "under this model's 7 %/°C assumption", not as projections.
* README: one licence table; results table with ranges.

## v0.2 – first public release, 22 November 2026
* Portfolio model with ERA5 hazard (single bias factor 1.8), illustrative portfolio, JRC curves, EP curve, AAL, 1-in-200, Oasis and CLIMADA exports.
* Building-level module with the 2009 replay, regional GEV shape, 400 mm cap, separate hazard and exposure random streams, uncertainty tornado, paper, interactive simulator.
