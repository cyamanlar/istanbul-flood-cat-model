"""
R2 - Could the threshold method of surface_water_ml.py find a drainage threshold if there were one?
(v0.9 revision: power test of the negative result)

Synthetic reports on the 37 real cells (>= 15 report days) and the real CERRA-Land daily rain R:
  logit p = a_c + s * max(0, Rtrue - T_c),  T_c drawn uniformly from 20-60 mm,
  a_c set so that the dry-day rate equals the cell's observed rate on days under 5 mm (this keeps the
  non-rain reports), s set so that the rate above 40 mm is about 50 times the dry rate, as observed.
Four scenarios, each refitted with the same hinge model and search grid (10-90 mm):
  ideal      Rtrue = R (the threshold acts on the rain we observe)
  dates      30 % of report days moved by one day (news dates)
  rain       Rtrue = R * lognormal(sigma 0.4): local rain differs from the 5.5 km cell (sigma from the
             gauge/CERRA paired spread, outputs/tables/cerra_land_vs_dams.csv)
  both       dates and rain
Recovery: share of cells with |T_hat - T| <= 10 mm, share on the lower bound, and the correlation of T_hat
with T. If recovery is good in 'ideal' and poor in 'rain'/'both', the method could see a threshold but the
rain data hide it.
Outputs: outputs/tables/surface_water_power_test.json, outputs/figures/surface_water_power_test.png
"""
import contextlib, io, json, os, runpy
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path(os.path.join(HERE, "surface_water_ml.py"))   # same reports, cells, rain and model
os.chdir(os.path.dirname(HERE))
R, Y, n_rep, fit_hinge, TGRID = G["R"], G["Y"], G["n_rep"], G["fit_hinge"], G["TGRID"]
rng = np.random.default_rng(7)
REPS, SIG = 5, 0.4
cells = np.where(n_rep >= G["MIN_DAYS"])[0]

rows = []
for scen in ("ideal", "dates", "rain", "both"):
    for rep in range(REPS):
        for ci in cells:
            r = R[:, ci]; dry = max(Y[r < 5, ci].mean(), 1e-4)
            T = rng.uniform(20, 60)
            a = np.log(dry / (1 - dry)); s = np.log(50) / 20                     # x50 at 20 mm above T
            rt = r * np.exp(rng.normal(-SIG ** 2 / 2, SIG, len(r))) if scen in ("rain", "both") else r
            p = 1 / (1 + np.exp(-(a + s * np.maximum(0, rt - T))))
            y = rng.random(len(r)) < p
            if scen in ("dates", "both"):
                k = np.where(y)[0]; mv = k[rng.random(len(k)) < 0.3]
                y[mv] = False; y[np.clip(mv + rng.choice([-1, 1], len(mv)), 0, len(y) - 1)] = True
            That = fit_hinge(r, y.astype(float))[0]
            rows.append(dict(scenario=scen, rep=rep, cell=int(ci), T=T, T_hat=float(That), report_days=int(y.sum())))
    print(scen, "done", flush=True)
df = pd.DataFrame(rows)
summ = {}
for scen, g in df.groupby("scenario", sort=False):
    summ[scen] = dict(cells=int(len(g)), within_10mm=round(float((abs(g.T_hat - g["T"]) <= 10).mean()), 3),
                      at_lower_bound=round(float((g.T_hat <= TGRID[0]).mean()), 3),
                      corr_T_hat_T=round(float(np.corrcoef(g["T"], g.T_hat)[0, 1]), 3),
                      median_report_days=int(g.report_days.median()))
observed = dict(at_lower_bound=round(31 / 37, 3))
json.dump(dict(reps=REPS, rain_sigma=SIG, scenarios=summ, observed=observed), open("outputs/tables/surface_water_power_test.json", "w"), indent=2)
print(json.dumps(summ, indent=1))

fig, ax = plt.subplots(1, 4, figsize=(18, 4.2), sharey=True)
for a, (scen, g) in zip(ax, df.groupby("scenario", sort=False)):
    a.plot(g["T"], g.T_hat, "o", ms=3, alpha=.5); a.plot([20, 60], [20, 60], "k--", lw=1)
    a.set_title(f"{scen}: {summ[scen]['within_10mm']:.0%} within 10 mm, {summ[scen]['at_lower_bound']:.0%} on bound", fontsize=9)
    a.set_xlabel("true threshold (mm)"); a.spines[["top", "right"]].set_visible(False)
ax[0].set_ylabel("estimated threshold (mm)")
plt.tight_layout(); plt.savefig("outputs/figures/surface_water_power_test.png", dpi=110)
