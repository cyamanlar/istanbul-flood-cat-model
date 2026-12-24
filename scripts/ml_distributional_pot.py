"""Probabilistic correction of ERA5 heavy-rain days at the dam gauges: a peaks-over-threshold
version of scripts/ml_distributional.py (v0.10, review item B).

Why: the annual-maximum test rests on 91 dam-years, too few to tell the methods apart. Here the
sample is every heavy-rain day in ERA5 at a dam's cell, declustered, which gives several hundred
independent events from the same 7 dams and years.

Sample
  Daily ERA5 rainfall at each dam's cell, 07-07 local day (gauges are read in the morning), and
  the gauge on the same day, 2011-2024, complete years only (>= 330 gauge days).
  A day enters if ERA5 at that cell is at or above the cell's 98th percentile of all days
  (selected on the predictor, as in application, so the conditional model is not biased by
  selecting on the observation). Days within 2 days of a larger selected day at the same dam are
  dropped (declustering).

Methods (same as the annual-maximum test; log1p scale because gauges can be dry on these days)
  clim   quantiles of the training gauges on selected days (ignores ERA5)
  factor one factor (sum gauge / sum ERA5 on training days) times ERA5, log1p-normal spread
  eqm    empirical quantile mapping of ERA5 to the training gauges (single-period QDM), log1p spread
  emos   log1p(gauge) ~ N(a + b log1p(ERA5) + c log1p(3x3 max) + d lat + e lon, s), minimum CRPS
  qgbm   gradient-boosted quantile regression on ERA5 day rain, 3x3 max and mean, max hourly rate,
         wet hours, previous and next day, month (sin, cos), lat, lon; quantiles sorted

Validation: leave-one-dam-out; with the environment variable CV=dam-year, leave-one-dam-and-year-out
(training excludes the held-out dam and every other dam in the held-out year, so same-day gauge values
at neighbouring dams cannot reach the prediction; outputs get the suffix _dam_year); CRPS by the quantile score over 39 levels; skill with a
year-block bootstrap; reliability as in the annual-maximum test. For the heaviest rain the
threshold-weighted CRPS (Gneiting and Ranjan, 2011) with weight on 40 mm and above (the model's
stage threshold) is used: scoring only days on which the gauge was heavy would select on the
observation and reward forecasts that always predict heavy rain (the forecaster's dilemma,
Lerch et al., 2017). The CRPS on those days is reported for information only.

Input:  data/ibb/ibb_dam_rainfall_daily.xlsx, data/hazard/era5_raw/tp_levels_YYYY.nc
Output: outputs/tables/dam_daily_era5.csv (daily table, reused by later tests),
        outputs/tables/ml_distributional_pot.json, outputs/tables/ml_distributional_pot_per_dam.csv,
        outputs/figures/ml_distributional_pot.png
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import binom, norm
from sklearn.ensemble import GradientBoostingRegressor
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
TAB, FIG = ROOT / "outputs" / "tables", ROOT / "outputs" / "figures"
TAU = np.linspace(0.025, 0.975, 39)
SEED = 2026
PCT, GAP, HEAVY = 98, 2, 40.0
METHODS = ["clim", "factor", "eqm", "emos", "qgbm"]
QG_FEATS = ["r_loc", "r_t", "nb_max", "nb_mean", "hr_max", "wet_h", "r_tm1", "r_tp1", "msin", "mcos", "lat", "lon"]


def daily_table():
    out = TAB / "dam_daily_era5.csv"
    if out.exists():
        return pd.read_csv(out, parse_dates=["date"])
    import os
    from ml_bias_correction import DAMS, era5_daily, features, cell_of
    cwd = os.getcwd(); os.chdir(ROOT)
    try:
        g = pd.read_excel("data/ibb/ibb_dam_rainfall_daily.xlsx"); g["Tarih"] = pd.to_datetime(g["Tarih"])
        utc, loc, mx, wet, lat, lon = era5_daily(range(2011, 2025))
        F = features(utc, loc, mx, wet, lat, lon)
    finally:
        os.chdir(cwd)
    rows = []
    for dam, (la, lo) in DAMS.items():
        cl, co = cell_of(la, lo, lat, lon)
        s = g[["Tarih", dam]].rename(columns={"Tarih": "date", dam: "gauge"}).dropna()
        f = F[(F.lat == cl) & (np.isclose(F.lon, co))].merge(s, on="date")
        f["dam"], f["dam_lat"], f["dam_lon"] = dam, la, lo
        rows.append(f)
    D = pd.concat(rows, ignore_index=True)
    D = D[D.gauge >= 0].copy()
    D["year"] = D.date.dt.year
    D = D[D.groupby(["dam", "year"]).gauge.transform("count") >= 330].copy()
    D.round(3).to_csv(out, index=False)
    return D


def select_events(D):
    keep = []
    for dam, d in D.groupby("dam"):
        thr = np.percentile(d.r_loc, PCT)
        c = d[d.r_loc >= thr].sort_values("r_loc", ascending=False)
        taken = []
        for i, r in c.iterrows():
            if all(abs((r.date - t).days) > GAP for t in taken):
                taken.append(r.date); keep.append(i)
    E = D.loc[keep].sort_values(["dam", "date"]).reset_index(drop=True)
    return E


def crps_q(q, y):
    u = y[:, None] - q
    return 2 * np.mean(np.maximum(TAU * u, (TAU - 1) * u), axis=1)


def crps_normal(mu, s, y):
    z = (y - mu) / s
    return s * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))


ZGRID = np.arange(HEAVY, 400.5, 1.0)


def cdf_from_quantiles(q, z):
    """Predictive CDF at z from sorted quantiles; linear between quantiles, exponential upper tail."""
    F = np.empty((len(q), len(z)))
    for i, qi in enumerate(q):
        qi = np.maximum.accumulate(qi)
        f = np.interp(z, qi, TAU, left=np.nan, right=np.nan)
        below = z < qi[0]
        f[below] = TAU[0] * np.clip(z[below] / max(qi[0], 1e-6), 0, 1)
        above = z > qi[-1]
        beta = max((qi[-1] - qi[-3]) / np.log(3.0), 1.0)
        f[above] = 1 - (1 - TAU[-1]) * np.exp(-(z[above] - qi[-1]) / beta)
        F[i] = f
    return F


def twcrps(q, y):
    """Threshold-weighted CRPS, weight 1 for z >= HEAVY (Gneiting and Ranjan 2011), on a 1 mm grid."""
    F = cdf_from_quantiles(q, ZGRID)
    return (((F - (y[:, None] <= ZGRID)) ** 2) * 1.0).sum(axis=1)


def lognormal_q(mu, s):
    return np.clip(np.expm1(mu[:, None] + s * norm.ppf(TAU)), 0, None)


def fit_predict(tr, te):
    out = {}
    y = tr.gauge.values
    ly = np.log1p(y)
    out["clim"] = np.tile(np.quantile(y, TAU), (len(te), 1))
    f = y.sum() / tr.r_loc.sum()
    s = np.std(ly - np.log1p(f * tr.r_loc.values), ddof=1)
    out["factor"] = lognormal_q(np.log1p(f * te.r_loc.values), s)
    e_tr, g_s = np.sort(tr.r_loc.values), np.sort(y)

    def eqm(x):
        p = np.clip((np.searchsorted(e_tr, x, side="right") - 0.5) / len(e_tr), 0.5 / len(e_tr), 1 - 0.5 / len(e_tr))
        return np.quantile(g_s, p)
    s_q = np.std(ly - np.log1p(eqm(tr.r_loc.values)), ddof=1)
    out["eqm"] = lognormal_q(np.log1p(eqm(te.r_loc.values)), s_q)
    X = lambda d: np.column_stack([np.log1p(d.r_loc), np.log1p(d.nb_max), d.dam_lat, d.dam_lon])
    Xtr, Xte = X(tr), X(te)
    m, sd = Xtr.mean(0), Xtr.std(0)
    sd[sd == 0] = 1
    Ztr, Zte = (Xtr - m) / sd, (Xte - m) / sd
    k = Ztr.shape[1]

    def loss(p):
        return crps_normal(p[0] + Ztr @ p[1:k + 1], np.exp(p[k + 1]), ly).mean()
    p = minimize(loss, np.r_[ly.mean(), np.zeros(k), np.log(ly.std())], method="Nelder-Mead",
                 options={"maxiter": 8000, "xatol": 1e-6, "fatol": 1e-9}).x
    out["emos"] = lognormal_q(p[0] + Zte @ p[1:k + 1], np.exp(p[k + 1]))
    Q = np.column_stack([
        GradientBoostingRegressor(loss="quantile", alpha=t, n_estimators=200, max_depth=3, learning_rate=0.05,
                                  subsample=0.8, min_samples_leaf=15, random_state=SEED)
        .fit(tr[QG_FEATS], y).predict(te[QG_FEATS]) for t in TAU])
    out["qgbm"] = np.clip(np.sort(Q, axis=1), 0, None)
    return out


def boot_skill(a, b, years, yv, rng, n=2000):
    vals = []
    for _ in range(n):
        idx = np.concatenate([np.flatnonzero(yv == yy) for yy in rng.choice(years, len(years))])
        vals.append(1 - a[idx].mean() / b[idx].mean())
    return [round(float(np.percentile(vals, 5)), 3), round(float(np.percentile(vals, 95)), 3)]


CV = __import__("os").environ.get("CV", "dam")
SUF = "_dam_year" if CV == "dam-year" else ""


def _fold(args):
    E, d, y = args
    if y is None:
        tr, te = (E.dam != d).values, (E.dam == d).values
    else:
        tr = ((E.dam != d) & (E.year != y)).values
        te = ((E.dam == d) & (E.year == y)).values
    if te.sum() == 0:
        return te, None
    return te, fit_predict(E[tr], E[te])


def main():
    D = daily_table()
    E = select_events(D)
    E["dam_lat"] = E.dam_lat.astype(float); E["dam_lon"] = E.dam_lon.astype(float)
    preds = {k: np.zeros((len(E), len(TAU))) for k in METHODS}
    if CV == "dam-year":
        jobs = [(E, d, y) for d in E.dam.unique() for y in sorted(E.year.unique())]
    else:
        jobs = [(E, d, None) for d in E.dam.unique()]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=4) as ex:
        for te, res in ex.map(_fold, jobs):
            if res is not None:
                for k, v in res.items():
                    preds[k][te] = v
    y = E.gauge.values
    heavy = y >= HEAVY
    crps = {k: crps_q(v, y) for k, v in preds.items()}
    tw = {k: twcrps(v, y) for k, v in preds.items()}
    lo, hi = np.argmin(abs(TAU - 0.05)), np.argmin(abs(TAU - 0.95))
    n = len(y)
    band_lo, band_hi = binom.ppf(0.05, n, TAU) / n, binom.ppf(0.95, n, TAU) / n
    rng = np.random.default_rng(SEED)
    years, yv = E.year.unique(), E.year.values
    summary = {}
    for k, v in preds.items():
        obs = (y[:, None] <= v).mean(0)
        summary[k] = {"crps_mm": round(float(crps[k].mean()), 2),
                      "twcrps_40mm": round(float(tw[k].mean()), 3),
                      "crps_on_gauge_heavy_days_info_only": round(float(crps[k][heavy].mean()), 2),
                      "coverage_90": round(float(((y >= v[:, lo]) & (y <= v[:, hi])).mean()), 3),
                      "reliability_mad": round(float(abs(obs - TAU).mean()), 3),
                      "levels_outside_90band": int(((obs < band_lo) | (obs > band_hi)).sum())}
    for k in ["factor", "eqm", "emos", "qgbm"]:
        summary[k]["crpss_vs_clim"] = round(float(1 - crps[k].mean() / crps["clim"].mean()), 3)
        summary[k]["crpss_vs_clim_ci90"] = boot_skill(crps[k], crps["clim"], years, yv, rng)
        summary[k]["twcrpss_vs_clim"] = round(float(1 - tw[k].mean() / tw["clim"].mean()), 3)
        summary[k]["twcrpss_vs_clim_ci90"] = boot_skill(tw[k], tw["clim"], years, yv, rng)
    for k in ["clim", "eqm", "emos", "qgbm"]:
        summary[k]["crpss_vs_factor"] = round(float(1 - crps[k].mean() / crps["factor"].mean()), 3)
        summary[k]["crpss_vs_factor_ci90"] = boot_skill(crps[k], crps["factor"], years, yv, rng)
    for k in ["emos", "qgbm"]:
        summary[k]["crpss_vs_eqm"] = round(float(1 - crps[k].mean() / crps["eqm"].mean()), 3)
        summary[k]["crpss_vs_eqm_ci90"] = boot_skill(crps[k], crps["eqm"], years, yv, rng)
    for k in ["clim", "eqm", "emos", "qgbm"]:
        summary[k]["twcrpss_vs_factor"] = round(float(1 - tw[k].mean() / tw["factor"].mean()), 3)
        summary[k]["twcrpss_vs_factor_ci90"] = boot_skill(tw[k], tw["factor"], years, yv, rng)
    per = pd.DataFrame({k: crps[k] for k in crps}).assign(dam=E.dam.values).groupby("dam").mean().round(2)
    for k in ["clim", "eqm", "emos", "qgbm"]:
        per[f"crpss_{k}"] = (1 - per[k] / per["factor"]).round(3)
    per["events"] = E.groupby("dam").size()
    per.to_csv(TAB / f"ml_distributional_pot_per_dam{SUF}.csv")
    out = {"sample": {"events": int(n), "heavy_events_gauge_ge_40mm": int(heavy.sum()),
                      "selection": f"ERA5 07-07 local day >= cell's {PCT}th percentile, declustered {GAP} days",
                      "years": [int(E.year.min()), int(E.year.max())], "dams": int(E.dam.nunique()),
                      "spearman_era5_gauge": round(float(pd.Series(E.r_loc.values).corr(pd.Series(y), method="spearman")), 3)},
           "validation": "leave-one-dam-and-year-out" if CV == "dam-year" else "leave-one-dam-out", "quantiles": len(TAU), "methods": summary}
    (TAB / f"ml_distributional_pot{SUF}.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False)); print(per)
    if not SUF:
        plot(E, preds, per, summary, y, band_lo, band_hi)


NAMES = {"clim": "climatology", "eqm": "quantile mapping (QDM baseline)", "emos": "EMOS log-normal",
         "qgbm": "quantile GBM", "factor": "one gauge factor"}
STYLE = {"clim": ("s", "#6b6b6b"), "eqm": ("^", "#2a9d8f"), "emos": ("o", "#14213d"),
         "qgbm": ("D", "#b8610e"), "factor": ("v", "#9a9a9a")}
LABEL = {"Darlik": "Darlık", "Elmali": "Elmalı", "Sazlidere": "Sazlıdere", "B.çekmece": "Büyükçekmece"}


def plot(E, preds, per, summary, y, band_lo, band_hi):
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.9), gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.45})
    order = per.index.tolist()
    for i, d in enumerate(order):
        for k in ["clim", "eqm", "emos", "qgbm"]:
            m, c = STYLE[k]
            ax.scatter(per.loc[d, f"crpss_{k}"], i, marker=m, color=c, s=24, zorder=3,
                       label=f"{NAMES[k]} ({summary[k]['crpss_vs_factor']:+.2f})" if i == 0 else None)
    ax.axvline(0, color="#999", lw=0.8)
    ax.set_yticks(range(len(order)), [f"{LABEL.get(d, d)} (n {per.loc[d, 'events']})" for d in order], fontsize=8)
    ax.set_xlabel("CRPS skill vs one gauge factor  (higher = better \u2192)")
    ax.set_title(f"a  Heavy-rain days, n = {len(y)}", loc="left", fontsize=9)
    ax.legend(loc="upper left", bbox_to_anchor=(-0.05, -0.17), ncol=2, frameon=False, fontsize=7,
              handletextpad=0.2, columnspacing=0.8, title="mean skill vs factor", title_fontsize=7)
    bx.fill_between(TAU, band_lo, band_hi, color="#e6e6e6", lw=0, label="90 % sampling band")
    bx.plot([0, 1], [0, 1], color="#999", lw=0.8)
    for k in ["factor", "eqm", "emos", "qgbm"]:
        m, c = STYLE[k]
        bx.plot(TAU, (y[:, None] <= preds[k]).mean(0), color=c, lw=1.2, marker=m, ms=2.5, markevery=4,
                label=f"{NAMES[k].split(' (')[0]} ({summary[k]['reliability_mad']:.3f})")
    bx.set_xlim(0, 1); bx.set_ylim(0, 1); bx.set_aspect("equal")
    bx.set_xlabel("nominal quantile level"); bx.set_ylabel("fraction of values below")
    bx.set_title("b  Reliability", loc="left", fontsize=9)
    bx.legend(loc="upper left", bbox_to_anchor=(-0.05, -0.17), frameon=False, fontsize=7, handlelength=1.4,
              title="mean departure from diagonal", title_fontsize=7)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "ml_distributional_pot.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
