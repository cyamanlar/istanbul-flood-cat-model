"""
R1 - Is the magnitude-dependent gauge/CERRA-Land ratio real, or an artefact of small sorted samples?
(v0.9 revision; tests step 1 of scripts/stochastic_rescaling.py)

Observed statistic (as in stochastic_rescaling.py): per side, gauge and CERRA-Land annual maxima of
all dams (2011-2023) are sorted separately; log(gauge_k / CERRA_k) is regressed on the Gringorten
normal score of k; slope b.
Null A, "same shape" (the Wright & Holman assumption): each dam's gauge sample is its own CERRA-Land
  cell distribution times a constant c_d (the dam's mean ratio). Both samples (13 years each) are drawn
  independently from the cell's 41-year CERRA record (1985-2025), so only sampling noise and the pooling
  of dams with different c_d act. p_A = share of simulated slopes >= observed.
Null B, "extra point-scale spread": gauge = c_d * CERRA * eps, eps lognormal with the spread that makes
  each dam's simulated gauge log-sd equal its observed log-sd (point rain is more variable than a 5.5 km
  cell). If B reproduces the slope, the magnitude dependence is the scale effect, not CERRA missing
  extremes more.
Outputs: outputs/tables/gauge_ratio_null_test.json, outputs/figures/gauge_ratio_null_test.png
"""
import json, os
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rng = np.random.default_rng(2026)
NSIM = 10000
DAMS = {"Ömerli": (41.04, 29.35), "Darlik": (41.09, 29.58), "Elmali": (41.08, 29.10), "Terkos": (41.33, 28.60),
        "B.çekmece": (41.05, 28.55), "Sazlidere": (41.13, 28.69), "Alibey": (41.10, 28.92)}
d = pd.read_csv("outputs/tables/cerra_land_vs_dams.csv").dropna()
am = pd.read_csv("data/hazard/cerra_land_annual_max_wide.csv")


def slope(x, y):
    x, y = np.sort(x), np.sort(y); n = len(x)
    z = stats.norm.ppf((np.arange(1, n + 1) - 0.44) / (n + 0.12))
    return np.polyfit(z, np.log(y / x), 1)[0]


# each dam's 41-year CERRA record (the cell nearest the dam, as in cerra_land_vs_dams.py)
rec = {}
for dam, (la, lo) in DAMS.items():
    k = ((am.lat - la) ** 2 + ((am.lon - lo) * 0.75) ** 2).idxmin()
    r = am[(am.lat == am.lat[k]) & (am.lon == am.lon[k])].pmax_mm.values
    rec[dam] = r[r > 0]

out, sims = {}, {}
for side in ("Europe", "Asia"):
    g = d[d.side == side]
    dams = g.dam.unique()
    b_obs = slope(g.cerra_amax.values, g.gauge_amax.values)
    c = {dm: np.exp(np.log(g[g.dam == dm].gauge_amax / g[g.dam == dm].cerra_amax).mean()) for dm in dams}
    n = {dm: int((g.dam == dm).sum()) for dm in dams}
    sd_g = {dm: np.log(g[g.dam == dm].gauge_amax).std(ddof=1) for dm in dams}
    sd_c = {dm: np.log(g[g.dam == dm].cerra_amax).std(ddof=1) for dm in dams}
    sA, sB = np.empty(NSIM), np.empty(NSIM)
    for s in range(NSIM):
        xa, ya, xb, yb = [], [], [], []
        for dm in dams:
            r = rec[dm]
            x = rng.choice(r, n[dm]); y = c[dm] * rng.choice(r, n[dm])          # null A: same shape, independent years
            xa.append(x); ya.append(y)
            sig = np.sqrt(max(sd_g[dm] ** 2 - sd_c[dm] ** 2, 0.0))
            x2 = rng.choice(r, n[dm]); eps = np.exp(rng.normal(-sig ** 2 / 2, sig, n[dm]))
            xb.append(x2); yb.append(c[dm] * x2 * eps)                          # null B: extra point-scale spread
        sA[s] = slope(np.concatenate(xa), np.concatenate(ya)); sB[s] = slope(np.concatenate(xb), np.concatenate(yb))
    sims[side] = (b_obs, sA, sB)
    out[side] = dict(n=int(len(g)), slope_observed=round(float(b_obs), 3),
                     nullA_same_shape=dict(mean=round(float(sA.mean()), 3), p95=round(float(np.percentile(sA, 95)), 3),
                                           p_ge_observed=round(float((sA >= b_obs).mean()), 4)),
                     nullB_point_spread=dict(mean=round(float(sB.mean()), 3), p5_p95=[round(float(np.percentile(sB, q)), 3) for q in (5, 95)],
                                             p_ge_observed=round(float((sB >= b_obs).mean()), 4)),
                     gauge_logsd_minus_cerra_logsd={dm: round(float(sd_g[dm] - sd_c[dm]), 3) for dm in dams})
    print(side, out[side], flush=True)

json.dump(dict(simulations=NSIM, method=__doc__.split("Outputs")[0].strip(), sides=out),
          open("outputs/tables/gauge_ratio_null_test.json", "w"), indent=2, ensure_ascii=False)
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for a, side in zip(ax, ("Europe", "Asia")):
    b_obs, sA, sB = sims[side]
    a.hist(sA, 60, color="#9bb7d9", alpha=.8, label="null A: same shape (sampling only)")
    a.hist(sB, 60, color="#e8b27a", alpha=.7, label="null B: extra point-scale spread")
    a.axvline(b_obs, color="k", lw=2, label=f"observed {b_obs:.3f}")
    a.set_title(f"{side} side", fontsize=10); a.set_xlabel("slope of log(gauge/CERRA) on normal score")
    a.spines[["top", "right"]].set_visible(False)
ax[0].legend(frameon=False, fontsize=8)
plt.tight_layout(); plt.savefig("outputs/figures/gauge_ratio_null_test.png", dpi=110)
