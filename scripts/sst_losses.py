"""
Portfolio losses from the SST hazard vs the current ERA5-GEV copula hazard (v0.9, step 6)

SST hazard (scripts/sst_frequency.py, applied to the whole portfolio at once):
  * one transposition domain for the city: union of the European- and Asian-side SLAM "shape" domains
    (scripts/slam_istanbul.py);
  * catalogue: the 10 n largest non-overlapping CERRA-Land storms (3x3-cell window mean) centred in it,
    lambda = 10 storms per year (Wright et al. 2017);
  * each storm is moved as a whole field so that its centre lands on a random domain position; every
    location reads the rain of its nearest CERRA-Land land cell (5.5 km);
  * rescaled by exp(mu_target - mu_source) (index ratio, capped 0.5-2), then gauge-corrected at the target
    by side, three variants: none / fixed factor exp(a) / magnitude-dependent exp(a + b z), z <= 1.72;
  * every storm is a loss event; annual loss = sum (AEP) and maximum (OEP) of the year's storms.
Hybrid catalogue (scripts/wrf_hybrid_catalog.py): the CERRA storm days that have a WRF 1 km run (2009 with
its eight members, 2011, 2015, 2016, 2017) take the WRF field (5.5 km block mean) inside the WRF domain and
CERRA outside it. WRF parts get no gauge correction (WRF already matches or exceeds the dam gauges:
sorted-value ratio 1.08-1.44); a second hybrid divides WRF by that event ratio (2009: their mean).
2026 lies after CERRA ends (2025) and stays out of the frequency analysis.
Current hazard: run_model.py's ERA5 GEV + zonal factors + Gaussian copula, one event per year,
at corr_length 40 km (config) and 66 km (scripts/stochastic_rescaling.py).
Same portfolio, vulnerability and financial terms in every run.

Outputs: outputs/tables/sst_losses.csv, sst_losses.json, outputs/figures/sst_losses.png
"""
import importlib.util, json, os, sys, time, warnings
import numpy as np, pandas as pd
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
spec = importlib.util.spec_from_file_location("slam", os.path.join(HERE, "slam_istanbul.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
os.chdir(ROOT)
from src import exposure, financial, hazard  # noqa: E402

t0 = time.time()
cfg = json.load(open("config.json", encoding="utf-8"))
NY = int(os.environ.get("SST_YEARS", 50000)); LAM = 10; Z_MAX = 1.72
RPS = (10, 25, 50, 100, 200, 500)
P, lat, lon, land, years = S.P, S.lat, S.lon, S.land, S.years
ny, nx = P.shape[1:]
rng = np.random.default_rng(cfg["random_seed"] + 7)

# index field: mean and sd of log annual maxima per CERRA cell (as in sst_frequency.py)
am = pd.read_csv("data/hazard/cerra_land_annual_max_wide.csv"); am = am[am.pmax_mm > 0]
st = am.assign(l=np.log(am.pmax_mm)).groupby(["lat", "lon"]).l.agg(["mean", "std"]).reset_index()
MU = np.full((ny, nx), np.nan); SD = np.full((ny, nx), np.nan)
ii = np.abs(lat[None, :] - st.lat.values[:, None]).argmin(1); jj = np.abs(lon[None, :] - st.lon.values[:, None]).argmin(1)
MU[ii, jj] = st["mean"].values; SD[ii, jj] = st["std"].values
MU = ndimage.gaussian_filter(np.nan_to_num(MU, nan=np.nanmean(MU)), 1)
SD = np.nan_to_num(SD, nan=np.nanmean(SD))
gc = json.load(open("outputs/tables/stochastic_rescaling.json"))["step1_gauge_ratio"]

# portfolio, each location on its nearest CERRA land cell
cells = hazard.grid_cells()
loc = exposure.build_portfolio(cfg, cells, np.random.default_rng(cfg["random_seed"] + 100))
tiv = loc.TIV.sum()
li, lj = np.nonzero(land)
d2 = (lat[li][None, :] - loc.Latitude.values[:, None]) ** 2 + ((lon[lj][None, :] - loc.Longitude.values[:, None]) * 0.75) ** 2
k = d2.argmin(1)
ucell, inv = np.unique(np.stack([li[k], lj[k]], 1), axis=0, return_inverse=True)
iu, ju = ucell[:, 0], ucell[:, 1]
loc_s = loc.copy(); loc_s["cell_id"] = inv.ravel()
grid_s = pd.DataFrame({"cell_id": np.arange(len(ucell))})
# side of the Bosphorus per target cell (line through 41.00N 29.00E, tilted NNE)
europe = lon[ju] < 29.0 + 0.4 * (lat[iu] - 41.0)
A = np.where(europe, np.log(gc["Europe"]["R_at_median"]), np.log(gc["Asia"]["R_at_median"]))
Bz = np.where(europe, gc["Europe"]["slope_logR_per_z"], gc["Asia"]["slope_logR_per_z"])

# city transposition domain and storm catalogue
D = S.doms["European side (41.10N 28.75E)|shape"] | S.doms["Asian side (41.05N 29.30E)|shape"]
pos = np.argwhere(D)
M3 = ndimage.uniform_filter(P, size=(1, 3, 3), mode="constant")
sub = M3[:, pos[:, 0], pos[:, 1]]
score, cidx = sub.max(1), sub.argmax(1)
taken = np.zeros(len(score), bool); keep = []
for t in np.argsort(-score):
    if taken[max(t - 1, 0):t + 2].any():
        continue
    keep.append(t); taken[t] = True
    if len(keep) == LAM * len(years):
        break
keep = np.array(keep); cen = pos[cidx[keep]]; Pc = P[keep]
dates = pd.to_datetime(S.ds.time.values[keep]).strftime("%Y-%m-%d")
print(f"domain {len(pos)} positions, catalogue {len(keep)} storms (min {score[keep].min():.1f} mm), "
      f"{len(ucell)} target cells, {time.time() - t0:.0f}s", flush=True)

# hybrid rows: CERRA catalogue + WRF fields
W = np.load("outputs/hazard/wrf_on_cerra_grid.npz", allow_pickle=True)
cov = W["covered"]
WRF_RATIO = {"ist2011": 1.13, "ist2015": 1.24, "ist2016": 1.08, "ist2017": 1.44}   # sorted WRF / gauge sums, 7 dams
WRF_RATIO["ist2009"] = float(np.mean(list(WRF_RATIO.values())))
rows_P, rows_cen, rows_w, rows_sc, members = [Pc], [cen], [np.zeros(len(keep), bool)], [np.ones(len(keep))], {}
nrow = len(keep); cat_dates = pd.to_datetime(dates); hyb_log = []
for stm in pd.unique(W["storms"]):
    if stm == "ist2026":
        continue
    sel = np.where(W["storms"] == stm)[0]
    dd = pd.Timestamp("2009-09-09") if stm == "ist2009" else pd.Timestamp(W["dates"][sel[0]])
    gap = np.abs((cat_dates - dd).days)
    slot = int(np.argmin(gap)) if gap.min() <= 1 else len(keep) - 1          # else: replaces the weakest storm
    ids = []
    for m in sel:
        F = np.where(cov, np.nan_to_num(W["fields"][m]), Pc[slot])
        f3 = ndimage.uniform_filter(F, 3, mode="constant")[pos[:, 0], pos[:, 1]]
        rows_P.append(F[None]); rows_cen.append(pos[[int(f3.argmax())]]); rows_w.append(np.array([True]))
        rows_sc.append(np.array([1 / WRF_RATIO[stm]])); ids.append(nrow); nrow += 1
    members[slot] = np.array(ids)
    hyb_log.append(dict(storm=stm, catalogue_date=str(cat_dates[slot].date()), in_catalogue=bool(gap.min() <= 1),
                        cerra_window_mm=round(float(score[keep][slot]), 1), wrf_members=len(sel)))
Pall = np.concatenate(rows_P); cen_all = np.concatenate(rows_cen); isW = np.concatenate(rows_w); wsc = np.concatenate(rows_sc)
print("hybrid:", hyb_log, flush=True)

# stochastic storms (common random numbers for every variant)
kyr = rng.poisson(LAM, NY); yr_of = np.repeat(np.arange(NY), kyr); NS = len(yr_of)
s_idx = rng.integers(0, len(keep), NS); new = pos[rng.integers(0, len(pos), NS)]
row_h = s_idx.copy()
for slot, ids in members.items():
    m = s_idx == slot; row_h[m] = rng.choice(ids, m.sum())
print(f"{NS:,} storms in {NY:,} years, {time.time() - t0:.0f}s", flush=True)


def make_rain(catalogue, gauge, wrf_scaled=False):
    row = s_idx if catalogue == "CERRA" else row_h
    out = np.zeros((NS, len(ucell)), "float32")
    for s0 in range(0, NS, 50000):
        sl = slice(s0, s0 + 50000); r = row[sl]
        di = (new[sl, 0] - cen_all[r, 0])[:, None]; dj = (new[sl, 1] - cen_all[r, 1])[:, None]
        si, sj = iu[None, :] - di, ju[None, :] - dj
        inside = (si >= 0) & (si < ny) & (sj >= 0) & (sj < nx)
        si, sj = np.clip(si, 0, ny - 1), np.clip(sj, 0, nx - 1)
        x = Pall[r[:, None], si, sj] * np.clip(np.exp(MU[iu, ju][None, :] - MU[si, sj]), 0.5, 2.0) * inside
        fromW = isW[r][:, None] & cov[si, sj]
        z = np.clip((np.log(np.maximum(x, 0.1)) - MU[iu, ju]) / SD[iu, ju], -Z_MAX, Z_MAX)
        g = {"none": np.ones_like(x), "fixed": np.exp(A) + 0 * x, "magnitude": np.exp(A + Bz * z)}[gauge]
        w = wsc[r][:, None] if wrf_scaled else 1.0
        out[sl] = np.where(fromW, x * w, x * g)
    return out


thr = min(cfg["vulnerability"]["prone"]["drainage_capacity_mm"], cfg["vulnerability"]["standard"]["drainage_capacity_mm"])


def metrics(annual):
    rp = financial.loss_at_rp(annual, RPS)
    return dict(AAL=float(annual.mean()), **{f"L{r}": rp[r] for r in RPS}, TVaR99_5=financial.tvar(annual, 0.995))


def cmax(r):
    m = np.zeros(NY); np.maximum.at(m, yr_of, r.max(1)); return m


SETUP_ONLY = os.environ.get("SST_SETUP_ONLY") == "1"      # set up the catalogue and engine only (used by sst_uncertainty_season.py)
if not SETUP_ONLY:
    VAR = ("none", "fixed", "magnitude")
    CATS = (("CERRA", False), ("hybrid", False), ("hybrid", True))
    rows, curves, extra = [], {}, {}
    for cat, wscaled in CATS:
        for v in VAR:
            name = f"{cat}{' (WRF scaled to gauges)' if wscaled else ''}, gauge correction: {v}"
            rain = make_rain(cat, v, wscaled)
            act = np.where(rain.max(1) > thr)[0]
            res = financial.run_losses(rain[act], grid_s, loc_s, cfg, np.random.default_rng(cfg["random_seed"] + 1))
            g = res["gross"]
            aep = np.bincount(yr_of[act], weights=g, minlength=NY)
            oep = np.zeros(NY); np.maximum.at(oep, yr_of[act], g)
            for basis, arr in (("AEP", aep), ("OEP", oep)):
                rows.append(dict(hazard=f"SST {name}", catalogue=cat, wrf_scaled=wscaled, gauge=v, basis=basis, **metrics(arr)))
            curves[name] = np.sort(oep)[::-1]
            cm = cmax(rain)
            extra[name] = dict(storms_above_threshold_per_year=round(len(act) / NY, 3), years_with_loss_share=round(float((aep > 0).mean()), 3),
                               city_max_rain_RL100_mm=round(float(np.quantile(cm, 0.99)), 1), city_max_rain_RL200_mm=round(float(np.quantile(cm, 0.995)), 1))
            del rain
            print(name, round(rows[-1]["AAL"] / 1e6, 2), round(rows[-1]["L200"] / 1e6, 1), f"{time.time() - t0:.0f}s", flush=True)

    # in-place storms (no transposition, no secondary uncertainty): CERRA 2009 and the WRF runs incl. 2026
    cfg0 = {**cfg, "vulnerability": {**cfg["vulnerability"], "secondary_uncertainty_cv": 0}}
    inplace = []
    i09 = np.where(dates == "2009-09-09")[0]
    cases = ([("CERRA 2009-09-09", Pc[i09[0]], False)] if len(i09) else []) + \
            [(f"WRF {r} {d}", np.where(cov, np.nan_to_num(f), 0), True) for r, d, f in zip(W["runs"], W["dates"], W["fields"])]
    oep_ref = curves["hybrid, gauge correction: fixed"]
    for nm, F, isw in cases:
        x = F[iu, ju][None, :] * (1.0 if isw else np.exp(A))
        l = float(financial.run_losses(x, grid_s, loc_s, cfg0, rng)["gross"][0])
        inplace.append(dict(case=nm, max_rain_on_portfolio_mm=round(float(x.max()), 1), loss_EUR=round(l),
                            implied_RP_hybrid_fixed_OEP_yrs=round(float(NY / max((oep_ref >= l).sum(), 1)), 1) if l > 0 else None))
    print(pd.DataFrame(inplace).to_string(), flush=True)

    # current hazard at corr_length 40 and 66 km
    amax, synthetic = hazard.load_annual_max(cfg, cells, np.random.default_rng(cfg["random_seed"]))
    gev = hazard.fit_cells(amax, regional_shape=cfg["hazard"].get("regional_shape", True))
    for L in (40, 66):
        ev = hazard.simulate_event_set(gev, NY, L, np.random.default_rng(cfg["random_seed"]), cfg["hazard"].get("max_daily_rain_mm", 400.0))
        g = financial.run_losses(ev, gev, loc, cfg, np.random.default_rng(cfg["random_seed"] + 1))["gross"]
        rows.append(dict(hazard=f"current: ERA5 GEV x zonal factor, copula L={L} km", basis="annual event", **metrics(g)))
        curves[f"current, L={L} km"] = np.sort(g)[::-1]
        print("current", L, rows[-1]["AAL"] / 1e6, rows[-1]["L200"] / 1e6, f"{time.time() - t0:.0f}s", flush=True)

    tab = pd.DataFrame(rows)
    tab["L200_pct_TIV"] = tab.L200 / tiv * 100
    tab.round(1).to_csv("outputs/tables/sst_losses.csv", index=False)
    json.dump(dict(n_years=NY, lam=LAM, storms=int(NS), domain_positions=int(len(pos)), catalogue_storms=int(len(keep)),
                   target_cells=int(len(ucell)), locations=int(len(loc)), TIV_EUR=float(tiv), variants=extra,
                   hybrid=hyb_log, wrf_gauge_ratio=WRF_RATIO, in_place=inplace,
                   table=tab.round(1).to_dict(orient="records")), open("outputs/tables/sst_losses.json", "w"), indent=2)

    fig, ax = plt.subplots(1, 2, figsize=(15, 5.5))
    col = {"none": "#2f78d6", "fixed": "#e0a02b", "magnitude": "#e0712b"}
    rp = NY / np.arange(1, NY + 1)
    for name, c in curves.items():
        if name.startswith("current"):
            ax[0].plot(rp, c / 1e6, color="0.3", ls="--" if "40" in name else ":", lw=1.6, label=name)
        elif "scaled" not in name:
            ax[0].plot(rp, c / 1e6, color=col[name.split(": ")[1]], lw=2 if name.startswith("hybrid") else 1, alpha=1 if name.startswith("hybrid") else .5,
                       label=("SST " + name).replace(", gauge correction", ""))
    ax[0].set_xscale("log"); ax[0].set_xlim(2, 1000); ax[0].axvline(200, color="0.8", lw=0.8); ax[0].set_ylim(0, 80)
    ax[0].set_xticks([2, 5, 10, 25, 50, 100, 200, 500]); ax[0].set_xticklabels([2, 5, 10, 25, 50, 100, 200, 500])
    ax[0].set_xlabel("return period (years)"); ax[0].set_ylabel("gross loss (EUR m)"); ax[0].legend(frameon=False, fontsize=7.5)
    ax[0].set_title("Occurrence exceedance (largest event of the year); thin = CERRA-only catalogue", fontsize=10)
    t = tab[tab.basis != "AEP"]
    lab = [h.replace("SST ", "").replace(", gauge correction:", " |").replace("current: ERA5 GEV x zonal factor, copula ", "current ")
           .replace(" (WRF scaled to gauges)", "+WRF/gauge") for h in t.hazard]
    cl = [col.get(h.split(": ")[-1], "0.6") for h in t.hazard]
    ax[1].barh(lab, t.L200 / 1e6, color=cl); ax[1].invert_yaxis()
    ax[1].set_xlabel("1-in-200 gross loss (EUR m)"); ax[1].set_title("1-in-200 (OEP for SST)", fontsize=10); ax[1].tick_params(axis="y", labelsize=8)
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    plt.tight_layout(); plt.savefig("outputs/figures/sst_losses.png", dpi=120)
    print(tab[tab.basis != "AEP"][["hazard", "basis", "AAL", "L100", "L200", "L200_pct_TIV", "TVaR99_5"]].assign(
        AAL=lambda d: (d.AAL / 1e6).round(2), L100=lambda d: (d.L100 / 1e6).round(1), L200=lambda d: (d.L200 / 1e6).round(1),
        TVaR99_5=lambda d: (d.TVaR99_5 / 1e6).round(1), L200_pct_TIV=lambda d: d.L200_pct_TIV.round(2)).to_string())
    print(f"done {time.time() - t0:.0f}s")
