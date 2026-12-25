"""Basic quality control of the IBB dam rain gauges, 2011-2023 (third independent review, 25 Dec 2026).

The gauges are municipal water-supply gauges read once a day in the morning (07-07 local day). They are
not reported to WMO, so they are independent of ERA5 (ERA5 assimilates no rain gauges outside the USA;
Hersbach et al. 2020). No raw MGM data are used here.

Checks per dam (all on the daily series used by scripts/ml_benchmark.py):
  completeness      share of days present in 2011-2023
  negative values   count of values < 0
  maxima            largest daily value and number of days >= 100 mm
  repeats           runs of >= 3 identical non-zero values (stuck reading or copied value)
  accumulations     a day >= 20 mm after >= 3 missing days (possible multi-day total)
  isolated heavy    gauge >= 40 mm while every other dam has < 5 mm and ERA5 at the dam's cell
                    (07-07 day and its 3x3 maximum) has < 5 mm (possible error or very local storm)
  neighbour check   Spearman correlation of wet-day totals with the mean of the other dams
Flags are listed, not removed: removing them would need the original records.

Input:  outputs/tables/dam_daily_era5.csv
Output: outputs/tables/gauge_qc.json, outputs/tables/gauge_qc_flags.csv
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"


def main():
    D = pd.read_csv(TAB / "dam_daily_era5.csv", parse_dates=["date"])
    D = D[D.year <= 2023]
    days = pd.date_range("2011-01-01", "2023-12-31", freq="D")
    G = D.pivot_table(index="date", columns="dam", values="gauge").reindex(days)
    E = D.pivot_table(index="date", columns="dam", values="r_loc").reindex(days)
    N = D.pivot_table(index="date", columns="dam", values="nb_max").reindex(days)
    out, flags = {}, []
    for dam in G.columns:
        g = G[dam]
        others = G.drop(columns=dam)
        r = {"completeness": round(float(g.notna().mean()), 4),
             "negative_values": int((g < 0).sum()),
             "max_mm": round(float(g.max()), 1),
             "date_of_max": str(g.idxmax().date()),
             "days_ge_100mm": int((g >= 100).sum()),
             "days_ge_40mm": int((g >= 40).sum())}
        # repeats of identical non-zero values
        v = g.fillna(-1).values
        run, reps = 1, 0
        for i in range(1, len(v)):
            if v[i] == v[i - 1] and v[i] > 0:
                run += 1
            else:
                if run >= 3:
                    reps += 1
                    flags.append(dict(dam=dam, date=str(days[i - 1].date()), check="repeat", value=float(v[i - 1]), run=run))
                run = 1
        r["repeat_runs_ge3"] = reps
        # possible accumulations after gaps
        miss = g.isna().astype(int)
        gap = miss.groupby((miss == 0).cumsum()).cumsum().shift(1).fillna(0)
        acc = (g >= 20) & (gap >= 3)
        r["possible_accumulations"] = int(acc.sum())
        for d in g.index[acc]:
            flags.append(dict(dam=dam, date=str(d.date()), check="after_gap", value=float(g[d]), run=int(gap[d])))
        # isolated heavy days
        iso = (g >= 40) & (others.max(axis=1) < 5) & (E[dam] < 5) & (N[dam] < 5)
        r["isolated_heavy_days"] = int(iso.sum())
        for d in g.index[iso]:
            flags.append(dict(dam=dam, date=str(d.date()), check="isolated_heavy", value=float(g[d]), run=0))
        # neighbour consistency on wet days
        m = (g >= 1) & others.mean(axis=1).notna()
        r["spearman_with_other_dams_wet_days"] = round(float(g[m].corr(others.mean(axis=1)[m], method="spearman")), 3)
        out[dam] = r
    tot = {k: int(sum(v[k] for v in out.values())) for k in
           ["negative_values", "days_ge_100mm", "repeat_runs_ge3", "possible_accumulations", "isolated_heavy_days"]}
    tot["days_ge_40mm"] = int(sum(v["days_ge_40mm"] for v in out.values()))
    res = {"period": "2011-2023", "per_dam": out, "totals": tot,
           "note": "Flags are listed, not removed. Isolated heavy days can be real local convection."}
    (TAB / "gauge_qc.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    pd.DataFrame(flags).to_csv(TAB / "gauge_qc_flags.csv", index=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
