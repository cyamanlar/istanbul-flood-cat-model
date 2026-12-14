"""
Stochastic storm transposition (SST) rainfall frequency at the seven dam gauges (v0.9, step 5)

For each dam (single CERRA-Land cell, 24 h rain):
  1. transposition domain: SLAM "shape" domain of a 5x5 block centred on the dam (homogeneous up
     to a scale factor; scripts/slam_istanbul.py, FitzGerald et al. 2026);
  2. storm catalogue: the 10 n largest non-overlapping storms (3x3-cell window mean) whose centre
     lies in that domain (lambda = 10 per year; Wright et al. 2017);
  3. synthetic years: k ~ Poisson(lambda) storms drawn from the catalogue, each moved so that its
     centre falls on a random domain position (uniform transposition);
  4. rescaling: transposed rain x mu-ratio exp(mu_target - mu_source), where mu = 41-year mean of
     log annual-maximum daily rain of each cell (lightly smoothed): the index-ratio rescaling of
     Zhou et al. (2019) / Wright & Holman (2019) at the 2-year (median) level; ratio capped at
     0.5-2 (Zhou et al. warn against anomalously large factors);
  5. gauge correction at the target, magnitude dependent: x * exp(a + b z), z = standardised log
     rain at the target, a and b per side from scripts/stochastic_rescaling.py;
  6. 20 realisations x 1,000 synthetic years; return levels 2-500 years (median and 5-95 % range).
Checks: SST without gauge correction against the cell's own 41 CERRA annual maxima; SST with
gauge correction against the dam's 2011-2023 annual maxima.

Inputs: data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc, data/hazard/cerra_land_annual_max_wide.csv,
        outputs/tables/stochastic_rescaling.json, outputs/tables/cerra_land_vs_dams.csv
Outputs: outputs/tables/sst_frequency.csv, sst_frequency.json, outputs/figures/sst_frequency.png
"""
import importlib.util, json, os, sys, warnings
import numpy as np, pandas as pd
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("slam", os.path.join(HERE, "slam_istanbul.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)     # loads data, runs the two regional tests
os.chdir(os.path.dirname(HERE))
rng = np.random.default_rng(7)
P, lat, lon, years = S.P, S.lat, S.lon, S.years
ny, nx = P.shape[1:]
n_years = len(years); LAM = 10; R, Y = 20, 1000
T = np.array([1.25, 1.5, 2, 5, 10, 25, 50, 100, 200, 500])

# index field: mean (and sd) of log annual maxima per cell, 1985-2025
am = pd.read_csv("data/hazard/cerra_land_annual_max_wide.csv"); am = am[am.pmax_mm > 0]
st = am.assign(l=np.log(am.pmax_mm)).groupby(["lat", "lon"]).l.agg(["mean", "std"]).reset_index()
MU = np.full((ny, nx), np.nan); SD = np.full((ny, nx), np.nan)
ii = np.abs(lat[None, :] - st.lat.values[:, None]).argmin(1); jj = np.abs(lon[None, :] - st.lon.values[:, None]).argmin(1)
MU[ii, jj] = st["mean"].values; SD[ii, jj] = st["std"].values
MU = ndimage.gaussian_filter(np.nan_to_num(MU, nan=np.nanmean(MU)), 1)
SD = np.nan_to_num(SD, nan=np.nanmean(SD))

gc = json.load(open("outputs/tables/stochastic_rescaling.json"))["step1_gauge_ratio"]
GA = {s: (np.log(v["R_at_median"]), v["slope_logR_per_z"]) for s, v in gc.items()}
DAMS = {"Ömerli": (41.04, 29.35, "Asia"), "Darlik": (41.09, 29.58, "Asia"), "Elmali": (41.08, 29.10, "Asia"),
        "Terkos": (41.33, 28.60, "Europe"), "B.çekmece": (41.05, 28.55, "Europe"), "Sazlidere": (41.13, 28.69, "Europe"),
        "Alibey": (41.10, 28.92, "Europe")}
gauge = pd.read_csv("outputs/tables/cerra_land_vs_dams.csv")
gev = pd.read_csv("outputs/tables/hazard_gev_return_levels.csv")          # current hazard model (ERA5 GEV, zonal factors)

MIN_POS = 100          # minimum domain: 100 block positions (~3,000 km2 of storm centres)
Z_MAX = 1.72           # largest Gringorten normal score in a 13-year gauge record: no extrapolation of the gauge slope beyond it
SIDE_DOM = {"Europe": "European side (41.10N 28.75E)|shape", "Asia": "Asian side (41.05N 29.30E)|shape"}
M3 = ndimage.uniform_filter(P, size=(1, 3, 3), mode="constant")
yrs_of_day = S.yrs
rows, summ = [], {}
fig, axs = plt.subplots(2, 4, figsize=(20, 8.5)); axs = axs.ravel()
for n, (dam, (la, lo, side)) in enumerate(DAMS.items()):
    it, jt = int(np.abs(lat - la).argmin()), int(np.abs(lon - lo).argmin())
    dom = S.slam(it, jt, [1, 2, 3])
    own_dom = int(dom.sum())
    if own_dom < MIN_POS:                                                   # too small a domain: use the side's regional shape domain
        dom = dom | S.doms[SIDE_DOM[side]]
    pos = np.argwhere(dom)
    # catalogue: largest storms centred in the domain, non-overlapping within +-1 day
    sub = M3[:, pos[:, 0], pos[:, 1]]
    score, cidx = sub.max(1), sub.argmax(1)
    order = np.argsort(-score); taken = np.zeros(len(score), bool); keep = []
    for t in order:
        if taken[max(t - 1, 0):t + 2].any():
            continue
        keep.append(t); taken[t] = True
        if len(keep) == LAM * n_years:
            break
    keep = np.array(keep); cen = pos[cidx[keep]]
    # synthetic years
    k = rng.poisson(LAM, (R, Y)); kmax = k.max()
    s_idx = rng.integers(0, len(keep), (R, Y, kmax))
    new = pos[rng.integers(0, len(pos), (R, Y, kmax))]
    src_i = it - (new[..., 0] - cen[s_idx, 0]); src_j = jt - (new[..., 1] - cen[s_idx, 1])
    inside = (src_i >= 0) & (src_i < ny) & (src_j >= 0) & (src_j < nx)
    si, sj = np.clip(src_i, 0, ny - 1), np.clip(src_j, 0, nx - 1)
    x = P[keep[s_idx], si, sj] * np.clip(np.exp(MU[it, jt] - MU[si, sj]), 0.5, 2.0)
    x[~inside] = 0; x[np.arange(kmax)[None, None, :] >= k[..., None]] = 0
    amx = x.max(-1)                                                         # (R, Y) synthetic annual maxima, CERRA space
    a, b = GA[side]
    z = np.clip((np.log(np.maximum(amx, 0.1)) - MU[it, jt]) / SD[it, jt], -Z_MAX, Z_MAX)
    amx_g = amx * np.exp(a + b * z)                                         # gauge-corrected, slope held within the observed range
    amx_f = amx * np.exp(a)                                                 # fixed factor (lower bound of the correction)
    q = lambda arr: np.quantile(arr, 1 - 1 / T, axis=1)                    # (len(T), R)
    raw, cor, fix = q(amx), q(amx_g), q(amx_f)
    own = np.array([P[yrs_of_day == y, it, jt].max() for y in years])
    gobs = gauge[gauge.dam == dam].gauge_amax.dropna().values
    for i_, Ti in enumerate(T):
        rows.append(dict(dam=dam, side=side, T=float(Ti), sst_cerra_mm=round(float(np.median(raw[i_])), 1),
                         sst_gauge_corr_mm=round(float(np.median(cor[i_])), 1),
                         sst_fixed_factor_mm=round(float(np.median(fix[i_])), 1),
                         sst_gauge_corr_p5=round(float(np.percentile(cor[i_], 5)), 1),
                         sst_gauge_corr_p95=round(float(np.percentile(cor[i_], 95)), 1)))
    # check against the cell's own CERRA record and the gauge record (empirical Weibull positions)
    def emp(v):
        v = np.sort(v)[::-1]; return v, (len(v) + 1) / np.arange(1, len(v) + 1)
    ov, oT = emp(own); gv, gT = emp(gobs)
    sst_at = lambda Tq, arr: np.interp(np.log(Tq), np.log(T), np.median(arr, 1))
    summ[dam] = dict(side=side, own_domain_positions=own_dom, domain_positions=int(len(pos)),
                     sst100_fixed_mm=round(float(np.median(fix[T == 100])), 1), catalogue_storms=int(len(keep)),
                     catalogue_min_mm=round(float(score[keep].min()), 1),
                     cerra_own_vs_sst_ratio_T2_T20=round(float(np.median(ov[(oT >= 2) & (oT <= 20)] / sst_at(oT[(oT >= 2) & (oT <= 20)], raw))), 3),
                     gauge_vs_sst_corr_ratio=round(float(np.median(gv[gT >= 1.25] / sst_at(gT[gT >= 1.25], cor))), 3),
                     gauge_over_cerra_median_this_dam=round(float(np.median(gobs) / np.median(own[-13:])), 2),
                     current_model_RL100_mm=round(float(gev.iloc[((gev.lat - la) ** 2 + (gev.lon - lo) ** 2).idxmin()].RL100_mm), 1),
                     gauge_record_max_mm=round(float(gobs.max()), 1), gauge_record_years=int(len(gobs)),
                     sst100_corr_mm=round(float(np.median(cor[T == 100])), 1), sst100_raw_mm=round(float(np.median(raw[T == 100])), 1))
    ax = axs[n]
    ax.fill_between(T, np.median(fix, 1), np.median(cor, 1), color="#e0712b", alpha=.12, lw=0)
    ax.plot(T, np.median(fix, 1), ":", color="#e0712b", label="SST + fixed gauge factor")
    ax.fill_between(T, np.percentile(cor, 5, 1), np.percentile(cor, 95, 1), color="#e0712b", alpha=.25)
    ax.plot(T, np.median(cor, 1), "-", color="#e0712b", label="SST + gauge correction")
    ax.fill_between(T, np.percentile(raw, 5, 1), np.percentile(raw, 95, 1), color="#2f78d6", alpha=.2)
    ax.plot(T, np.median(raw, 1), "-", color="#2f78d6", label="SST, CERRA-Land")
    ax.plot(oT, ov, "o", mfc="none", color="#2f78d6", ms=4, label="CERRA cell 1985–2025")
    ax.plot(gT, gv, "ks", ms=5, label="dam gauge 2011–2023")
    g_ = gev.iloc[((gev.lat - la) ** 2 + (gev.lon - lo) ** 2).idxmin()]
    ax.plot([10, 25, 50, 100, 200, 500], g_[["RL10_mm", "RL25_mm", "RL50_mm", "RL100_mm", "RL200_mm", "RL500_mm"]].values, "--", color="0.4", label="current model (ERA5 GEV x factor)")
    ax.set_xscale("log"); ax.set_xticks([2, 5, 10, 25, 50, 100, 200, 500]); ax.set_xticklabels([2, 5, 10, 25, 50, 100, 200, 500])
    ax.set_title(f"{dam} ({side}); domain {len(pos)} positions", fontsize=10)
    ax.set_xlabel("return period (years)"); ax.set_ylabel("24 h rain (mm)")
    ax.spines[["top", "right"]].set_visible(False)
    if n == 0:
        ax.legend(frameon=False, fontsize=8)
axs[-1].axis("off")
plt.tight_layout(); plt.savefig("outputs/figures/sst_frequency.png", dpi=120)
pd.DataFrame(rows).to_csv("outputs/tables/sst_frequency.csv", index=False)
json.dump(dict(lam=LAM, realisations=R, years_per_realisation=Y, dams=summ), open("outputs/tables/sst_frequency.json", "w"), indent=2)
print(json.dumps(summ, indent=1, ensure_ascii=False))
