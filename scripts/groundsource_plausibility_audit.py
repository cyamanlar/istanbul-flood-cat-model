"""Rain plausibility audit of Groundsource flood-report days in Istanbul (editor's review, item 1).

Groundsource holds dates and areas extracted from news by a language model, not the
article text, so a manual check of each report's wording is not possible from the
dataset. As a reproducible proxy for local precision, this script asks how many report
days had essentially no rain on the day or the day before in either ERA5 or the IBB dam
gauges. Such days are either date errors, floods without rain (pipe bursts, overflowing
reservoirs, sea surge) or false extractions; they bound the share of reports that can be
rain-driven floods.

Input:  outputs/tables/groundsource_istanbul_days.csv
Output: outputs/tables/groundsource_plausibility_audit.json
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"


def shares(df, col="rain2d", thresholds=(2, 5, 10)):
    return {f"lt_{t}mm": round(float((df[col] < t).mean()), 3) for t in thresholds}


def main():
    d = pd.read_csv(TAB / "groundsource_istanbul_days.csv", parse_dates=["date"])
    r = d[d.reports > 0].copy()
    # wettest of ERA5 (city box) and the dam gauges, on the report day or the day before
    r["rain2d"] = r[["era5_max_2d", "gauge_max_2d"]].max(axis=1, skipna=True)
    gauge_years = r.gauge_max_2d.notna()
    out = {
        "period": f"{d.date.min().date()} to {d.date.max().date()}",
        "report_days": int(len(r)),
        "report_days_with_gauge_data": int(gauge_years.sum()),
        "all_report_days": shares(r),
        "report_days_gauge_years": shares(r[gauge_years]),
        "days_with_3plus_reports": {"n": int((r.reports >= 3).sum()), **shares(r[r.reports >= 3])},
        "days_with_1_report": {"n": int((r.reports == 1).sum()), **shares(r[r.reports == 1])},
        "interpretation": (
            "Share of report days with less than the given rain in both ERA5 and the gauges "
            "(day or day before). One minus the 2 mm share is an upper bound on the share of "
            "report days that can be rain-driven floods; the dataset's own authors estimate "
            "about 75 % precision globally."
        ),
    }
    (TAB / "groundsource_plausibility_audit.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
