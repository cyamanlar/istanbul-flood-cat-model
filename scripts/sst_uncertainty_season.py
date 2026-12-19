"""
R4 and R5 - sampling uncertainty of the SST losses, and which season drives them (v0.9 revision)

Uses the catalogue, transposition and loss engine of scripts/sst_losses.py (hybrid catalogue, fixed
gauge factor, the central version).
R4: year-block bootstrap (50 resamples of 15,000 years). The 41 catalogue years are resampled with replacement and the storms of the
    chosen years form a new catalogue (a year drawn twice counts twice).
    Reported: 5-95 % range of AAL (all storms of a year), 1-in-100, 1-in-200 and TVaR 99.5 % (OEP).
R5: seasonal catalogues. Warm season (May-October, mostly convective) and cold season (November-April,
    mostly frontal and cyclonic) storms, each with its own rate (storms per year), 50,000 years each.
    Shares of the annual loss and of the tail years, and the losses of each season alone.
Outputs: outputs/tables/sst_uncertainty_season.json, outputs/figures/sst_uncertainty_season.png
"""
import contextlib, io, json, os, runpy, sys, time
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["SST_SETUP_ONLY"] = "1"                               # set up the catalogue only; writes nothing
t0 = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path(os.path.join(HERE, "sst_losses.py"))
os.chdir(os.path.dirname(HERE))
financial = sys.modules["src.financial"]
cfg, keep, dates, members, pos = G["cfg"], G["keep"], pd.to_datetime(G["dates"]), G["members"], G["pos"]
thr, RPS = G["thr"], (100, 200)
rng = np.random.default_rng(11)
NB, NYB = int(os.environ.get("NB", 50)), int(os.environ.get("NYB", 15000))
cat_year = dates.year.values; years = np.unique(cat_year); ncat = len(keep)
print(f"set-up {time.time() - t0:.0f}s, catalogue {ncat} storms, {len(years)} years", flush=True)


def simulate(NY, lam, probs):
    """Draw NY years: Poisson(lam) storms each, catalogue slots by probs; returns OEP annual losses."""
    kyr = rng.poisson(lam, NY); yr_of = np.repeat(np.arange(NY), kyr); NS = len(yr_of)
    s_idx = rng.choice(ncat, NS, p=probs); new = pos[rng.integers(0, len(pos), NS)]
    row_h = s_idx.copy()
    for slot, ids in members.items():
        m = s_idx == slot; row_h[m] = rng.choice(ids, m.sum())
    G["make_rain"].__globals__.update(NY=NY, kyr=kyr, yr_of=yr_of, NS=NS, s_idx=s_idx, new=new, row_h=row_h)   # runpy returns a copy
    rain = G["make_rain"]("hybrid", "fixed", False)
    act = np.where(rain.max(1) > thr)[0]
    g = financial.run_losses(rain[act], G["grid_s"], G["loc_s"], cfg, np.random.default_rng(rng.integers(1e9)))["gross"]
    oep = np.zeros(NY); np.maximum.at(oep, yr_of[act], g)
    aep = np.bincount(yr_of[act], weights=g, minlength=NY)
    return oep, aep


def metrics(oep, aep):
    q = financial.loss_at_rp(oep, RPS)
    return dict(AAL=float(aep.mean()), L100=q[100], L200=q[200], TVaR99_5=financial.tvar(oep, 0.995))


# R4: year-block bootstrap of the catalogue
boot = []
for b in range(NB):
    yy = rng.choice(years, len(years), replace=True)
    w = np.array([np.sum(yy == y) for y in cat_year], float)              # storms of a year drawn k times count k times
    if w.sum() == 0:
        continue
    oep, aep = simulate(NYB, w.sum() / len(years), w / w.sum())
    boot.append(metrics(oep, aep))
    if b % 10 == 9:
        print(f"bootstrap {b + 1}, {time.time() - t0:.0f}s", flush=True)
B = pd.DataFrame(boot)
oep0, aep0 = simulate(50000, ncat / len(years), np.full(ncat, 1 / ncat))
central = metrics(oep0, aep0)
r4 = {k: dict(central_m=round(central[k] / 1e6, 2), p5_m=round(float(B[k].quantile(.05)) / 1e6, 2),
              p95_m=round(float(B[k].quantile(.95)) / 1e6, 2)) for k in central}
print("R4", r4, flush=True)

# R5: seasonal catalogues
warm = np.isin(np.asarray(dates.month), [5, 6, 7, 8, 9, 10])
r5, curves = {}, {}
for name, msk in (("warm May-Oct", warm), ("cold Nov-Apr", ~warm)):
    p = msk / msk.sum()
    oep, aep = simulate(50000, msk.sum() / len(years), p)
    r5[name] = dict(storms=int(msk.sum()), rate_per_year=round(msk.sum() / len(years), 2),
                    **{k: round(v / 1e6, 2) for k, v in metrics(oep, aep).items()})
    curves[name] = np.sort(oep)[::-1]
r5["warm_share_of_AAL"] = round(r5["warm May-Oct"]["AAL"] / (r5["warm May-Oct"]["AAL"] + r5["cold Nov-Apr"]["AAL"]), 3)
print("R5", r5, flush=True)
json.dump(dict(version="hybrid catalogue, fixed gauge factor", bootstrap_resamples=int(len(B)), bootstrap_years_each=NYB,
               R4_bootstrap=r4, R5_seasons=r5), open("outputs/tables/sst_uncertainty_season.json", "w"), indent=2)

fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
ks = ["AAL", "L100", "L200", "TVaR99_5"]
ax[0].errorbar(range(4), [r4[k]["central_m"] for k in ks],
               yerr=[[r4[k]["central_m"] - r4[k]["p5_m"] for k in ks], [r4[k]["p95_m"] - r4[k]["central_m"] for k in ks]],
               fmt="o", capsize=6, color="#e0a02b")
ax[0].set_xticks(range(4)); ax[0].set_xticklabels(["AAL", "1-in-100", "1-in-200", "TVaR 99.5 %"])
ax[0].set_ylabel("EUR m"); ax[0].set_title("SST losses: 5-95 % range from resampling catalogue years", fontsize=10)
rp = 50000 / np.arange(1, 50001)
for name, cv in curves.items():
    ax[1].plot(rp, cv / 1e6, label=name)
ax[1].set_xscale("log"); ax[1].set_xlim(2, 1000); ax[1].set_ylim(0, 60); ax[1].set_xlabel("return period (years)")
ax[1].set_ylabel("EUR m"); ax[1].set_title("Losses from each season's storms alone", fontsize=10); ax[1].legend(frameon=False)
for a in ax:
    a.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig("outputs/figures/sst_uncertainty_season.png", dpi=110)
print(f"done {time.time() - t0:.0f}s")
