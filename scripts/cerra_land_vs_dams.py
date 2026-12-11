"""
Does a 5.5 km gauge-corrected reanalysis close the gap between ERA5 and the dam gauges?

Compares CERRA-Land daily precipitation (scripts/download_cerra_land.py) with
  (1) IBB daily rainfall at the 7 water-supply dams, 2011-2023: annual maxima in the dam's cell,
      zonal gauge/reanalysis factors (ratio of mean annual maxima, as for ERA5: Europe 1.69,
      Asia 1.41) and the day offset that best matches the two daily series;
  (2) the areal-reduction factor at ERA5 scale: annual maximum of the 0.25 deg block mean divided
      by the mean of the cells' own annual maxima (FEH formula at 588 km2: 0.908);
  (3) Groundsource flood days (>= 3 reports): share of days above 40 mm and ROC AUC, next to
      gauges and ERA5 (outputs/tables/groundsource_istanbul_days.csv).

    python scripts/cerra_land_vs_dams.py
Outputs: outputs/tables/cerra_land_vs_dams.csv, outputs/tables/cerra_land_summary.json,
         outputs/figures/cerra_land_vs_dams.png
"""
import json, os, sys, warnings

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd, xarray as xr

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
DAMS = {  # as in scripts/bias_matched_period.py: name in file: (lat, lon)
    "Ömerli": (41.04, 29.35), "Darlik": (41.09, 29.58), "Elmali": (41.08, 29.10),
    "Terkos": (41.33, 28.60), "B.çekmece": (41.05, 28.55), "Sazlidere": (41.13, 28.69),
    "Alibey": (41.10, 28.92)}

ERA5_FACTOR = {"Europe": 1.69, "Asia": 1.41}
FEH_ARF_588 = 0.908
Y0, Y1 = 2011, 2023


def load():
    ds = xr.open_dataset("data/hazard/cerra_land/cerra_land_tp_daily_istanbul.nc")
    return ds.tp


def dams():
    g = pd.read_excel("data/ibb/ibb_dam_rainfall_daily.xlsx")
    g["Tarih"] = pd.to_datetime(g["Tarih"])
    return g.set_index("Tarih")


def main():
    tp = load()
    days = pd.DatetimeIndex(tp.time.values).normalize()
    tp = tp.assign_coords(time=days)
    g = dams()
    rows, lags = [], []
    for dam, (la, lo) in DAMS.items():
        c = tp.sel(lat=la, lon=lo, method="nearest").to_series()
        s = g[dam].astype(float)
        both = pd.concat({"gauge": s, "cerra": c}, axis=1).loc[f"{Y0}":f"{Y1}"]
        for lag in (-1, 0, 1):                       # which day stamp matches the gauge day?
            r = both.gauge.corr(both.cerra.shift(lag))
            lags.append(dict(dam=dam, lag=lag, r=r))
        both["year"] = both.index.year
        for y, b in both.groupby("year"):
            if b.gauge.count() >= 330 and b.cerra.count() >= 330:
                rows.append(dict(dam=dam, side="Europe" if lo < 29.0 else "Asia", year=y,
                                 gauge_amax=b.gauge.max(), cerra_amax=b.cerra.max()))
    lag = pd.DataFrame(lags).groupby("lag").r.mean()
    best = int(lag.idxmax())
    d = pd.DataFrame(rows); d["ratio"] = d.gauge_amax / d.cerra_amax
    os.makedirs("outputs/tables", exist_ok=True); os.makedirs("outputs/figures", exist_ok=True)
    d.round(2).to_csv("outputs/tables/cerra_land_vs_dams.csv", index=False)

    summ = {"period": f"{Y0}-{Y1}", "dam_years": int(len(d)),
            "daily_corr_by_day_offset": {str(k): round(float(v), 3) for k, v in lag.items()},
            "best_day_offset": best}
    rng = np.random.default_rng(1)
    for side, f in ERA5_FACTOR.items():
        z = d[d.side == side]
        fac = z.gauge_amax.mean() / z.cerra_amax.mean()
        yrs = z.year.unique(); boot = []
        for _ in range(2000):                          # resample whole years (dams share storms)
            pick = rng.choice(yrs, len(yrs))
            zz = pd.concat([z[z.year == y] for y in pick])
            boot.append(zz.gauge_amax.mean() / zz.cerra_amax.mean())
        summ[f"factor_{side}_CERRA"] = round(float(fac), 2)
        summ[f"factor_{side}_CERRA_90ci"] = [round(float(x), 2) for x in np.percentile(boot, [5, 95])]
        summ[f"factor_{side}_ERA5"] = f

    # areal reduction at ERA5 scale: 5 x 5 cells of 0.05 deg = one 0.25 deg block
    blk = tp.coarsen(lat=5, lon=5, boundary="trim")
    am_block = blk.mean().groupby("time.year").max()
    am_cells = tp.groupby("time.year").max().coarsen(lat=5, lon=5, boundary="trim").mean()
    arf = (am_block / am_cells).mean("year")
    summ["arf_24h_0.25deg_CERRA_median"] = round(float(arf.median()), 3)
    summ["arf_24h_FEH_588km2"] = FEH_ARF_588

    gs = "outputs/tables/groundsource_istanbul_days.csv"
    if os.path.exists(gs):
        D = pd.read_csv(gs, parse_dates=["date"]).set_index("date")
        bm = tp.max(["lat", "lon"]).to_series().shift(best)
        D["cerra_max"] = bm.reindex(D.index)
        D["cerra_max_2d"] = pd.concat([D.cerra_max, D.cerra_max.shift(1)], axis=1).max(axis=1)
        m = D.gauge_max_2d.notna() & D.cerra_max_2d.notna(); fl = D.reports >= 3
        from sklearn.metrics import roc_auc_score
        for src, col in (("gauges", "gauge_max_2d"), ("ERA5", "era5_max_2d"), ("CERRA", "cerra_max_2d")):
            summ[f"flood_days_share_above_40mm_{src}"] = round(float((D.loc[m & fl, col] > 40).mean()), 3)
            summ[f"auc_3plus_reports_{src}"] = round(float(roc_auc_score(fl[m], D.loc[m, col])), 3)
        summ["flood_days_3plus_used"] = int((m & fl).sum())
    json.dump(summ, open("outputs/tables/cerra_land_summary.json", "w"), indent=2)
    print(json.dumps(summ, indent=2))

    fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
    for side, col in (("Europe", "#1f4e79"), ("Asia", "#d9822b")):
        z = d[d.side == side]
        ax[0].scatter(z.cerra_amax, z.gauge_amax, s=18, color=col, label=f"{side}: factor {summ[f'factor_{side}_CERRA']}"
                      f" (ERA5 {ERA5_FACTOR[side]})")
    m_ = float(max(d.gauge_amax.max(), d.cerra_amax.max())) * 1.05
    ax[0].plot([0, m_], [0, m_], color="grey", lw=0.8)
    ax[0].set(xlabel="CERRA-Land annual max (mm/day)", ylabel="Dam gauge annual max (mm/day)",
              title="Dam gauges vs CERRA-Land, 2011-2023"); ax[0].legend(frameon=False, fontsize=8)
    arf.plot(ax=ax[1], cmap="viridis", vmin=0.7, vmax=1.0, cbar_kwargs={"label": "24 h ARF"})
    ax[1].set_title(f"Areal reduction at 0.25 deg (median {summ['arf_24h_0.25deg_CERRA_median']}, FEH {FEH_ARF_588})")
    fig.tight_layout(); fig.savefig("outputs/figures/cerra_land_vs_dams.png", dpi=150)
    print("wrote outputs/figures/cerra_land_vs_dams.png")


if __name__ == "__main__":
    main()
