"""Wild cluster bootstrap for the heavy-rain benchmark with few clusters (v0.10.1, review of 25 Dec 2026).

The two-way cluster-robust z in scripts/ml_benchmark.py can be anti-conservative with only seven dam
clusters. Here each method is compared with the gauge climatology by the score difference
d_i = S_clim,i - S_method,i (> 0: method better) on the 589 heavy-rain cases, and H0: mean(d) = 0 is
tested with the wild cluster bootstrap-t with the null imposed (WCR; Cameron, Gelbach & Miller 2008):
  * clusters = dams (G = 7), Webb six-point weights, all 6^7 = 279,936 weight vectors enumerated;
  * clusters = years (G = 13), Rademacher weights, all 2^13 = 8,192 vectors enumerated (sensitivity).
The t statistic uses the one-way CR1 variance with the same clusters. Holm adjustment over the
methods compared with climatology, per score (CRPS, twCRPS at 40 mm).
Input:  outputs/tables/ml_benchmark_cases_pot.csv  (CASES_ONLY=1 SAMPLES=pot python scripts/ml_benchmark.py)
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


def holm(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p); a = np.empty(n)
    a[o] = np.minimum(1, np.maximum.accumulate((n - np.arange(n)) * p[o]))
    return a


def t_cr1(S, ng, n):
    """t for the mean of d from cluster sums S (k x G or G) and cluster sizes ng (G)."""
    G = S.shape[-1]
    m = S.sum(-1) / n
    e = S - m[..., None] * ng
    v = G / (G - 1) * (e ** 2).sum(-1) / n ** 2
    return m / np.sqrt(v)


def wcr(d, groups, weights):
    g = pd.Series(d).groupby(groups)
    S, ng = g.sum().values, g.size().values.astype(float)
    n = len(d)
    t0 = float(t_cr1(S, ng, n))
    G = len(S)
    W = np.array(list(itertools.product(weights, repeat=G)))
    ts = t_cr1(W * S, ng, n)
    p = float(np.mean(np.abs(ts) >= abs(t0) - 1e-12))
    return round(t0, 2), round(p, 4), G, len(W)


def main():
    C = pd.read_csv(TAB / "ml_benchmark_cases_pot.csv", parse_dates=["date"])
    methods = [c[5:] for c in C.columns if c.startswith("crps_") and c != "crps_clim"]
    out = {"n_cases": int(len(C)), "n_dams": int(C.dam.nunique()), "n_years": int(C.date.dt.year.nunique()),
           "method": "wild cluster bootstrap-t, null imposed; dams: Webb weights, full enumeration; "
                     "years: Rademacher, full enumeration", "scores": {}}
    for score, pre in [("crps", "crps_"), ("twcrps_40", "tw40_")]:
        rows = []
        for k in methods:
            d = (C[pre + "clim"] - C[pre + k]).values
            t_d, p_d, Gd, Bd = wcr(d, C.dam.values, WEBB)
            t_y, p_y, Gy, By = wcr(d, C.date.dt.year.values, np.array([-1.0, 1.0]))
            skill = 1 - C[pre + k].mean() / C[pre + "clim"].mean()
            rows.append(dict(method=k, skill=round(float(skill), 3), t_dam=t_d, p_dam=p_d,
                             t_year=t_y, p_year=p_y))
        for col in ["p_dam", "p_year"]:
            for r, a in zip(rows, holm([r[col] for r in rows])):
                r[col + "_holm"] = round(float(a), 4)
        out["scores"][score] = rows
    out["note"] = ("With G = 7 the smallest attainable two-sided p of the dam bootstrap is about "
                   f"{2 / 6 ** 7:.1e}; Webb weights avoid the coarse p-value grid of Rademacher weights with few clusters.")
    (TAB / "wild_cluster_bootstrap.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
