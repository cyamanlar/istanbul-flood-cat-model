# Confirmation plan (fixed before any new data is seen)

Written on 1 January 2027, before any station data from the Turkish State Meteorological Service (MGM) or any IBB dam data after 2023 has been received or looked at. The git commit and release that first contain this file are its timestamp. Any later change to it is listed under "Deviations" at the end, with its date and reason, and the original text stays above.

## Why this plan exists

The benchmark in `docs/paper.md` Section 5.6 is exploratory: the heavy-rain sample replaced the annual maxima after these showed no significant difference, and the sample definition and the list of methods were fixed over several rounds of analysis and review. The censored-normal EMOS gain on heavy-rain days (CRPS skill +0.121, 95 % interval 0.043–0.196; wild cluster bootstrap over years p = 0.007, 0.06 after Holm adjustment over nine methods; `outputs/tables/ml_benchmark.json`, `outputs/tables/wild_cluster_bootstrap.json`) is therefore a hypothesis, not a finding. This plan tests it once, on data that played no part in choosing it.

## Frozen analysis

Everything below is as implemented in `scripts/ml_benchmark.py` at commit 2ec5a40 (the commit before this file). No setting is changed for the confirmation.

- **Predictand:** daily gauge rainfall on the 07–07 local day (04–04 UTC); MGM hourly or synoptic values are summed to the same day.
- **Predictors:** the ten predictors of the benchmark (`FEATS`): ERA5 rainfall at the cell, its neighbourhood maximum and mean, the hourly maximum, wet hours, the days before and after, and the season as sine and cosine of the month. No location variables.
- **Sample (heavy-rain days):** days on which ERA5 at the gauge's cell reaches that cell's 98th percentile over all available years, declustered by two days. The threshold uses ERA5 only.
- **Method under test:** censored-normal EMOS with the benchmark's settings (point mass at zero, log-link spread, ridge penalty, fitted by minimum CRPS).
- **Reference:** the gauge climatology as defined in the benchmark (empirical distribution of the training gauges).
- **Score:** CRPS, integrated on a 0.5 mm grid as in the benchmark; skill = 1 − CRPS(method) / CRPS(reference).

## Confirmation data

1. **Independent gauges (H1a):** MGM automatic and synoptic stations inside the Istanbul ERA5 domain used by the model, 2011 onward, with at least 330 daily values in a year (the rule of `scripts/gauge_qc.py`). Stations are chosen by these rules only, before their rainfall is looked at. A station whose ERA5 cell holds one of the seven dam gauges is kept and reported separately.
2. **Later years at the dams (H1b):** the seven IBB dam gauges from 1 January 2024 onward, as far as data are available.

## Hypotheses and decision rules

**H1 (primary, one test per data set).** EMOS trained on the seven dam gauges 2011–2023 with the frozen settings, and applied without refitting, has positive CRPS skill against the reference on heavy-rain days at the new data.

- H1a (new gauges): the reference is the climatology of the seven training dams, as in the benchmark; a station-own climatology is reported as a sensitivity.
- H1b (dams 2024 onward): the reference is the 2011–2023 climatology of the same dams.
- **Test:** wild cluster bootstrap over years (six-point weights, 99,999 draws), two-sided, α = 0.05. H1a and H1b are tested separately; no multiplicity adjustment, because each is the single pre-stated test for its data set.
- **Confirmed** if the skill is positive, p < 0.05 and the 95 % interval excludes 0.
- **Not confirmed** if the interval includes 0. This is reported as the main result, in the paper and the README, with the same prominence as a confirmation.
- **Minimum size:** at least 100 heavy-rain cases on at least 8 distinct years. With fewer, the result is reported as inconclusive and no test is claimed.

**H2 (secondary, exploratory).** Adding ERA5 convective predictors (CAPE, total column water vapour, 850 hPa wind speed and direction, on the same day and cell) to EMOS, the quantile regression forest and quantile boosting improves their CRPS on heavy-rain days under leave-one-dam-and-year-out validation on the 2011–2023 dam data. Tested per method with the wild cluster bootstrap over years and Holm adjustment over the three methods. Hyperparameters are those of the benchmark; none is tuned.

**H3 (secondary, descriptive).** Hourly areal reduction factors computed from MGM hourly gauges (and, if supplied, radar), with the multi-storm definition of the paper, lie within the WRF and FSR range at 1 h (ARF about 0.58–0.68). Reported with bootstrap intervals over storms; no significance test is claimed.

**H4 (primary comparison with the strongest rival).** On the 589 heavy-rain dam cases of the benchmark, and on the H1 data sets, the ERA5-ecPoint 24 h rainfall distribution (Pillosu et al. 2026), taken at the ERA5 cell of each gauge, is scored with the same CRPS against the same reference as the frozen EMOS. The difference EMOS − ERA5-ecPoint in CRPS skill is tested with the wild cluster bootstrap over years, two-sided, α = 0.05. If ERA5-ecPoint is as good or better (interval includes 0 or lies below it), this is reported as the main result for the correction: the local method then adds nothing over a global product. ERA5-ecPoint is used as delivered, with no local tuning. If its accumulation day differs from the 07–07 local day, the nearest available day is used and the shift is reported.

## What will be reported

All of H1a, H1b, H2, H3 and H4, whatever their outcome; the list of stations used and excluded, with the reason for each; and every deviation from this plan.

## Deviations

- 1 January 2027: H4 added, still before any MGM, post-2023 dam or ERA5-ecPoint data had been received or looked at.
