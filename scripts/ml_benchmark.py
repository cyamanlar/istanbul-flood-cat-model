"""Benchmark (one dam and one year held out) of corrections for ERA5 heavy daily rainfall at the dam gauges
(v0.10; answers the independent reviews of 24-25 December 2026).

Revision of 25 December 2026 (second independent review)
  * Dam latitude and longitude removed from the predictors (with 7 dams they act as dam IDs).
  * New references and baselines: a seasonal climatology (training gauges within +-1 calendar
    month); the model's own zonal factor (European / Asian / Bosphorus cells, estimated in each
    fold from the training gauges, applied to the cell value, log-normal spread fitted by minimum
    CRPS); isotonic distributional regression on the ERA5 value alone (IDR, Henzi et al. 2021),
    a tuning-free assumption-light benchmark.
  * New parametric family: censored shifted gamma EMOS (CSG, Scheuerer & Hamill 2015; Baran &
    Nemoda 2016) with log-link mean, variance linked to the predictive mean
    (sigma^2 = b0 + b1 mu), closed-form CRPS, minimum-CRPS fit.
  * Inference: pairwise Diebold-Mariano tests between all methods on date-mean CRPS differences
    (dams on one date are not independent replicates), with Holm and Benjamini-Hochberg
    adjustment; 95 % dam x year bootstrap intervals. The sign test over 7 dams was dropped (it
    assumes independent dams); the count of dams with positive skill is kept as description only.
  * Seasonal split (cold Oct-Mar, warm Apr-Sep, and the four seasons) of skill and of the
    gauge/ERA5 ratio, to test whether the error is mainly convective (Haiden et al. 2018).

Revision of 25 December 2026, later (third independent review; no new data needed)
  * Primary test: two-way cluster-robust z for the mean score difference, clustered by dam and by
    date (Cameron, Gelbach & Miller type: V = V_dam + V_date - V_case), which weights every case as
    the skill score does; the date-mean Diebold-Mariano test is kept as a sensitivity.
  * One gauge factor: log-normal spread now fitted by minimum CRPS, as for the other baselines.
  * Threshold-weighted CRPS at 20, 30, 40 and 50 mm (sensitivity of the 40 mm choice).
  * Area of applicability (Meyer & Pebesma 2021, simplified): dissimilarity index of each held-out
    case in the standardised ERA5 predictor space (unweighted), threshold from training cases'
    nearest neighbours at other dams; skill inside and outside (heavy-rain days, annual maxima).
  * CV=dam runs plain leave-one-dam-out with the current predictors (written to
    ml_benchmark_logo.json) to measure same-day leakage; day-convention check of the zonal ratios
    (07-07 local day vs the UTC day used by the hazard module).

What changed against scripts/ml_distributional.py and scripts/ml_distributional_pot.py
  * Validation: leave one dam AND one year out (91 folds). Plain leave-one-dam-out lets the other
    dams' gauge values on the same day reach the prediction (the dams share storms; Alibey and
    Elmali share an ERA5 cell), which roughly doubled the boosted model's skill.
  * Reference: climatology of the training gauges; every skill score is against it.
  * Baselines: one gauge factor (the model's approach); quantile mapping with its spread
    calibrated by minimum CRPS (no added variance inflation).
  * Distributional methods with the same predictors: censored-normal EMOS (point mass at zero,
    log-link spread, ridge penalty, closed-form CRPS in mm, i.e. fitted on the scale it is scored);
    quantile gradient boosting (17 levels from 0.005 to 0.995, dense in the tails; the CDF between
    them is integrated, so no pinball quadrature); quantile regression forest (weighted
    empirical CDF, Meinshausen 2006).
  * Hyperparameters fixed in advance (below) and identical for every sample; no tuning on results.
  * Scores: CRPS and threshold-weighted CRPS (rain >= 40 mm) by integrating the predictive CDF on a
    0.5 mm grid. Parametric methods use their analytic CDF. Quantile methods use a piecewise-linear
    CDF with an exponential upper tail fitted between the 0.975 and 0.995 quantiles; a
    linear-to-cap tail is reported as a sensitivity.
  * Uncertainty: two-way (dam x year) block bootstrap of skill (95 %); Diebold-Mariano tests on
    date-mean score differences with Newey-West variance; reliability bands with the effective
    sample size = number of distinct dates (pointwise, not simultaneous).
  * Samples, all on the 07-07 local day (gauges are read in the morning):
      pot     ERA5 at the dam's cell >= the cell's 98th percentile, declustered by 2 days
      wet     every day with ERA5 >= 0.5 mm at the dam's cell (no gauge selection)
      annmax  per dam-year, the gauge annual maximum and the features of ERA5's annual-maximum day
  * Misses: share of gauge days >= 40 mm that each sample leaves out because ERA5 was low.
  * Return levels: for each held-out dam, the mixture of its annual-maximum predictive
    distributions against the empirical 2-, 5- and 10-year levels of the gauge.

Input:  outputs/tables/dam_daily_era5.csv (written by scripts/ml_distributional_pot.py)
Output: outputs/tables/ml_benchmark.json, outputs/tables/ml_benchmark_per_dam.csv,
        outputs/figures/ml_benchmark.png
Runtime: about 15-30 min on 2-4 cores (the wet-day sample dominates). SAMPLES=pot,annmax skips it.
CASES_ONLY=1 writes only the case-level scores, outputs/tables/ml_benchmark_cases_<sample>.csv, and stops.
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar
from scipy.special import beta as beta_fn
from scipy.stats import binom, gamma, norm
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.isotonic import IsotonicRegression

ROOT = Path(__file__).resolve().parents[1]
TAB, FIG = ROOT / "outputs" / "tables", ROOT / "outputs" / "figures"
SEED = 2026
PCT, GAP, HEAVY, WET = 98, 2, 40.0, 0.5
GRID = np.arange(0.0, 600.25, 0.5)
TW_THR = [20.0, 30.0, 40.0, 50.0]
CV = os.environ.get("CV", "dam-year")
DZ = 0.5
FEATS = ["r_loc", "r_t", "nb_max", "nb_mean", "hr_max", "wet_h", "r_tm1", "r_tp1", "msin", "mcos"]  # no dam coordinates
# hyperparameters fixed in advance
TAU_FULL = np.linspace(0.005, 0.995, 99)           # levels for reliability diagrams
TAU_Q = np.r_[0.005, 0.01, 0.025, 0.05, np.arange(0.1, 0.91, 0.1), 0.95, 0.975, 0.99, 0.995]  # quantile-GBM levels
TAU_WET = TAU_Q
HGB = dict(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=20, l2_regularization=1.0)
QRF = dict(n_estimators=300, min_samples_leaf=10, max_features=0.5)
RIDGE = 0.01
METHODS_ALL = ["clim", "clim_season", "factor", "zonal", "qm", "idr", "emos", "csg", "qgbm", "qrf"]
NAMES = {"clim": "climatology (reference)", "clim_season": "seasonal climatology", "factor": "one gauge factor",
         "zonal": "zonal factor (model)", "qm": "quantile mapping (QDM baseline)", "idr": "isotonic distributional regression",
         "emos": "censored-normal EMOS", "csg": "censored shifted gamma EMOS", "qgbm": "quantile GBM",
         "qrf": "quantile regression forest"}
SEASONS = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA",
           9: "SON", 10: "SON", 11: "SON"}


def zone_of(lon):  # the model's zones, by ERA5 cell longitude
    return np.where(lon <= 28.75, "europe", np.where(lon >= 29.25, "asia", "bosphorus"))


# ---------------------------------------------------------------- samples
def load():
    D = pd.read_csv(TAB / "dam_daily_era5.csv", parse_dates=["date"])
    D = D[D.year <= 2023].copy()
    for c in ["dam_lat", "dam_lon"]:
        D[c] = D[c].astype(float)
    return D


def sample_pot(D):
    keep = []
    for dam, d in D.groupby("dam"):
        thr = np.percentile(d.r_loc, PCT)
        c = d[d.r_loc >= thr].sort_values("r_loc", ascending=False)
        taken = []
        for i, r in c.iterrows():
            if all(abs((r.date - t).days) > GAP for t in taken):
                taken.append(r.date); keep.append(i)
    return D.loc[keep].sort_values(["dam", "date"]).reset_index(drop=True)


def sample_wet(D):
    return D[D.r_loc >= WET].reset_index(drop=True)


def sample_annmax(D):
    rows = []
    for (dam, y), g in D.groupby(["dam", "year"]):
        r = g.loc[g.r_loc.idxmax()].copy()
        r["gauge"] = g.gauge.max()
        rows.append(r)
    A = pd.DataFrame(rows).reset_index(drop=True)
    for c in FEATS + ["gauge"]:
        A[c] = A[c].astype(float)
    A["year"] = A.year.astype(int)
    A["date"] = pd.to_datetime(A.date)
    return A


# ---------------------------------------------------------------- predictive CDFs on GRID
def cdf_lognormal1p(mu, s):
    return norm.cdf((np.log1p(GRID)[None, :] - mu[:, None]) / s)


def cdf_censnorm(mu, sig):
    F = norm.cdf((GRID[None, :] - mu[:, None]) / sig[:, None])
    return F  # F(0) = mass at zero


def cdf_from_quantiles(Q, tau, tail="exp"):
    F = np.empty((len(Q), len(GRID)))
    k = max(1, int(round(0.1 * len(tau))))
    for i, q in enumerate(Q):
        q = np.maximum.accumulate(np.maximum(q, 0.0)) + np.arange(len(q)) * 1e-9
        f = np.interp(GRID, q, tau)
        lo = GRID < q[0]
        f[lo] = tau[0] * (GRID[lo] / q[0] if q[0] > 0 else 1.0)
        hi = GRID > q[-1]
        if tail == "exp":
            beta = max((q[-1] - q[-1 - k]) / np.log((1 - tau[-1 - k]) / (1 - tau[-1])), 0.5)
            f[hi] = 1 - (1 - tau[-1]) * np.exp(-(GRID[hi] - q[-1]) / beta)
        else:  # linear to 1 at q_top + 2 * (q_top - q_lastdecile)
            cap = q[-1] + 2 * max(q[-1] - q[-1 - k], 1.0)
            f[hi] = np.minimum(1.0, tau[-1] + (1 - tau[-1]) * (GRID[hi] - q[-1]) / (cap - q[-1]))
        F[i] = f
    return F


def cdf_weighted_ecdf(W, y_tr):
    order = np.argsort(y_tr)
    ys, Ws = y_tr[order], W[:, order]
    cw = np.cumsum(Ws, axis=1)
    idx = np.searchsorted(ys, GRID, side="right")
    F = np.zeros((len(W), len(GRID)))
    m = idx > 0
    F[:, m] = cw[:, idx[m] - 1]
    return np.clip(F, 0, 1)


def crps_grid(F, y):
    H = GRID[None, :] >= y[:, None]
    return ((F - H) ** 2).sum(1) * DZ


def twcrps_grid(F, y, thr=HEAVY):
    m = GRID >= thr
    H = GRID[None, m] >= y[:, None]
    return ((F[:, m] - H) ** 2).sum(1) * DZ


# ---------------------------------------------------------------- methods
def crps_cn0(y, mu, sig):
    """Closed-form CRPS of a normal left-censored at 0 (point mass at 0), y >= 0, in mm."""
    z, l = (y - mu) / sig, -mu / sig
    base = z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi)
    low = l * norm.cdf(l) ** 2 + 2 * norm.pdf(l) * norm.cdf(l) - norm.cdf(np.sqrt(2) * l) / np.sqrt(np.pi)
    return sig * (base - low)


def fit_emos(Ztr, y):
    k = Ztr.shape[1]
    zr = Ztr[:, 0]

    def unpack(p):
        return p[0] + Ztr @ p[1:k + 1], np.exp(p[k + 1] + p[k + 2] * zr)

    def loss(p):
        mu, sig = unpack(p)
        return crps_cn0(y, mu, sig).mean() + RIDGE * np.sum(p[1:k + 1] ** 2)
    p0 = np.r_[y.mean(), np.zeros(k), np.log(y.std() + 1e-3), 0.0]
    return minimize(loss, p0, method="L-BFGS-B", options={"maxiter": 3000}).x


def crps_csg(y, k, th, d):
    """Closed-form CRPS of a gamma(shape k, scale th) shifted left by d and censored at 0
    (Scheuerer & Hamill 2015, eq. 5); checked against numerical integration (max rel. diff 4e-12)."""
    yt, ct = (y + d) / th, d / th
    Fk, Fk1 = gamma.cdf(yt, k), gamma.cdf(yt, k + 1)
    Ck, Ck1 = gamma.cdf(ct, k), gamma.cdf(ct, k + 1)
    return (th * yt * (2 * Fk - 1) - th * ct * Ck ** 2
            + th * k * (1 + 2 * Ck * Ck1 - Ck ** 2 - 2 * Fk1)
            - th * k / np.pi * beta_fn(0.5, k + 0.5) * (1 - gamma.cdf(2 * ct, 2 * k)))


def csg_params(p, Z, k):
    mu = np.exp(np.clip(p[0] + Z @ p[1:k + 1], -10, 8))
    var = np.exp(p[k + 1]) + np.exp(p[k + 2]) * mu      # Baran & Nemoda 2016: variance linked to the mean
    return mu ** 2 / var, var / mu, np.exp(p[k + 3])    # shape, scale, shift


def fit_csg(Ztr, y):
    k = Ztr.shape[1]

    def loss(p):
        sh, sc, d = csg_params(p, Ztr, k)
        return crps_csg(y, sh, sc, d).mean() + RIDGE * np.sum(p[1:k + 1] ** 2)
    p0 = np.r_[np.log(y.mean() + 1.0), np.zeros(k), np.log(y.var() + 1.0), 0.0, np.log(0.5)]
    return minimize(loss, p0, method="L-BFGS-B", options={"maxiter": 2000}).x


def cdf_csg(p, Z):
    sh, sc, d = csg_params(p, Z, Z.shape[1])
    return gamma.cdf(GRID[None, :] + d, sh[:, None], scale=sc[:, None])


def cdf_idr(x_tr, y_tr, x_te):
    """Isotonic distributional regression with one covariate (Henzi, Ziegel & Gneiting 2021): for each
    threshold z, P(Y <= z | x) is fitted as a non-increasing function of x by pool-adjacent-violators.
    Thresholds between consecutive observed values give the same fit, so it is computed once per block."""
    F = np.ones((len(x_te), len(GRID)))
    cnt = np.searchsorted(np.sort(y_tr), GRID, side="right")
    ir = IsotonicRegression(increasing=False, out_of_bounds="clip", y_min=0.0, y_max=1.0)
    last, col = -1, None
    for j, c in enumerate(cnt):
        if c == len(y_tr):
            break
        if c != last:
            col = np.zeros(len(x_te)) if c == 0 else ir.fit(x_tr, (y_tr <= GRID[j]).astype(float)).predict(x_te)
            last = c
        F[:, j] = col
    return np.maximum.accumulate(F, axis=1)


def season_window(month_tr, m):
    d = np.abs(month_tr - m)
    return np.minimum(d, 12 - d) <= 1


def fit_predict(tr, te, tau, use_qrf):
    out = {}
    y = tr.gauge.values
    ly = np.log1p(y)
    # climatology (empirical CDF of the training gauges)
    W = np.full((len(te), len(y)), 1.0 / len(y))
    out["clim"] = cdf_weighted_ecdf(W[:1], y).repeat(len(te), axis=0)
    # seasonal climatology: training gauges within +-1 calendar month of the target day
    mtr, mte = tr.date.dt.month.values, te.date.dt.month.values
    Fs = np.empty((len(te), len(GRID)))
    for m in np.unique(mte):
        ys = y[season_window(mtr, m)]
        Fs[mte == m] = cdf_weighted_ecdf(np.full((1, len(ys)), 1.0 / len(ys)), ys)
    out["clim_season"] = Fs
    # one gauge factor
    f = y.sum() / max(tr.r_loc.sum(), 1e-6)
    sub = np.random.default_rng(SEED).choice(len(y), min(len(y), 1500), replace=False)
    mf_tr = np.log1p(f * tr.r_loc.values)
    rf_ = minimize_scalar(lambda ls: crps_grid(cdf_lognormal1p(mf_tr[sub], np.exp(ls)), y[sub]).mean(),
                          bounds=(np.log(0.02), np.log(3.0)), method="bounded")
    out["factor"] = cdf_lognormal1p(np.log1p(f * te.r_loc.values), np.exp(rf_.x))
    # the model's zonal factor on the cell value, re-estimated in each fold; spread by minimum CRPS
    ztr, zte = zone_of(tr.lon.values), zone_of(te.lon.values)
    fz = {z: tr.gauge.values[ztr == z].sum() / max(tr.r_t.values[ztr == z].sum(), 1e-6) for z in ["europe", "asia"]}
    fz["bosphorus"] = 0.5 * (fz["europe"] + fz["asia"])
    mz_tr = np.log1p(np.array([fz[z] for z in ztr]) * tr.r_t.values)
    rz = minimize_scalar(lambda ls: crps_grid(cdf_lognormal1p(mz_tr[sub], np.exp(ls)), y[sub]).mean(),
                         bounds=(np.log(0.02), np.log(3.0)), method="bounded")
    out["zonal"] = cdf_lognormal1p(np.log1p(np.array([fz[z] for z in zte]) * te.r_t.values), np.exp(rz.x))
    # isotonic distributional regression on the ERA5 value at the dam
    out["idr"] = cdf_idr(tr.r_loc.values, y, te.r_loc.values)
    # quantile mapping, spread calibrated by minimum CRPS on the training data
    e_s, g_s = np.sort(tr.r_loc.values), np.sort(y)

    def qmap(x):
        p = np.clip((np.searchsorted(e_s, x, side="right") - 0.5) / len(e_s), 0.5 / len(e_s), 1 - 0.5 / len(e_s))
        return np.quantile(g_s, p)
    mq_tr = np.log1p(qmap(tr.r_loc.values))
    res = minimize_scalar(lambda ls: crps_grid(cdf_lognormal1p(mq_tr[sub], np.exp(ls)), y[sub]).mean(),
                          bounds=(np.log(0.02), np.log(3.0)), method="bounded")
    out["qm"] = cdf_lognormal1p(np.log1p(qmap(te.r_loc.values)), np.exp(res.x))
    # censored EMOS with all predictors
    Xtr, Xte = tr[FEATS].values.astype(float), te[FEATS].values.astype(float)
    Xtr[:, :8], Xte[:, :8] = np.log1p(Xtr[:, :8]), np.log1p(Xte[:, :8])
    m, sd = Xtr.mean(0), Xtr.std(0)
    sd[sd == 0] = 1
    Ztr, Zte = (Xtr - m) / sd, (Xte - m) / sd
    p = fit_emos(Ztr, y)
    k = Ztr.shape[1]
    out["emos"] = cdf_censnorm(p[0] + Zte @ p[1:k + 1], np.exp(p[k + 1] + p[k + 2] * Zte[:, 0]))
    # censored shifted gamma EMOS, same predictors
    out["csg"] = cdf_csg(fit_csg(Ztr, y), Zte)
    # quantile gradient boosting
    Q = np.column_stack([HistGradientBoostingRegressor(loss="quantile", quantile=t, random_state=SEED, **HGB)
                         .fit(tr[FEATS], y).predict(te[FEATS]) for t in tau])
    Q = np.sort(Q, axis=1)
    out["qgbm"] = cdf_from_quantiles(Q, tau, "exp")
    out["qgbm_lineartail"] = cdf_from_quantiles(Q, tau, "linear")
    # quantile regression forest
    if use_qrf:
        rf = RandomForestRegressor(random_state=SEED, n_jobs=1, **QRF).fit(tr[FEATS], y)
        Ltr, Lte = rf.apply(tr[FEATS]), rf.apply(te[FEATS])
        Wq = np.zeros((len(te), len(y)))
        for t in range(Ltr.shape[1]):
            same = Lte[:, t][:, None] == Ltr[:, t][None, :]
            Wq += same / same.sum(1, keepdims=True)
        out["qrf"] = cdf_weighted_ecdf(Wq / Ltr.shape[1], y)
    return out


def aoa_di(tr, te):
    """Dissimilarity index (Meyer & Pebesma 2021, unweighted): distance of each held-out case to its
    nearest training case in the standardised predictor space, divided by the mean pairwise distance
    of the training cases; threshold = upper whisker of the training cases' DI to their nearest
    neighbour at another dam (the CV structure)."""
    def X(d):
        x = d[FEATS].values.astype(float).copy()
        x[:, :8] = np.log1p(x[:, :8])
        return x
    Xtr, Xte = X(tr), X(te)
    m, sd = Xtr.mean(0), Xtr.std(0); sd[sd == 0] = 1
    Xtr, Xte = (Xtr - m) / sd, (Xte - m) / sd
    rng = np.random.default_rng(SEED)
    s = Xtr[rng.choice(len(Xtr), min(len(Xtr), 1500), replace=False)]
    dbar = np.sqrt(((s[:, None, :] - s[None, :, :]) ** 2).sum(-1))[np.triu_indices(len(s), 1)].mean()
    D = np.sqrt(((Xte[:, None, :] - Xtr[None, :, :]) ** 2).sum(-1))
    di = D.min(1) / dbar
    dams = np.asarray(tr.dam.values, dtype=object)
    Dtt = np.sqrt(((Xtr[:, None, :] - Xtr[None, :, :]) ** 2).sum(-1))
    Dtt[dams[:, None] == dams[None, :]] = np.inf
    ditr = Dtt.min(1) / dbar
    q1, q3 = np.percentile(ditr, [25, 75])
    return di, q3 + 1.5 * (q3 - q1)


def _fold(args):
    E, d, yr, tau, use_qrf, keep_cdf, do_aoa = args
    if yr is None:          # plain leave-one-dam-out (CV=dam)
        tr, te = (E.dam != d).values, (E.dam == d).values
    else:
        tr = ((E.dam != d) & (E.year != yr)).values
        te = ((E.dam == d) & (E.year == yr)).values
    if te.sum() == 0:
        return te, None
    res = fit_predict(E[tr], E[te], tau, use_qrf)
    y = E.gauge.values[te]
    scores = {k: (crps_grid(F, y), twcrps_grid(F, y), {t: twcrps_grid(F, y, t) for t in TW_THR}) for k, F in res.items()}
    aoa = aoa_di(E[tr], E[te]) if do_aoa else None
    # PIT (randomised at the zero mass) and, for annual maxima, CDF values at fixed levels
    rng = np.random.default_rng(SEED)
    pit = {}
    for k, F in res.items():
        Fy = np.array([np.interp(v, GRID, F[i]) for i, v in enumerate(y)])
        F0 = F[:, 0]
        pit[k] = np.where(y <= 0, rng.uniform(0, 1, len(y)) * F0, Fy)
    keepF = {k: F for k, F in res.items()} if keep_cdf else None
    return te, (scores, pit, keepF, aoa)


def run_sample(E, tau, use_qrf, keep_cdf=False, do_aoa=False):
    years = [None] if CV == "dam" else sorted(E.year.unique())
    jobs = [(E, d, yr, tau, use_qrf, keep_cdf, do_aoa) for d in E.dam.unique() for yr in years]
    n = len(E)
    crps, tw, pit, cdf, tws = {}, {}, {}, {}, {}
    di, di_thr = np.full(n, np.nan), np.full(n, np.nan)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "2"))) as ex:
        for te, res in ex.map(_fold, jobs):
            if res is None:
                continue
            sc, pt, kf, aoa = res
            for k, (c, t, ts) in sc.items():
                crps.setdefault(k, np.full(n, np.nan))[te] = c
                tw.setdefault(k, np.full(n, np.nan))[te] = t
                for thr, v in ts.items():
                    tws.setdefault(k, {}).setdefault(thr, np.full(n, np.nan))[te] = v
                pit.setdefault(k, np.full(n, np.nan))[te] = pt[k]
                if kf is not None:
                    cdf.setdefault(k, np.zeros((n, len(GRID))))[te] = kf[k]
            if aoa is not None:
                di[te], di_thr[te] = aoa
    return crps, tw, pit, cdf, tws, (di, di_thr)


# ---------------------------------------------------------------- uncertainty
def two_way_boot(E, a, b, B=2000):
    dams, years = np.array(sorted(E.dam.unique())), np.array(sorted(E.year.unique()))
    di = {d: i for i, d in enumerate(dams)}; yi = {y: i for i, y in enumerate(years)}
    Sa, Sb = np.zeros((len(dams), len(years))), np.zeros((len(dams), len(years)))
    np.add.at(Sa, (E.dam.map(di).values, E.year.map(yi).values), a)
    np.add.at(Sb, (E.dam.map(di).values, E.year.map(yi).values), b)
    rng = np.random.default_rng(SEED)
    out = []
    for _ in range(B):
        wd = np.bincount(rng.integers(0, len(dams), len(dams)), minlength=len(dams))
        wy = np.bincount(rng.integers(0, len(years), len(years)), minlength=len(years))
        out.append(1 - (wd @ Sa @ wy) / (wd @ Sb @ wy))
    return [round(float(np.percentile(out, 2.5)), 3), round(float(np.percentile(out, 97.5)), 3)]


def dm_test(E, a, b, lag=3):
    d = pd.Series(b - a).groupby(E.date.values).mean().sort_index().values  # positive = a better
    n = len(d); dc = d - d.mean()
    v = dc @ dc / n
    for L in range(1, lag + 1):
        v += 2 * (1 - L / (lag + 1)) * (dc[L:] @ dc[:-L]) / n
    z = d.mean() / np.sqrt(v / n)
    return round(float(z), 2), round(float(2 * (1 - norm.cdf(abs(z)))), 4)


def cluster_z(E, a, b):
    """Two-way cluster-robust z for mean(b - a) (> 0: a better), clustered by dam and by date;
    V = V_dam + V_date - V_case with G/(G-1) small-sample factors; falls back to max(V_dam, V_date)
    if the difference is not positive."""
    d = b - a; n = len(d); e = d - d.mean()
    def V(g):
        s = pd.Series(e).groupby(g).sum().values; G = len(s)
        return G / max(G - 1, 1) * (s @ s) / n ** 2
    vd, vt, vc = V(E.dam.values), V(E.date.values), V(np.arange(n))
    v = vd + vt - vc
    if v <= 0:
        v = max(vd, vt)
    z = d.mean() / np.sqrt(v)
    return round(float(z), 2), round(float(2 * (1 - norm.cdf(abs(z)))), 4)


def adjust(p, how):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p); a = np.empty(n)
    if how == "holm":
        a[o] = np.minimum(1, np.maximum.accumulate((n - np.arange(n)) * p[o]))
    else:  # Benjamini-Hochberg
        a[o] = np.minimum(1, np.minimum.accumulate(((n / np.arange(1, n + 1)) * p[o])[::-1])[::-1])
    return a


def pairwise(E, scores, methods, test="dm"):
    rows = []
    f = dm_test if test == "dm" else cluster_z
    for a, b in combinations(methods, 2):
        z, p = f(E, scores[a], scores[b])      # z > 0: a has lower score (better)
        rows.append(dict(a=a, b=b, mean_diff=round(float(np.mean(scores[b] - scores[a])), 4), z=z, p=p))
    for how in ["holm", "bh"]:
        adj = adjust([r["p"] for r in rows], how)
        for r, q in zip(rows, adj):
            r["p_" + how] = round(float(q), 4)
    return rows


def by_season(E, crps, methods):
    res = {}
    groups = {"cold_Oct_Mar": E.date.dt.month.isin([10, 11, 12, 1, 2, 3]).values}
    groups["warm_Apr_Sep"] = ~groups["cold_Oct_Mar"]
    for s in ["DJF", "MAM", "JJA", "SON"]:
        groups[s] = E.date.dt.month.map(SEASONS).eq(s).values
    for g, m in groups.items():
        if m.sum() < 20:
            continue
        Eg = E[m].reset_index(drop=True)
        r = {"n": int(m.sum()), "n_dates": int(Eg.date.nunique()),
             "gauge_to_era5_ratio": round(float(Eg.gauge.sum() / max(Eg.r_loc.sum(), 1e-6)), 3)}
        ref = crps["clim"][m]
        for k in methods:
            if k == "clim":
                continue
            c = crps[k][m]
            r[k] = {"crpss": round(float(1 - c.mean() / ref.mean()), 3)}
            if g in ("cold_Oct_Mar", "warm_Apr_Sep"):
                r[k]["ci95"] = two_way_boot(Eg, c, ref, B=1000)
        res[g] = r
    return res


def summarise(E, crps, tw, pit, methods):
    ref_c, ref_t = crps["clim"], tw["clim"]
    neff = E.date.nunique()
    lo_b, hi_b = binom.ppf(0.05, neff, TAU_FULL) / neff, binom.ppf(0.95, neff, TAU_FULL) / neff
    out = {"n": int(len(E)), "n_effective_dates": int(neff), "heavy_gauge_days": int((E.gauge >= HEAVY).sum()), "methods": {}}
    per = {}
    for k in methods:
        c, t = crps[k], tw[k]
        rel = np.array([(pit[k] <= u).mean() for u in TAU_FULL])
        r = {"crps_mm": round(float(c.mean()), 3), "twcrps_40": round(float(t.mean()), 4),
             "reliability_mad": round(float(abs(rel - TAU_FULL).mean()), 3),
             "levels_outside_band_neff": int(((rel < lo_b) | (rel > hi_b)).sum())}
        if k != "clim":
            r["crpss"] = round(float(1 - c.mean() / ref_c.mean()), 3)
            r["crpss_ci95_dam_year"] = two_way_boot(E, c, ref_c)
            r["crpss_dm_z_p"] = dm_test(E, c, ref_c)
            r["crpss_cluster_z_p"] = cluster_z(E, c, ref_c)
            r["twcrpss"] = round(float(1 - t.mean() / ref_t.mean()), 3)
            r["twcrpss_ci95_dam_year"] = two_way_boot(E, t, ref_t)
            r["twcrpss_dm_z_p"] = dm_test(E, t, ref_t)
            pdam = 1 - pd.Series(c).groupby(E.dam.values).mean() / pd.Series(ref_c).groupby(E.dam.values).mean()
            per[k] = pdam.round(3)
            r["dams_positive_descriptive"] = int((pdam > 0).sum())
        out["methods"][k] = r
    out["pairwise_cluster_crps"] = pairwise(E, crps, methods, "cluster")
    out["pairwise_cluster_twcrps"] = pairwise(E, tw, methods, "cluster")
    out["pairwise_dm_crps"] = pairwise(E, crps, methods)
    out["pairwise_dm_twcrps"] = pairwise(E, tw, methods)
    out["by_season_crpss"] = by_season(E, crps, methods)
    out["notes"] = ("Primary test: two-way (dam, date) cluster-robust z (pairwise_cluster_*); sensitivity: DM tests on "
                    "date means (Newey-West, 3 lags; pairwise_dm_*). p_holm and p_bh adjust over all pairs of this "
                    "sample and score. Reliability bands are pointwise. dams_positive_descriptive is not a test.")
    if "qgbm_lineartail" in tw:
        out["tail_sensitivity_qgbm_twcrpss"] = {"exponential": out["methods"]["qgbm"]["twcrpss"],
                                                "linear_to_cap": round(float(1 - tw["qgbm_lineartail"].mean() / ref_t.mean()), 3)}
    return out, pd.DataFrame(per)


def threshold_sensitivity(E, tws, methods):
    res = {}
    for t in TW_THR:
        ref = tws["clim"][t]
        r = {"n_gauge_ge": int((E.gauge >= t).sum())}
        for k in methods:
            if k != "clim":
                c = tws[k][t]
                r[k] = {"twcrpss": round(float(1 - c.mean() / ref.mean()), 3), "ci95": two_way_boot(E, c, ref, B=1000),
                        "cluster_z_p": cluster_z(E, c, ref)}
        res[str(int(t))] = r
    return res


def aoa_summary(E, crps, di, thr, methods):
    inside = di <= thr
    r = {"share_outside": round(float(1 - inside.mean()), 3),
         "per_dam_share_outside": {k: round(float(v), 3) for k, v in pd.Series(~inside).groupby(E.dam.values).mean().items()},
         "per_dam_mean_di": {k: round(float(v), 3) for k, v in pd.Series(di).groupby(E.dam.values).mean().items()}}
    ref = crps["clim"]
    for k in methods:
        if k == "clim":
            continue
        c = crps[k]
        r[k] = {"crpss_inside": round(float(1 - c[inside].mean() / ref[inside].mean()), 3),
                "crpss_outside": (round(float(1 - c[~inside].mean() / ref[~inside].mean()), 3) if (~inside).sum() >= 10 else None)}
    r["n_outside"] = int((~inside).sum())
    return r


def day_convention(D):
    """Zonal ratio of mean annual maxima, gauge / ERA5, with ERA5 on the 07-07 local day (r_loc, as the
    gauges) and on the UTC day (r_t, as in the hazard module's annual maxima)."""
    out = {}
    side = np.where(D.dam_lon.values < 29.0, "side_europe", "side_asia")   # grouping of the model's zonal factors
    for zone, g in pd.concat([D.assign(zone=zone_of(D.lon.values)), D.assign(zone=side)]).groupby("zone"):
        am = g.groupby(["dam", "year"]).agg(gauge=("gauge", "max"), loc=("r_loc", "max"), utc=("r_t", "max"))
        out[zone] = {"dam_years": int(len(am)), "ratio_0707": round(float(am.gauge.mean() / am["loc"].mean()), 3),
                     "ratio_utc": round(float(am.gauge.mean() / am.utc.mean()), 3)}
    return out


def return_levels(E, cdf, methods):
    res = {}
    for k in methods:
        errs = []
        for d, g in E.groupby("dam"):
            idx = g.index.values
            Fm = cdf[k][idx].mean(0)
            for p, T in [(0.5, 2), (0.8, 5), (0.9, 10)]:
                qm = float(np.interp(p, Fm, GRID))
                qo = float(np.quantile(g.gauge.values, p))
                errs.append(dict(dam=d, T=T, model=qm, obs=qo, rel_err=(qm - qo) / qo))
        e = pd.DataFrame(errs)
        res[k] = {"mean_abs_rel_error": round(float(e.rel_err.abs().mean()), 3),
                  "mean_rel_error": round(float(e.rel_err.mean()), 3),
                  "by_T": {int(T): round(float(gg.rel_err.abs().mean()), 3) for T, gg in e.groupby("T")}}
    return res


def misses(D, P, W):
    h = D[D.gauge >= HEAVY]
    key = lambda df: set(zip(df.dam, df.date))
    kp, kw = key(P), key(W)
    hk = list(zip(h.dam, h.date))
    return {"gauge_days_ge_40mm": int(len(h)),
            "share_in_pot_sample": round(float(np.mean([x in kp for x in hk])), 3),
            "share_in_wet_sample": round(float(np.mean([x in kw for x in hk])), 3),
            "era5_below_10mm_share": round(float((h.r_loc < 10).mean()), 3),
            "era5_median_mm_on_those_days": round(float(h.r_loc.median()), 1)}


def main():
    samples = os.environ.get("SAMPLES", "pot,annmax,wet").split(",")
    D = load()
    P, A, W = sample_pot(D), sample_annmax(D), sample_wet(D)
    out = {"validation": "leave-one-dam-out" if CV == "dam" else "leave-one-dam-and-year-out",
           "hyperparameters": {"qgbm": HGB, "qrf": QRF, "emos_ridge": RIDGE},
           "misses": misses(D, P, W), "day_convention_zonal_ratio": day_convention(D), "samples": {}}
    per_all = []
    figdata = {}
    for name in samples:
        E = {"pot": P, "annmax": A, "wet": W}[name]
        tau = TAU_Q
        use_qrf = name != "wet"
        methods = [m for m in METHODS_ALL if use_qrf or m != "qrf"]
        do_aoa = name != "wet" and CV != "dam"
        crps, tw, pit, cdf, tws, (di, di_thr) = run_sample(E, tau, use_qrf, keep_cdf=(name == "annmax"), do_aoa=do_aoa)
        if CV != "dam":   # case-level scores for scripts/wild_cluster_bootstrap.py
            cases = E[["dam", "date", "gauge", "r_loc"]].copy()
            for k in methods:
                cases["crps_" + k] = crps[k]
                cases["tw40_" + k] = tw[k]
                for t in TW_THR:
                    cases[f"tw{int(t)}t_" + k] = tws[k][t]
            cases.to_csv(TAB / f"ml_benchmark_cases_{name}.csv", index=False)
            if os.environ.get("CASES_ONLY"):
                print(f"case-level scores written for {name}; CASES_ONLY set", flush=True)
                continue
        summ, per = summarise(E, crps, tw, pit, methods)
        summ["twcrps_threshold_sensitivity"] = threshold_sensitivity(E, tws, methods)
        if do_aoa:
            summ["area_of_applicability"] = aoa_summary(E, crps, di, di_thr, methods)
        if name == "annmax":
            summ["return_levels_heldout_dam"] = return_levels(E, cdf, methods)
        out["samples"][name] = summ
        per.insert(0, "sample", name); per_all.append(per)
        figdata[name] = (E, pit, summ)
        print(name, json.dumps(summ["methods"], indent=1)[:2000], flush=True)
    if os.environ.get("CASES_ONLY"):
        return
    if CV == "dam":
        (TAB / "ml_benchmark_logo.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
        return
    pd.concat(per_all).to_csv(TAB / "ml_benchmark_per_dam.csv")
    (TAB / "ml_benchmark.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    plot(figdata)


STYLE = {"factor": ("v", "#9a9a9a"), "zonal": ("<", "#5a5a5a"), "qm": ("^", "#2a9d8f"), "idr": ("P", "#8c6d1f"),
         "emos": ("o", "#14213d"), "csg": ("h", "#3a6ea5"), "qgbm": ("D", "#b8610e"), "qrf": ("s", "#7b4fa0"),
         "clim": ("x", "#6b6b6b"), "clim_season": ("*", "#a0a0a0")}


def plot(figdata):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    names = [n for n in ["pot", "wet", "annmax"] if n in figdata]
    label = {"pot": "heavy-rain days", "wet": "ERA5-wet days", "annmax": "annual maxima"}
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 4.6), gridspec_kw={"width_ratios": [1.3, 1], "wspace": 0.4})
    ax = axs[0]
    meths = ["clim_season", "factor", "zonal", "qm", "idr", "emos", "csg", "qgbm", "qrf"]
    for j, n in enumerate(names):
        summ = figdata[n][2]["methods"]
        for i, k in enumerate(meths):
            if k not in summ:
                continue
            m, c = STYLE[k]
            y0 = j + (i - 4) * 0.09
            s, (lo, hi) = summ[k]["crpss"], summ[k]["crpss_ci95_dam_year"]
            ax.errorbar(s, y0, xerr=[[s - lo], [hi - s]], fmt=m, color=c, ms=4, lw=1, capsize=0,
                        label=NAMES[k] if j == 0 else None)
    ax.axvline(0, color="#999", lw=0.8)
    ax.set_yticks(range(len(names)), [f"{label[n]}\n(n = {figdata[n][2]['n']})" for n in names])
    ax.set_xlabel("CRPS skill vs climatology, 95 % interval\n(higher = better \u2192)")
    ax.set_title("a  Skill with dam and year held out", loc="left", fontsize=9)
    ax.legend(loc="upper left", bbox_to_anchor=(-0.05, -0.25), ncol=2, frameon=False, fontsize=7)
    bx = axs[1]
    E, pit, summ = figdata["pot"] if "pot" in figdata else figdata[names[0]]
    neff = summ["n_effective_dates"]
    bx.fill_between(TAU_FULL, binom.ppf(0.05, neff, TAU_FULL) / neff, binom.ppf(0.95, neff, TAU_FULL) / neff,
                    color="#e6e6e6", lw=0, label=f"90 % band (n_eff = {neff} dates)")
    bx.plot([0, 1], [0, 1], color="#999", lw=0.8)
    for k in ["clim", "zonal", "idr", "emos", "csg", "qrf"]:
        if k not in pit:
            continue
        m, c = STYLE[k]
        rel = [(pit[k] <= u).mean() for u in TAU_FULL]
        bx.plot(TAU_FULL, rel, color=c, lw=1.1, marker=m, ms=2.5, markevery=10,
                label=f"{NAMES[k].split(' (')[0]} ({summ['methods'][k]['reliability_mad']:.3f})")
    bx.set_xlim(0, 1); bx.set_ylim(0, 1); bx.set_aspect("equal")
    bx.set_xlabel("nominal probability"); bx.set_ylabel("fraction of PIT values below")
    bx.set_title("b  Reliability, heavy-rain days", loc="left", fontsize=9)
    bx.legend(loc="upper left", bbox_to_anchor=(-0.05, -0.25), frameon=False, fontsize=7,
              title="mean departure", title_fontsize=7)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "ml_benchmark.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
