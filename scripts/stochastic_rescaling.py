"""
Stochastic ratio rescaling for Istanbul (v0.9, steps 1 and 2)

Follows Wright & Holman (2019, J. Hydrol. Eng., doi:10.1061/(ASCE)HE.1943-5584.0001781) and
Yu, Wright & Li (2020, Earth's Future, doi:10.1029/2020EF001613).

Step 1 - gauge correction of CERRA-Land, magnitude dependent.
  For each side of the Bosphorus, the dam-gauge and CERRA-Land annual maxima (2011-2023) are
  sorted and divided rank by rank: R_k = gauge_k / CERRA_k. Wright & Holman assume R does not
  depend on magnitude; here log R is regressed on the standard-normal score of the rank, so that a
  slope b > 0 means CERRA misses the largest events more. A year-block bootstrap gives the
  uncertainty of b.

Step 2 - a learned field of the lognormal parameters of annual-maximum daily rain.
  For every CERRA-Land cell (0.05 deg, 1985-2025): mu = mean(log annual max), sigma = sd(log annual
  max). Gradient boosting learns mu and sigma from physical predictors only (distances to the Black
  Sea and the Marmara Sea, terrain height), with spatial block cross-validation. The correlation of
  log annual maxima between cells is fitted as rho(d) = exp(-d / L). With these, the rescaling
  ratio for a storm moved from cell i to cell j is lognormal (Wright & Holman 2019, eq. 3):
      log R ~ N( mu_j - mu_i ,  sigma_i^2 + sigma_j^2 - 2 rho(d_ij) sigma_i sigma_j )
  L is also the quantity that the hazard module's corr_length_km (40 km) represents: the
  between-year dependence of annual maxima, which the earlier within-storm correlation was not.

Inputs: outputs/tables/cerra_land_vs_dams.csv, data/hazard/cerra_land_annual_max.csv,
        data/external/output_hh.tif (Copernicus DEM)
Outputs: outputs/tables/stochastic_rescaling.json, stochastic_rescaling_cells.csv,
         outputs/figures/stochastic_rescaling.png
"""
import json, os, warnings
import numpy as np, pandas as pd, rasterio
from scipy import ndimage, stats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.inspection import permutation_importance
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.makedirs("outputs/figures", exist_ok=True)
rng = np.random.default_rng(2026)
KM = 111.2
out = {}

# ------------------------------------------------------------------ step 1
d = pd.read_csv("outputs/tables/cerra_land_vs_dams.csv").dropna()
s1 = {}
fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
for side, col in [("Europe", "#2f78d6"), ("Asia", "#e0712b")]:
    g = d[d.side == side]

    def fit(gg):
        x, y = np.sort(gg.cerra_amax.values), np.sort(gg.gauge_amax.values)
        n = len(x); z = stats.norm.ppf((np.arange(1, n + 1) - 0.44) / (n + 0.12))   # Gringorten
        lr = np.log(y / x)
        b, a = np.polyfit(z, lr, 1)
        return a, b, z, lr, np.log(y / x).std(ddof=1)

    a, b, z, lr, sd = fit(g)
    years = g.year.unique()
    boot = []
    for _ in range(2000):                                 # resample whole years (all dams of a year together)
        yy = rng.choice(years, len(years), replace=True)
        gg = pd.concat([g[g.year == y_] for y_ in yy])
        boot.append(fit(gg)[1])
    lo, hi = np.percentile(boot, [5, 95])
    s1[side] = dict(n=int(len(g)), E_R=round(float(np.exp(lr.mean() + lr.var(ddof=1) / 2)), 3),
                    R_5_95=[round(float(np.exp(lr.mean() + q * lr.std(ddof=1))), 3) for q in (-1.645, 1.645)],
                    slope_logR_per_z=round(float(b), 3), slope_90ci=[round(float(lo), 3), round(float(hi), 3)],
                    p_slope_le_0=round(float(np.mean(np.array(boot) <= 0)), 3),
                    R_at_median=round(float(np.exp(a)), 3), R_at_z1645=round(float(np.exp(a + 1.645 * b)), 3))
    ax[0].plot(z, np.exp(lr), "o", color=col, ms=4, label=f"{side}")
    zz = np.linspace(z.min(), z.max(), 50)
    ax[0].plot(zz, np.exp(a + b * zz), "-", color=col)
ax[0].axhline(1, color="0.6", lw=0.8)
ax[0].set_xlabel("rank as standard-normal score (larger = more extreme)")
ax[0].set_ylabel("gauge / CERRA-Land (sorted annual maxima)")
ax[0].set_title("a) Gauge correction depends on magnitude", fontsize=10); ax[0].legend(frameon=False)
out["step1_gauge_ratio"] = s1

# ------------------------------------------------------------------ predictors (as in storm_transposition.py)
dem = rasterio.open("data/external/output_hh.tif")
K = 10
Z = dem.read(1)[::K, ::K].astype("float32")
W, N, res = dem.bounds.left, dem.bounds.top, dem.res[0] * K
LAT = (N - (np.arange(Z.shape[0]) + .5) * res)[:, None] * np.ones(Z.shape[1])[None, :]
sea = ~(Z > 0)
samp = (res * KM, res * KM * np.cos(np.radians(41.1)))
d_black = ndimage.distance_transform_edt(~(sea & (LAT > 41.20)), sampling=samp)
d_marm = ndimage.distance_transform_edt(~(sea & (LAT < 41.05)), sampling=samp)
Zs = ndimage.uniform_filter(np.where(sea, 0, Z), 17)
landf = ndimage.uniform_filter((~sea).astype(float), 17)


def sample(arr, lat, lon):
    i = ((N - lat) / res).astype(int); j = ((lon - W) / res).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < arr.shape[0]) & (j < arr.shape[1])
    v = np.full(len(lat), np.nan); v[ok] = arr[i[ok], j[ok]]
    return v


# ------------------------------------------------------------------ step 2: lognormal parameters per cell
c = pd.read_csv("data/hazard/cerra_land_annual_max.csv")
c = c[c.pmax_mm > 0]
g = c.groupby(["lat", "lon"]).pmax_mm.agg(mu=lambda v: np.log(v).mean(), sigma=lambda v: np.log(v).std(ddof=1),
                                          n="count").reset_index()
g = g[g.n >= 35]
for nm, arr in [("d_black_km", d_black), ("d_marm_km", d_marm), ("elev5km_m", Zs), ("land", landf)]:
    g[nm] = sample(arr, g.lat.values, g.lon.values)
g = g.dropna()
g = g[g.land >= 0.5].reset_index(drop=True)
FEAT = ["d_black_km", "d_marm_km", "elev5km_m"]
X = g[FEAT].values
res2 = {}
for blk in (0.25, 0.5):                                     # two block sizes: the larger is the stricter test
    groups = (np.floor((g.lat - 40.7) / blk) * 100 + np.floor((g.lon - 27.9) / blk)).astype(int).values
    nb = len(np.unique(groups)); cv = GroupKFold(n_splits=min(5, nb))
    for tgt in ("mu", "sigma"):
        y = g[tgt].values
        r2 = lambda p: 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        gbm = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=300, min_samples_leaf=10, random_state=0)
        res2[f"{tgt}_cv_r2_gbm_block{blk}"] = round(float(r2(cross_val_predict(gbm, X, y, cv=cv, groups=groups))), 3)
        res2[f"{tgt}_cv_r2_linear_block{blk}"] = round(float(r2(cross_val_predict(LinearRegression(), X, y, cv=cv, groups=groups))), 3)
models = {}
for tgt in ("mu", "sigma"):
    m = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=300, min_samples_leaf=10, random_state=0)
    m.fit(X, g[tgt].values); models[tgt] = m
    pi = permutation_importance(m, X, g[tgt].values, n_repeats=30, random_state=0)
    res2[f"{tgt}_importance"] = {f: round(float(v), 3) for f, v in zip(FEAT, pi.importances_mean)}
    g[tgt + "_ml"] = m.predict(X)
res2["cells"] = int(len(g)); res2["years"] = "1985-2025"
res2["median_annual_max_mm_range_ml"] = [round(float(np.exp(g.mu_ml.min())), 1), round(float(np.exp(g.mu_ml.max())), 1)]
res2["sigma_range_ml"] = [round(float(g.sigma_ml.min()), 3), round(float(g.sigma_ml.max()), 3)]

# between-year correlation of log annual maxima vs distance
piv = c.assign(lp=np.log(c.pmax_mm)).merge(g[["lat", "lon"]]).pivot_table(index="year", columns=["lat", "lon"], values="lp")
A = piv.values; A = (A - np.nanmean(A, 0)) / np.nanstd(A, 0)
cells = np.array(list(piv.columns))
ii, jj = np.triu_indices(len(cells), 1)
sel = rng.choice(len(ii), min(60000, len(ii)), replace=False); ii, jj = ii[sel], jj[sel]
dist = np.hypot((cells[ii, 0] - cells[jj, 0]) * KM, (cells[ii, 1] - cells[jj, 1]) * KM * np.cos(np.radians(41.1)))
rho = np.nanmean(A[:, ii] * A[:, jj], 0)
bins = np.arange(0, 110, 5); bc = (bins[:-1] + bins[1:]) / 2
rb = np.array([np.nanmean(rho[(dist >= a_) & (dist < b_)]) for a_, b_ in zip(bins[:-1], bins[1:])])
okb = np.isfinite(rb) & (bc > 2)
Ls = np.arange(5, 400, 1.0)
L_pure = float(Ls[np.argmin([np.nansum((rb[okb] - np.exp(-bc[okb] / L)) ** 2) for L in Ls])])
# with a nugget (rho(0+) < 1 because of sampling noise in 41 years): rho = c0 exp(-d/L)
best = min(((np.nansum((rb[okb] - c0 * np.exp(-bc[okb] / L)) ** 2), c0, L) for c0 in np.arange(0.5, 1.01, 0.02) for L in Ls))
res2["corr_length_L_km_exponential"] = L_pure
res2["corr_length_L_km_with_nugget"] = float(best[2]); res2["nugget_c0"] = round(float(best[1]), 2)
res2["hazard_corr_length_km_in_config"] = 40
out["step2_lognormal_field"] = res2
g.round(4).to_csv("outputs/tables/stochastic_rescaling_cells.csv", index=False)

# example: storms moved from the wettest to the driest land cell. Following Wright & Holman (2019, eq. 5)
# the ratio comes from SORTED annual maxima (rank k at one cell over rank k at the other), not from
# same-year pairs: same-year pairs would add the year-to-year noise of two weakly correlated cells.
iw, idr = g.mu_ml.idxmax(), g.mu_ml.idxmin()
dij = np.hypot((g.lat[iw] - g.lat[idr]) * KM, (g.lon[iw] - g.lon[idr]) * KM * np.cos(np.radians(41.1)))
xw = np.sort(c[(c.lat == g.lat[iw]) & (c.lon == g.lon[iw])].pmax_mm.values)
xd = np.sort(c[(c.lat == g.lat[idr]) & (c.lon == g.lon[idr])].pmax_mm.values)
n_ = min(len(xw), len(xd)); lr_ = np.log(xd[-n_:] / xw[-n_:])
out["example_wettest_to_driest"] = dict(
    from_=[float(g.lat[iw]), float(g.lon[iw])], to=[float(g.lat[idr]), float(g.lon[idr])], distance_km=round(float(dij), 1),
    ratio_ml_median=round(float(np.exp(g.mu_ml[idr] - g.mu_ml[iw])), 3),
    sorted_ratio_E_R=round(float(np.exp(lr_.mean() + lr_.var(ddof=1) / 2)), 3),
    sorted_ratio_5_95=[round(float(np.exp(lr_.mean() + q * lr_.std(ddof=1))), 3) for q in (-1.645, 1.645)])
json.dump(out, open("outputs/tables/stochastic_rescaling.json", "w"), indent=2)

# ------------------------------------------------------------------ figure
sc = ax[1].scatter(g.lon, g.lat, c=np.exp(g.mu_ml), s=28, marker="s", cmap="Blues")
plt.colorbar(sc, ax=ax[1], label="median annual max (mm/day), ML")
ax[1].set_title(f"b) Learned lognormal median (block-CV R² {res2['mu_cv_r2_gbm_block0.5']:.2f})", fontsize=10)
ax[1].set_aspect(1 / np.cos(np.radians(41.1)))
ax[2].plot(dist[::10], rho[::10], ".", color="0.8", ms=2)
ax[2].plot(bc, rb, "ko-", ms=4, label="binned mean")
dd = np.linspace(0, 105, 100)
ax[2].plot(dd, best[1] * np.exp(-dd / best[2]), "r-", label=f"fit: {best[1]:.2f}·exp(-d/{best[2]:.0f} km)")
ax[2].plot(dd, np.exp(-dd / 40), "b--", label="hazard model: exp(-d/40 km)")
ax[2].set_xlabel("distance between cells (km)"); ax[2].set_ylabel("correlation of log annual maxima (between years)")
ax[2].set_title("c) Spatial dependence of annual maxima, CERRA-Land 1985–2025", fontsize=10)
ax[2].legend(frameon=False, fontsize=8); ax[2].set_ylim(-0.3, 1.05)
for a_ in ax:
    a_.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig("outputs/figures/stochastic_rescaling.png", dpi=140)
print(json.dumps(out, indent=1))
