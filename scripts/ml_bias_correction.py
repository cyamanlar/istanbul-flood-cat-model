"""
ML bias correction of ERA5 daily rainfall against independent dam gauges (v0.5, experimental).

Question: can a machine-learning model, trained on the ERA5 rainfall field around a gauge,
correct ERA5 better than the fixed zonal factors the model uses now (1.69 European side,
1.55 Bosphorus column, 1.41 Asian side)?

Data
  Gauges: IBB daily rainfall at 7 water-supply dams, 2011-2024 (data/ibb/ibb_dam_rainfall_daily.xlsx,
          IBB Open Data Licence). Same dams and coordinates as scripts/bias_matched_period.py.
  ERA5:   hourly total precipitation, 32 cells at 0.25 deg (data/hazard/era5_raw/tp_levels_YYYY.nc).

Features (all from ERA5 rainfall alone, so the model can run on any cell and year):
  rain in the dam's cell on day t, t-1 and t+1; a 04-04 UTC day (07-07 local, as Turkish gauges
  are often read); max and mean of the 3x3 neighbourhood; max hourly rate; wet hours; month
  (sin/cos); cell latitude and longitude.
Model: gradient-boosted trees (scikit-learn HistGradientBoostingRegressor, Poisson loss), then
  quantile mapping of its output onto the training gauges. The trees alone predict a conditional
  mean, which smooths extremes (annual maxima came out about 30 % too low); the mapping restores
  the gauge distribution of daily rainfall.
Validation: leave-one-dam-out, so every score is for a gauge the model never saw.
Baselines: raw ERA5; the fixed zonal factor as used in the model (estimated from these same
gauges, so it is in-sample and flattered); one factor re-estimated without the held-out dam;
quantile mapping of raw ERA5 (no ML).
Scores: what the cat model uses, the annual maximum daily rainfall per dam and year
(ratio of means, mean absolute error), plus MAE on heavy days (gauge >= 20 mm).

Outputs
  outputs/tables/ml_bias_cv.csv              per dam-year annual maxima, all methods
  outputs/tables/ml_bias_summary.json        scores
  outputs/tables/era5_annual_max_ml.csv      ML-corrected annual maxima, 32 cells, 1950-2025 (experimental,
                                             not used by run_model.py)
  outputs/figures/ml_bias_correction.png
"""
import glob, json, os, warnings
import numpy as np, pandas as pd, xarray as xr
from sklearn.ensemble import HistGradientBoostingRegressor
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")

DAMS = {"Ömerli": (41.04, 29.35), "Darlik": (41.09, 29.58), "Elmali": (41.08, 29.10),
        "Terkos": (41.33, 28.60), "B.çekmece": (41.05, 28.55), "Sazlidere": (41.13, 28.69),
        "Alibey": (41.10, 28.92)}
def zone_factor(lon):           # the model's v0.3 zonal factors, by ERA5 cell longitude
    return 1.69 if lon <= 28.75 else (1.41 if lon >= 29.25 else 1.55)

# ---------- ERA5: hourly -> daily features for every cell ----------
def era5_daily(years):
    out = []
    for y in years:
        ds = xr.open_dataset(f"data/hazard/era5_raw/tp_levels_{y}.nc")
        tp = ds["tp"].clip(min=0) * 1000.0                                   # m -> mm per hour
        t = pd.DatetimeIndex(ds["valid_time"].values) - pd.Timedelta(hours=1)  # accumulation ends at valid_time
        arr = tp.values                                                       # time, lat, lon
        lat, lon = ds.latitude.values, ds.longitude.values
        day = t.normalize(); day7 = (t - pd.Timedelta(hours=4)).normalize()  # 04 UTC = 07 local
        d = {}
        for name, key in (("utc", day), ("loc", day7)):
            df = pd.DataFrame(arr.reshape(len(t), -1)); df["d"] = key
            d[name] = df.groupby("d").sum()
        dfm = pd.DataFrame(arr.reshape(len(t), -1)); dfm["d"] = day
        mx = dfm.groupby("d").max(); wet = (dfm.set_index("d") > 0.1).groupby(level=0).sum()
        out.append((d["utc"], d["loc"], mx, wet, lat, lon))
    # each yearly file ends at 00 UTC on 1 January, so the last hours of 31 December (UTC day) and of the
    # 31 December 07-07 day sit in the next file: combine the pieces of a day across files (fix of 25 Dec
    # 2026; before it, 31 December appeared twice with partial totals)
    utc = pd.concat([o[0] for o in out]).groupby(level=0).sum()
    loc = pd.concat([o[1] for o in out]).groupby(level=0).sum()
    mx = pd.concat([o[2] for o in out]).groupby(level=0).max()
    wet = pd.concat([o[3] for o in out]).groupby(level=0).sum()
    return utc, loc, mx, wet, out[0][4], out[0][5]

def features(utc, loc, mx, wet, lat, lon):
    nl, no = len(lat), len(lon); rows = []
    days = utc.index
    U = utc.values.reshape(len(days), nl, no)
    for i, la in enumerate(lat):
        for j, lo in enumerate(lon):
            k = i * no + j
            nb = U[:, max(i-1, 0):i+2, max(j-1, 0):j+2].reshape(len(days), -1)
            f = pd.DataFrame({"date": days, "lat": la, "lon": lo,
                              "r_t": U[:, i, j], "r_loc": loc[k].reindex(days).fillna(0).values,
                              "nb_max": nb.max(1), "nb_mean": nb.mean(1),
                              "hr_max": mx[k].values, "wet_h": wet[k].values})
            f["r_tm1"] = f.r_t.shift(1).fillna(0); f["r_tp1"] = f.r_t.shift(-1).fillna(0)
            rows.append(f)
    F = pd.concat(rows, ignore_index=True)
    m = F.date.dt.month; F["msin"] = np.sin(2*np.pi*m/12); F["mcos"] = np.cos(2*np.pi*m/12)
    return F
FEATS = ["r_t", "r_loc", "r_tm1", "r_tp1", "nb_max", "nb_mean", "hr_max", "wet_h", "msin", "mcos", "lat", "lon"]

def cell_of(la, lo, lat, lon):
    return float(lat[np.abs(lat - la).argmin()]), float(lon[np.abs(lon - lo).argmin()])

QS = np.linspace(0.5, 0.9999, 400)
def qm_fit(x, y):                       # empirical quantile map from x to y (wet half of the distribution)
    return np.quantile(x, QS), np.quantile(y, QS)
def qm_apply(v, q):
    xq, yq = q; v = np.asarray(v, float); out = np.interp(v, xq, yq)
    hi = v > xq[-1]; out[hi] = yq[-1] * v[hi] / max(xq[-1], 1e-6)             # beyond the top: constant ratio
    lo = v < xq[0]; out[lo] = v[lo] * yq[0] / max(xq[0], 1e-6)
    return out

def model():
    return HistGradientBoostingRegressor(loss="poisson", max_iter=400, learning_rate=0.05,
                                         max_leaf_nodes=31, min_samples_leaf=40, l2_regularization=1.0,
                                         random_state=0)

if __name__ == "__main__":
    os.makedirs("outputs/tables", exist_ok=True); os.makedirs("outputs/figures", exist_ok=True)
    # gauges
    g = pd.read_excel("data/ibb/ibb_dam_rainfall_daily.xlsx"); g["Tarih"] = pd.to_datetime(g["Tarih"])
    utc, loc, mx, wet, lat, lon = era5_daily(range(2011, 2025))
    F = features(utc, loc, mx, wet, lat, lon)
    rows = []
    for dam, (la, lo) in DAMS.items():
        cl, co = cell_of(la, lo, lat, lon)
        s = g[["Tarih", dam]].rename(columns={"Tarih": "date", dam: "gauge"}).dropna()
        f = F[(F.lat == cl) & (np.isclose(F.lon, co))].merge(s, on="date")
        f["dam"] = dam; rows.append(f)
    D = pd.concat(rows, ignore_index=True)
    D = D[D.gauge >= 0]
    D["year"] = D.date.dt.year
    ok = D.groupby(["dam", "year"]).gauge.transform("count") >= 330          # complete years only
    D = D[ok].copy()

    # leave-one-dam-out
    preds, single = [], {}
    for dam in DAMS:
        tr, te = D[D.dam != dam], D[D.dam == dam].copy()
        m = model().fit(tr[FEATS], tr.gauge)
        te["ml_raw"] = np.clip(m.predict(te[FEATS]), 0, None)
        te["ml"] = qm_apply(te.ml_raw, qm_fit(np.clip(m.predict(tr[FEATS]), 0, None), tr.gauge.values))
        te["era_qm"] = qm_apply(te.r_t, qm_fit(tr.r_t.values, tr.gauge.values))
        am_tr = tr.groupby(["dam", "year"]).agg(g=("gauge", "max"), e=("r_t", "max"))
        single[dam] = am_tr.g.mean() / am_tr.e.mean()
        te["single"] = te.r_t * single[dam]
        te["zonal"] = te.r_t * zone_factor(float(te.lon.iloc[0]))
        preds.append(te)
    P = pd.concat(preds)
    am = P.groupby(["dam", "year"]).agg(gauge=("gauge", "max"), era5=("r_t", "max"), zonal=("zonal", "max"),
                                         single=("single", "max"), era_qm=("era_qm", "max"),
                                         ml_raw=("ml_raw", "max"), ml=("ml", "max")).reset_index()
    am.round(2).to_csv("outputs/tables/ml_bias_cv.csv", index=False)
    meth = ["era5", "zonal", "single", "era_qm", "ml_raw", "ml"]
    heavy = P[P.gauge >= 20]
    summ = {"dams": len(DAMS), "dam_years": int(len(am)), "days": int(len(P)), "heavy_days": int(len(heavy)),
            "validation": "leave-one-dam-out",
            "annual_max_ratio_of_means": {k: round(am.gauge.mean() / am[k].mean(), 3) for k in meth},
            "annual_max_mae_mm": {k: round(float((am[k] - am.gauge).abs().mean()), 1) for k in meth},
            "annual_max_corr": {k: round(float(np.corrcoef(am[k], am.gauge)[0, 1]), 2) for k in meth},
            "heavy_day_mae_mm": {k: round(float((heavy[k if k != "era5" else "r_t"] - heavy.gauge).abs().mean()), 1) for k in meth},
            "per_dam_annual_max_mae_mm": {d: {k: round(float((x[k] - x.gauge).abs().mean()), 1) for k in meth}
                                          for d, x in am.groupby("dam")},
            "methods": {"era5": "raw ERA5", "zonal": "v0.3 fixed zonal factor (in-sample)", "single": "one factor, held-out dam excluded",
                        "era_qm": "quantile mapping of raw ERA5", "ml_raw": "gradient-boosted trees alone",
                        "ml": "gradient-boosted trees + quantile mapping"},
            "note": "zonal factor was estimated from these same gauges (in-sample); all other corrections are out-of-sample"}
    json.dump(summ, open("outputs/tables/ml_bias_summary.json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: summ[k] for k in ("annual_max_ratio_of_means", "annual_max_mae_mm", "annual_max_corr", "heavy_day_mae_mm")}, indent=1))

    # figure
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6), constrained_layout=True)
    lim = [0, max(am[["gauge", "zonal", "ml"]].max()) * 1.05]
    for k, c, lab in (("zonal", "#7f8ca3", "fixed zonal factor"), ("ml", "#1f6fe0", "ML + quantile mapping (held-out dam)")):
        ax[0].scatter(am.gauge, am[k], s=22, c=c, label=f"{lab}: MAE {summ['annual_max_mae_mm'][k]} mm, r={summ['annual_max_corr'][k]}", alpha=.8)
    ax[0].plot(lim, lim, "k--", lw=.8); ax[0].set_xlim(lim); ax[0].set_ylim(lim)
    ax[0].set_xlabel("gauge annual max daily rain (mm)"); ax[0].set_ylabel("corrected ERA5 (mm)")
    ax[0].set_title("Annual maxima, 7 IBB dam gauges, 2011-2024"); ax[0].legend(fontsize=8)
    pd_ = pd.DataFrame(summ["per_dam_annual_max_mae_mm"]).T[["era5", "zonal", "ml"]]
    pd_.plot.bar(ax=ax[1], color=["#c9ced8", "#7f8ca3", "#1f6fe0"], width=.8)
    ax[1].set_ylabel("MAE of annual max (mm)"); ax[1].set_title("Per dam (held out)"); ax[1].tick_params(axis="x", rotation=30)
    fig.savefig("outputs/figures/ml_bias_correction.png", dpi=130)

    # apply to all cells 1950-2025 (experimental product)
    final = model().fit(D[FEATS], D.gauge)
    qmap = qm_fit(np.clip(final.predict(D[FEATS]), 0, None), D.gauge.values)
    res = []
    for y0 in range(1950, 2026, 10):
        yrs = range(y0, min(y0 + 10, 2026))
        u, l, x, w, la_, lo_ = era5_daily(yrs)
        Fy = features(u, l, x, w, la_, lo_); Fy["ml"] = qm_apply(np.clip(final.predict(Fy[FEATS]), 0, None), qmap)
        Fy["year"] = Fy.date.dt.year
        res.append(Fy.groupby(["lat", "lon", "year"]).agg(era5_amax=("r_t", "max"), ml_amax=("ml", "max")).reset_index())
    R = pd.concat(res); R["ratio"] = R.ml_amax / R.era5_amax
    R.round(2).to_csv("outputs/tables/era5_annual_max_ml.csv", index=False)
    print("cells x years:", len(R), " median ML/ERA5 ratio of annual max:", round(R.ratio.median(), 2))
