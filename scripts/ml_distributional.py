"""Probabilistic (distributional) correction of ERA5 annual maxima at the dam gauges, scored
with the CRPS, plus an area-of-applicability check (editor's review, item 2).

The cat model needs the distribution of the gauge annual-maximum daily rainfall given ERA5,
not a single corrected value. Earlier tests (scripts/ml_bias_correction.py) scored point
predictions only. Here every method returns 39 quantiles (2.5 %-97.5 %) and is scored with
the continuous ranked probability score (CRPS, approximated by the mean quantile score),
leave-one-dam-out, so each score is for a gauge the method never saw.

Methods
  clim   climatology of the training gauges (ignores ERA5)
  factor one factor (ratio of means) re-estimated without the held-out dam, times ERA5,
         with a log-normal spread from the training log residuals (the model's approach)
  emos   log-normal regression, log(gauge) ~ N(a + b log(ERA5) + c lat + d lon, s), fitted by
         minimising the CRPS of the normal on the log scale (EMOS-type)
  qgbm   gradient-boosted quantile regression (one shallow model per quantile, features
         log ERA5, lat, lon), quantiles sorted to avoid crossing

Area of applicability (Meyer and Pebesma, 2021): dissimilarity index DI of each held-out
dam to the training dams in standardised feature space (lat, lon, log of the dam's mean
ERA5 annual maximum), with the threshold from the training dams' own leave-one-out DI
(75th percentile + 1.5 IQR).

Input:  outputs/tables/ml_bias_cv.csv (91 dam-years, 7 dams, 2011-2023)
Output: outputs/tables/ml_distributional.json, outputs/tables/ml_distributional_per_dam.csv
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm
from sklearn.ensemble import GradientBoostingRegressor

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"
DAMS = {"Ömerli": (41.04, 29.35), "Darlik": (41.09, 29.58), "Elmali": (41.08, 29.10),
        "Terkos": (41.33, 28.60), "B.çekmece": (41.05, 28.55), "Sazlidere": (41.13, 28.69),
        "Alibey": (41.10, 28.92)}
TAU = np.linspace(0.025, 0.975, 39)
SEED = 2026


def crps_from_quantiles(q, y):
    """Mean quantile (pinball) score over TAU, times 2: a standard CRPS approximation."""
    u = y[:, None] - q
    return 2 * np.mean(np.maximum(TAU * u, (TAU - 1) * u), axis=1)


def crps_normal(mu, s, y):
    z = (y - mu) / s
    return s * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))


def features(df):
    lat = df.dam.map(lambda d: DAMS[d][0]).values
    lon = df.dam.map(lambda d: DAMS[d][1]).values
    return np.column_stack([np.log(df.era5.values), lat, lon])


def fit_predict(tr, te):
    out = {}
    g_tr = tr.gauge.values
    # climatology
    out["clim"] = np.tile(np.quantile(g_tr, TAU), (len(te), 1))
    # one factor with log-normal spread
    f = g_tr.mean() / tr.era5.values.mean()
    s = np.std(np.log(g_tr) - np.log(f * tr.era5.values), ddof=1)
    mu = np.log(f * te.era5.values)[:, None]
    out["factor"] = np.exp(mu + s * norm.ppf(TAU))
    # EMOS-type log-normal regression fitted by CRPS on the log scale
    X_tr, X_te = features(tr), features(te)
    m, sd = X_tr.mean(0), X_tr.std(0)
    Z_tr, Z_te = (X_tr - m) / sd, (X_te - m) / sd
    ly = np.log(g_tr)

    def loss(p):
        mu_ = p[0] + Z_tr @ p[1:4]
        return crps_normal(mu_, np.exp(p[4]), ly).mean()

    p0 = np.r_[ly.mean(), 0, 0, 0, np.log(ly.std())]
    p = minimize(loss, p0, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-8}).x
    out["emos"] = np.exp((p[0] + Z_te @ p[1:4])[:, None] + np.exp(p[4]) * norm.ppf(TAU))
    # gradient-boosted quantile regression
    q = np.column_stack([
        GradientBoostingRegressor(loss="quantile", alpha=t, n_estimators=150, max_depth=2,
                                  learning_rate=0.05, subsample=0.8, random_state=SEED)
        .fit(X_tr, g_tr).predict(X_te) for t in TAU])
    out["qgbm"] = np.sort(q, axis=1)
    return out


def dissimilarity(df):
    """DI of each dam to the other dams, leave-one-dam-out (Meyer and Pebesma 2021)."""
    clim = df.groupby("dam").era5.mean()
    F = pd.DataFrame({"lat": [DAMS[d][0] for d in clim.index], "lon": [DAMS[d][1] for d in clim.index],
                      "lera5": np.log(clim.values)}, index=clim.index)
    res = {}
    for d in F.index:
        tr = F.drop(d)
        mu, sd = tr.mean(), tr.std(ddof=1)
        Ztr, z = (tr - mu) / sd, (F.loc[d] - mu) / sd
        pair = np.sqrt(((Ztr.values[:, None, :] - Ztr.values[None, :, :]) ** 2).sum(-1))
        mean_pair = pair[np.triu_indices(len(Ztr), 1)].mean()
        di = np.sqrt(((Ztr.values - z.values) ** 2).sum(1)).min() / mean_pair
        # training dams' own DI within this training set, for the threshold
        own = [np.delete(pair[i], i).min() / mean_pair for i in range(len(Ztr))]
        q1, q3 = np.percentile(own, [25, 75])
        res[d] = {"DI": round(float(di), 2), "threshold": round(float(q3 + 1.5 * (q3 - q1)), 2)}
        res[d]["inside_AOA"] = bool(res[d]["DI"] <= res[d]["threshold"])
    return res


def main():
    df = pd.read_csv(TAB / "ml_bias_cv.csv")[["dam", "year", "gauge", "era5"]].dropna()
    df = df[(df.gauge > 0) & (df.era5 > 0)].reset_index(drop=True)
    preds = {k: np.zeros((len(df), len(TAU))) for k in ["clim", "factor", "emos", "qgbm"]}
    for d in df.dam.unique():
        te = df.dam == d
        for k, v in fit_predict(df[~te], df[te]).items():
            preds[k][te.values] = v
    y = df.gauge.values
    crps = {k: crps_from_quantiles(v, y) for k, v in preds.items()}
    lo, hi = np.argmin(abs(TAU - 0.05)), np.argmin(abs(TAU - 0.95))
    summary = {}
    for k, v in preds.items():
        summary[k] = {"crps_mm": round(float(crps[k].mean()), 2),
                      "coverage_90": round(float(((y >= v[:, lo]) & (y <= v[:, hi])).mean()), 3),
                      "width_90_mm": round(float((v[:, hi] - v[:, lo]).mean()), 1),
                      "median_mae_mm": round(float(abs(np.median(v, axis=1) - y).mean()), 2)}
    # skill against the one-factor method, with a year-block bootstrap
    rng = np.random.default_rng(SEED)
    years = df.year.unique()
    boot = {k: [] for k in ["clim", "emos", "qgbm"]}
    for _ in range(2000):
        idx = np.concatenate([np.flatnonzero(df.year.values == yy) for yy in rng.choice(years, len(years))])
        base = crps["factor"][idx].mean()
        for k in boot:
            boot[k].append(1 - crps[k][idx].mean() / base)
    for k in boot:
        b = np.array(boot[k])
        summary[k]["crpss_vs_factor"] = round(float(1 - crps[k].mean() / crps["factor"].mean()), 3)
        summary[k]["crpss_ci90"] = [round(float(np.percentile(b, 5)), 3), round(float(np.percentile(b, 95)), 3)]
    aoa = dissimilarity(df)
    per = (pd.DataFrame({k: crps[k] for k in crps}).assign(dam=df.dam).groupby("dam").mean().round(2))
    for k in ["emos", "qgbm"]:
        per[f"crpss_{k}"] = (1 - per[k] / per["factor"]).round(3)
    per["DI"] = [aoa[d]["DI"] for d in per.index]
    per["inside_AOA"] = [aoa[d]["inside_AOA"] for d in per.index]
    per.to_csv(TAB / "ml_distributional_per_dam.csv")
    out = {"dam_years": int(len(df)), "validation": "leave-one-dam-out", "quantiles": len(TAU),
           "methods": summary, "area_of_applicability": aoa}
    (TAB / "ml_distributional.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False)); print(per)


if __name__ == "__main__":
    main()
