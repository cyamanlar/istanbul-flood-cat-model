"""Wild cluster bootstrap for the heavy-rain benchmark with few clusters (v0.10.2, reviews of 25-26 Dec 2026).

Each method is compared with a reference by the score difference d_i = S_ref,i - S_method,i (> 0: method
better) on the 589 heavy-rain cases, and H0: mean(d) = 0 is tested with the wild cluster bootstrap-t with the
null imposed (WCR; Cameron, Gelbach & Miller 2008); the t statistic uses the one-way CR1 variance.

Primary clustering: years (G = 13). The same storm reaches all dams on the same day, so cases at different dams
are not independent within a date; dates are nested in years, so year clusters capture that dependence, and
dam clusters (G = 7) do not. Year clusters use Webb six-point weights (Webb 2023) with 99,999 random draws, and
Rademacher weights with all 2^13 vectors as a check. Dam clusters (Webb weights, all 6^7 vectors) are reported
as a secondary result. Holm adjustment over the methods compared with each reference, per score.

Heavy-rain days: CRPS and threshold-weighted CRPS at 20, 30, 40 and 50 mm against the gauge climatology for every
method, the two EMOS forms against the seasonal climatology, and pairwise comparisons among the two EMOS forms and
the two machine-learning methods (Holm over the six pairs). ERA5-wet days and annual maxima: CRPS against the
gauge climatology.
Input:  outputs/tables/ml_benchmark_cases_{pot,wet,annmax}.csv  (CASES_ONLY=1 python scripts/ml_benchmark.py)
Output: outputs/tables/wild_cluster_bootstrap.json
"""
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"
WEBB = np.array([-np.sqrt(1.5), -1, -np.sqrt(0.5), np.sqrt(0.5), 1, np.sqrt(1.5)])
RADEMACHER = np.array([-1.0, 1.0])
B_RANDOM = 99999


def holm(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p); a = np.empty(n)
    a[o] = np.minimum(1, np.maximum.accumulate((n - np.arange(n)) * p[o]))
    return a


def t_cr1(S, ng, n):
    G = S.shape[-1]
    m = S.sum(-1) / n
    e = S - m[..., None] * ng
    v = G / (G - 1) * (e ** 2).sum(-1) / n ** 2
    return m / np.sqrt(v)


def wcr(d, groups, weights, enumerate_all, rng=None):
    g = pd.Series(d).groupby(groups)
    S, ng = g.sum().values, g.size().values.astype(float)
    n, G = len(d), len(S)
    t0 = float(t_cr1(S, ng, n))
    if enumerate_all:
        W = np.array(list(itertools.product(weights, repeat=G)))
    else:
        W = rng.choice(weights, size=(B_RANDOM, G))
    ts = t_cr1(W * S, ng, n)
    if enumerate_all:
        p = float(np.mean(np.abs(ts) >= abs(t0) - 1e-12))
    else:
        p = float((1 + np.sum(np.abs(ts) >= abs(t0) - 1e-12)) / (B_RANDOM + 1))
    return round(t0, 2), round(p, 4)


def main():
    C = pd.read_csv(TAB / "ml_benchmark_cases_pot.csv", parse_dates=["date"])
    year, dam = C.date.dt.year.values, C.dam.values
    methods = [c[5:] for c in C.columns if c.startswith("crps_") and c != "crps_clim"]
    scores = [("crps", "crps_")] + [(f"twcrps_{t}", f"tw{t}t_") for t in (20, 30, 40, 50)]
    rng = np.random.default_rng(2026)
    out = {"n_cases": int(len(C)), "n_dams": int(C.dam.nunique()), "n_years": int(len(np.unique(year))),
           "primary": "year clusters, Webb weights, 99,999 random draws",
           "checks": ["year clusters, Rademacher weights, all 2^13 vectors",
                      "dam clusters, Webb weights, all 6^7 vectors (ignores same-day dependence across dams)"],
           "vs_climatology": {}, "vs_seasonal_climatology": {}}
    for ref, comps, key in [("clim", methods, "vs_climatology"), ("clim_season", ["emos", "csg"], "vs_seasonal_climatology")]:
        for score, pre in scores:
            if pre + ref not in C:
                continue
            rows = []
            for k in comps:
                if pre + k not in C:
                    continue
                d = (C[pre + ref] - C[pre + k]).values
                t_y, p_y = wcr(d, year, WEBB, False, rng)
                _, p_yr = wcr(d, year, RADEMACHER, True)
                t_d, p_d = wcr(d, dam, WEBB, True)
                rows.append(dict(method=k, skill=round(float(1 - C[pre + k].mean() / C[pre + ref].mean()), 3),
                                 t_year=t_y, p_year=p_y, p_year_rademacher=p_yr, t_dam=t_d, p_dam=p_d))
            for col in ["p_year", "p_dam"]:
                for r, a in zip(rows, holm([r[col] for r in rows])):
                    r[col + "_holm"] = round(float(a), 4)
            out[key][score] = rows
    # pairwise among the EMOS forms and the machine-learning methods (heavy-rain days, CRPS)
    rows = []
    for a, b2 in itertools.combinations(["emos", "csg", "qgbm", "qrf"], 2):
        d = (C["crps_" + b2] - C["crps_" + a]).values           # > 0: a better
        t_y, p_y = wcr(d, year, WEBB, False, rng)
        t_d, p_d = wcr(d, dam, WEBB, True)
        rows.append(dict(a=a, b=b2, mean_diff_mm=round(float(d.mean()), 4), t_year=t_y, p_year=p_y, t_dam=t_d, p_dam=p_d))
    for col in ["p_year", "p_dam"]:
        for r, q in zip(rows, holm([r[col] for r in rows])):
            r[col + "_holm"] = round(float(q), 4)
    out["pairwise_heavy_rain_crps"] = rows
    # other samples: CRPS against climatology
    for name in ["wet", "annmax"]:
        f = TAB / f"ml_benchmark_cases_{name}.csv"
        if not f.exists():
            continue
        D = pd.read_csv(f, parse_dates=["date"])
        yr, dm = D.date.dt.year.values, D.dam.values
        meths = [c[5:] for c in D.columns if c.startswith("crps_") and c != "crps_clim"]
        rows = []
        for k in meths:
            d = (D["crps_clim"] - D["crps_" + k]).values
            t_y, p_y = wcr(d, yr, WEBB, False, rng)
            t_d, p_d = wcr(d, dm, WEBB, True)
            rows.append(dict(method=k, skill=round(float(1 - D["crps_" + k].mean() / D["crps_clim"].mean()), 3),
                             t_year=t_y, p_year=p_y, t_dam=t_d, p_dam=p_d))
        for col in ["p_year", "p_dam"]:
            for r, q in zip(rows, holm([r[col] for r in rows])):
                r[col + "_holm"] = round(float(q), 4)
        out[f"{name}_vs_climatology_crps"] = rows
    (TAB / "wild_cluster_bootstrap.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    for key in ["vs_climatology", "vs_seasonal_climatology"]:
        for score, rows in out[key].items():
            for r in rows:
                if r["method"] in ("emos", "csg", "qrf", "qgbm", "factor") and score == "crps":
                    print(key, score, r)
    for key in ["pairwise_heavy_rain_crps", "wet_vs_climatology_crps", "annmax_vs_climatology_crps"]:
        for r in out.get(key, []):
            print(key, r)


if __name__ == "__main__":
    main()
