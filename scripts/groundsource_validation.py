"""
Does rainfall tell flood days from dry days in Istanbul? A check against reported floods (v0.6, experimental).

Ground truth: Google Research's Groundsource dataset of flood events extracted from news reports
  (2000-2026, CC BY 4.0, Zenodo DOI 10.5281/zenodo.18647054). Used here through the enriched copy with
  decoded polygon centroids (Hugging Face: rdjarbeng/groundsource-enriched), saved to
  data/external/groundsource/groundsource_enriched.parquet (not in the repo; see data/README.md).
  Records whose centroid falls in the Istanbul box (lon 27.95-29.95, lat 40.80-41.60) are kept.
  News-derived: the authors estimate ~75 % precision, and coverage grows with news volume after 2014.

Rainfall:
  ERA5 hourly rainfall summed to 04-04 UTC days (07-07 local, as Turkish gauges), maximum over the
  Istanbul cells; and IBB daily rainfall at 7 water-supply dams (2011-2024), maximum over dams.

Question: on how many reported flood days did each rainfall source show heavy rain (day t or t-1),
  and how well does it separate flood days from the other days (ROC AUC)? Flood days are counted
  twice: any report, and days with >= 3 separate reports (more robust to false positives).

Outputs:
  outputs/tables/groundsource_istanbul_days.csv     one row per day: reports, ERA5 max, gauge max
  outputs/tables/groundsource_skill.csv             hit rate / false alarms by threshold and source
  outputs/tables/groundsource_summary.json          headline numbers
  outputs/figures/groundsource_validation.png       reports per year and month; rain on flood vs other days
"""
import os, sys, json, warnings
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(__file__))
from ml_bias_correction import era5_daily, DAMS
warnings.filterwarnings("ignore")

BOX = dict(lon=(27.95, 29.95), lat=(40.80, 41.60))
Y0, Y1 = 2009, 2024                     # years with both news coverage and ERA5 on disk
THR = [10, 20, 30, 40, 50, 60]

def reports():
    df = pd.read_parquet("data/external/groundsource/groundsource_enriched.parquet",
                         columns=["uuid", "start_date", "longitude", "latitude", "area_km2"])
    ist = df[df.longitude.between(*BOX["lon"]) & df.latitude.between(*BOX["lat"])].copy()
    ist["date"] = pd.to_datetime(ist.start_date)
    return ist

def skill(flood, rain, thr):
    hit = (flood & (rain >= thr)).sum(); miss = (flood & (rain < thr)).sum()
    fa = (~flood & (rain >= thr)).sum()
    pod = hit / max(hit + miss, 1); far = fa / max(hit + fa, 1); csi = hit / max(hit + miss + fa, 1)
    return dict(threshold_mm=thr, hits=int(hit), misses=int(miss), false_alarms=int(fa),
                hit_rate=round(pod, 3), false_alarm_ratio=round(far, 3), csi=round(csi, 3))

if __name__ == "__main__":
    os.makedirs("outputs/tables", exist_ok=True); os.makedirs("outputs/figures", exist_ok=True)
    ist = reports()
    n_all = len(ist)
    per_day = ist.groupby("date").size().rename("reports")

    _, loc, *_ = era5_daily(range(Y0, Y1 + 1))
    era = loc.max(axis=1).rename("era5_max")
    era.index = pd.to_datetime(era.index)
    g = pd.read_excel("data/ibb/ibb_dam_rainfall_daily.xlsx"); g["Tarih"] = pd.to_datetime(g["Tarih"])
    dams = [d for d in DAMS if d in g.columns]
    gmax = g.set_index("Tarih")[dams].where(lambda x: x >= 0).max(axis=1).rename("gauge_max")

    D = pd.DataFrame(index=pd.date_range(f"{Y0}-01-01", f"{Y1}-12-31", freq="D"))
    D = D.join(per_day).join(era).join(gmax)
    D["reports"] = D.reports.fillna(0).astype(int)
    for c in ("era5_max", "gauge_max"):                 # rain on the day or the day before
        D[c + "_2d"] = D[c].rolling(2, min_periods=1).max()
    D.index.name = "date"
    D.to_csv("outputs/tables/groundsource_istanbul_days.csv", float_format="%.1f")

    rows, summ = [], {"records_in_box_all_years": int(n_all),
                      "records_used": int(D.reports.sum()), "period": f"{Y0}-{Y1}"}
    for label, flood in (("any_report", D.reports >= 1), ("3plus_reports", D.reports >= 3)):
        summ[f"flood_days_{label}"] = int(flood.sum())
        for src, col, sub in (("ERA5", "era5_max_2d", D.index.year >= Y0),
                              ("ERA5 (gauge years)", "era5_max_2d", D.gauge_max.notna()),
                              ("Dam gauges", "gauge_max_2d", D.gauge_max.notna())):
            m = sub & D[col].notna(); f, r = flood[m], D.loc[m, col]
            summ[f"auc_{label}_{src}"] = round(float(roc_auc_score(f, r)), 3)
            summ[f"median_rain_flood_days_{label}_{src}"] = round(float(r[f].median()), 1)
            for t in THR:
                rows.append(dict(flood_definition=label, source=src, **skill(f.values, r.values, t)))
    pd.DataFrame(rows).to_csv("outputs/tables/groundsource_skill.csv", index=False)
    json.dump(summ, open("outputs/tables/groundsource_summary.json", "w"), indent=2, ensure_ascii=False)

    # figure
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
    yr = ist.groupby(ist.date.dt.year).size(); ax[0].bar(yr.index, yr.values, color="#14213d")
    ax[0].set_title("Istanbul flood reports per year (Groundsource)"); ax[0].set_ylabel("records")
    mo = ist.groupby(ist.date.dt.month).size().reindex(range(1, 13), fill_value=0)
    ax[1].bar(mo.index, mo.values, color="#e8a13a"); ax[1].set_xticks(range(1, 13))
    ax[1].set_title("Reports by month"); ax[1].set_xlabel("month")
    m = D.gauge_max_2d.notna(); fl = D.reports >= 3
    data = [D.loc[m & ~fl, "era5_max_2d"], D.loc[m & fl, "era5_max_2d"],
            D.loc[m & ~fl, "gauge_max_2d"], D.loc[m & fl, "gauge_max_2d"]]
    bp = ax[2].boxplot(data, labels=["ERA5\nother", "ERA5\nflood", "gauges\nother", "gauges\nflood"],
                       showfliers=False, patch_artist=True)
    for b, c in zip(bp["boxes"], ["#c9ccd6", "#e8a13a", "#c9ccd6", "#1f6fe0"]): b.set_facecolor(c)
    ax[2].set_ylabel("max daily rain, day or day before (mm)")
    ax[2].set_title(f"Rain on flood days (>=3 reports), {D.index[m].year.min()}-{D.index[m].year.max()}")
    fig.tight_layout(); fig.savefig("outputs/figures/groundsource_validation.png", dpi=150)
    print(json.dumps(summ, indent=2, ensure_ascii=False))
