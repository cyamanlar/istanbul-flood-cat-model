"""Selection check for the heavy-rain sample (v0.10.1, review of 25 Dec 2026).

The benchmark's heavy-rain days are selected on ERA5 (98th percentile of the 07-07 cell value,
declustered by two days), as they would be in application. Conditioning on the predictor makes the
gauge/ERA5 ratio on those days biased low by construction (regression to the mean): days on which
ERA5 is high by chance enter the sample. This script compares, per season, the gauge/ERA5 ratio
(sum over days) on days selected on ERA5 with the ratio on days selected the same way on the gauge.
Ratios are descriptive. Forecasts are not scored on gauge-selected days, because scoring only cases
selected on the observation rewards forecasts that always predict extremes (forecaster's dilemma,
Lerch et al. 2017); the proper evaluation of heavy gauge rain is the threshold-weighted CRPS on all
ERA5-wet days, reported in outputs/tables/ml_benchmark.json.
Output: outputs/tables/selection_check.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"
PCT, GAP = 98, 2
SEASON = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA",
          9: "SON", 10: "SON", 11: "SON"}


def select(D, col):
    keep = []
    for dam, d in D.groupby("dam"):
        thr = np.percentile(d[col], PCT)
        c = d[d[col] >= thr].sort_values(col, ascending=False)
        taken = []
        for i, r in c.iterrows():
            if all(abs((r.date - t).days) > GAP for t in taken):
                taken.append(r.date); keep.append(i)
    return D.loc[keep]


def ratios(S):
    S = S.assign(season=S.date.dt.month.map(SEASON),
                 half=np.where(S.date.dt.month.isin([10, 11, 12, 1, 2, 3]), "cold_Oct_Mar", "warm_Apr_Sep"))
    r = {"all": {"n": int(len(S)), "gauge_to_era5": round(float(S.gauge.sum() / S.r_loc.sum()), 3)}}
    for key in ["half", "season"]:
        for g, s in S.groupby(key):
            r[g] = {"n": int(len(s)), "gauge_to_era5": round(float(s.gauge.sum() / s.r_loc.sum()), 3),
                    "median_gauge_mm": round(float(s.gauge.median()), 1), "median_era5_mm": round(float(s.r_loc.median()), 1)}
    return r


def main():
    D = pd.read_csv(TAB / "dam_daily_era5.csv", parse_dates=["date"])
    D = D[D.year <= 2023].copy()
    out = {"selected_on_era5": ratios(select(D, "r_loc")), "selected_on_gauge": ratios(select(D, "gauge"))}
    (TAB / "selection_check.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
