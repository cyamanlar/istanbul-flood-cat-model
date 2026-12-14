"""
Stochastic storm transposition of WRF storm footprints over Istanbul (v0.9, step 2)

Idea (following review advice): the atmosphere does not tell us where over the city a
convective storm will sit, so storm location is treated as a random variable. WRF is used
for what it gets right - storm intensity, size and shape - not for location.

Three parts:
  A. Heterogeneity map (machine learning). A gradient-boosting model learns the CERRA-Land
     climatology (median annual-maximum daily rain, 0.05 deg, 1985-2025) from physical
     predictors only: distance to the Black Sea, distance to the Marmara Sea and terrain
     height. Spatial block cross-validation; permutation importance says which predictor
     matters. The model then gives the climatology on the 1 km WRF grid.
  B. Footprint library. For each of 13 WRF runs (six storms; 2009 has eight members) the
     wettest 24 h window is cut out as a 61 x 61 km footprint around its peak.
  C. Transposition. 20,000 synthetic storms: draw a storm (members share the weight of
     their storm), rotate it by up to +-30 degrees and stretch it by 0.8-1.25 (augmentation),
     place its peak at a random point (land or near-shore sea), and rescale it by the ratio of the climatology
     at the new and the original peak (RainyDay-style heterogeneity correction).
     Outputs the chance that each 1 km land point gets more than 100 mm in a storm, compared
     with where the WRF hindcasts actually put the rain, and the footprint decay length that
     the hazard module's spatial correlation (corr_length_km) can be checked against.

Inputs: data/hazard/cerra_land_annual_max.csv, data/external/output_hh.tif (Copernicus DEM),
        wrf/cases/*/wrf/rain10min_d03_*.nc
Outputs: outputs/tables/storm_transposition.json, storm_footprints.csv,
         outputs/hazard/storm_footprints.npz, outputs/figures/storm_transposition.png
"""
import glob, json, os, warnings
import numpy as np, pandas as pd, xarray as xr, rasterio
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
for d_ in ("outputs/figures", "outputs/hazard"):
    os.makedirs(d_, exist_ok=True)
rng = np.random.default_rng(2026)
KM_LAT = 111.2

# ---------------- terrain and coasts ----------------
dem = rasterio.open("data/external/output_hh.tif")
K = 10                                                   # ~0.3 km working resolution
Z = dem.read(1)[::K, ::K].astype("float32")
W, N, res = dem.bounds.left, dem.bounds.top, dem.res[0] * K
zlat = N - (np.arange(Z.shape[0]) + .5) * res
zlon = W + (np.arange(Z.shape[1]) + .5) * res
LAT, LON = np.meshgrid(zlat, zlon, indexing="ij")
sea = ~(Z > 0)
black = sea & (LAT > 41.20)                              # Bosphorus (41.05-41.20N) belongs to neither
marm = sea & (LAT < 41.05)
samp = (res * KM_LAT, res * KM_LAT * np.cos(np.radians(41.1)))
d_black = ndimage.distance_transform_edt(~black, sampling=samp)
d_marm = ndimage.distance_transform_edt(~marm, sampling=samp)
Zf = np.where(sea, np.nan, Z)


def sample(arr, lat, lon, smooth=0):
    i = np.clip(((N - lat) / res).astype(int), 0, arr.shape[0] - 1)
    j = np.clip(((lon - W) / res).astype(int), 0, arr.shape[1] - 1)
    inside = (lat > N - arr.shape[0] * res) & (lat < N) & (lon > W) & (lon < W + arr.shape[1] * res)
    if smooth:
        arr = ndimage.uniform_filter(np.nan_to_num(arr), smooth)
    return np.where(inside, arr[i, j], np.nan)


def features(lat, lon):
    return np.column_stack([sample(d_black, lat, lon), sample(d_marm, lat, lon),
                            sample(np.nan_to_num(Zf), lat, lon, smooth=17)])   # ~5 km mean height


FEAT = ["distance to Black Sea (km)", "distance to Marmara Sea (km)", "terrain height, 5 km mean (m)"]

# ---------------- A. heterogeneity map (ML) ----------------
c = pd.read_csv("data/hazard/cerra_land_annual_max.csv")
g = c.groupby(["lat", "lon"]).pmax_mm.median().rename("amax").reset_index()
g["land"] = sample((~sea).astype(float), g.lat.values, g.lon.values, smooth=17)
g = g[(g.land >= 0.5)].copy()
X = features(g.lat.values, g.lon.values)
ok = np.isfinite(X).all(1)
g, X = g[ok], X[ok]
y = g.amax.values
groups = (np.floor((g.lat - 40.75) / 0.25) * 10 + np.floor((g.lon - 27.9) / 0.25)).astype(int).values
cv = GroupKFold(n_splits=5)
gbm = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=300,
                                    min_samples_leaf=10, random_state=0)
r2 = lambda p: 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()
cv_gbm = r2(cross_val_predict(gbm, X, y, cv=cv, groups=groups))
cv_lin = r2(cross_val_predict(LinearRegression(), X, y, cv=cv, groups=groups))
cv_elev = r2(cross_val_predict(LinearRegression(), X[:, [2]], y, cv=cv, groups=groups))
gbm.fit(X, y)
pi = permutation_importance(gbm, X, y, n_repeats=30, random_state=0)
imp = {f: round(float(m), 3) for f, m in zip(FEAT, pi.importances_mean)}

# ---------------- B. footprint library from WRF ----------------
H, KW = 30, 144                                          # half-window (km); 24 h of 10-min steps
lib, meta = [], []
ref = None
for f in sorted(glob.glob("wrf/cases/*/wrf/rain10min_d03_*.nc")):
    run = os.path.basename(f)[len("rain10min_d03_"):-3]
    if run.endswith("_cerra"):
        continue
    d = xr.open_dataset(f)
    acc = (d.RAINC + d.RAINNC).values
    if ref is None:
        wl, wo = d.XLAT.isel(Time=0).values, d.XLONG.isel(Time=0).values
        wland = sample((~sea).astype(float), wl.ravel(), wo.ravel()).reshape(wl.shape) > 0.5
        ref = True
    nt = acc.shape[0]
    r24 = acc[KW:] - acc[:-KW] if nt > KW else acc[-1:] - acc[:1]
    inner = r24[:, H:-H, H:-H]                           # peak at least 30 km inside the 1 km domain
    t = int(np.argmax(inner.reshape(len(inner), -1).max(1)))
    F = r24[t]
    iy, ix = np.unravel_index(np.argmax(inner[t]), inner[t].shape)
    iy, ix = iy + H, ix + H
    # field correlation function: Pearson correlation of the 24 h field between point pairs
    ny, nx = F.shape
    a = np.column_stack([rng.integers(0, ny, 40000), rng.integers(0, nx, 40000)])
    b = np.column_stack([rng.integers(0, ny, 40000), rng.integers(0, nx, 40000)])
    dd = np.hypot(*(a - b).T)
    va, vb = F[a[:, 0], a[:, 1]], F[b[:, 0], b[:, 1]]
    corr = []
    for k in range(2, 62, 4):
        sel = (dd >= k - 2) & (dd < k + 2)
        corr.append(float(np.corrcoef(va[sel], vb[sel])[0, 1]))
    win = np.full((2 * H + 1, 2 * H + 1), np.nan, "float32")
    y0, x0 = iy - H, ix - H
    ys, xs = slice(max(y0, 0), min(iy + H + 1, F.shape[0])), slice(max(x0, 0), min(ix + H + 1, F.shape[1]))
    win[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0] = F[ys, xs]
    storm = run.split("_")[0].replace("ist2009r", "ist2009")
    pk = float(F[iy, ix])
    m = win >= 0.5 * pk
    yy, xx = np.nonzero(m)
    cov = np.cov(np.vstack([xx, yy])) if m.sum() > 2 else np.eye(2)
    ev = np.sort(np.linalg.eigvalsh(cov))
    rr = np.hypot(*np.meshgrid(np.arange(-H, H + 1), np.arange(-H, H + 1)))
    prof = [np.nanmean(win[(rr >= k - .5) & (rr < k + .5)]) / pk for k in range(H + 1)]
    lib.append(win)
    meta.append(dict(run=run, storm=storm, peak_lat=round(float(wl[iy, ix]), 3), peak_lon=round(float(wo[iy, ix]), 3),
                     peak_24h_mm=round(pk, 1), area_gt50_km2=int((win > 50).sum()), area_gt100_km2=int((win > 100).sum()),
                     radius_half_peak_km=round(float(np.sqrt(m.sum() / np.pi)), 1),
                     aspect=round(float(np.sqrt(ev[1] / max(ev[0], 1e-6))), 2),
                     profile=[round(float(v), 3) for v in prof], corr=corr))
lib = np.array(lib)
fm = pd.DataFrame(meta)
# climatology at each storm's original peak: ML where the predictors exist (land inside the DEM),
# otherwise the nearest CERRA-Land cell (peaks over the sea or east of the DEM)
fo = features(fm.peak_lat.values, fm.peak_lon.values)
on_land = sample((~sea).astype(float), fm.peak_lat.values, fm.peak_lon.values) > 0.5
allc = c.groupby(["lat", "lon"]).pmax_mm.median().reset_index()
nearest = [allc.pmax_mm.values[np.argmin(np.hypot(allc.lat - la, (allc.lon - lo) * 0.75))] for la, lo in zip(fm.peak_lat, fm.peak_lon)]
fm["H_orig"] = np.where(np.isfinite(fo).all(1) & on_land, gbm.predict(np.nan_to_num(fo)), nearest)

# decay length: e-folding distance of the mean footprint profile, one value per storm
prof_storm = np.array([np.mean(np.array(fm[fm.storm == s].profile.tolist()), 0) for s in fm.storm.unique()])
dist = np.arange(H + 1)


def efold(p):
    below = np.nonzero(p < np.exp(-1))[0]
    return float(below[0]) if len(below) else np.nan


L_storm = {s: efold(p) for s, p in zip(fm.storm.unique(), prof_storm)}   # NaN: not reached within 30 km
CD = np.arange(2, 62, 4)
corr_storm = np.array([np.mean(np.array(fm[fm.storm == s]["corr"].tolist()), 0) for s in fm.storm.unique()])


def fit_L(cr):
    Ls = np.arange(2, 200, .5)
    return float(Ls[np.argmin([((cr - np.exp(-CD / L)) ** 2).sum() for L in Ls])])


Lc_storm = {s: fit_L(cr) for s, cr in zip(fm.storm.unique(), corr_storm)}
Lc_med = float(np.median(list(Lc_storm.values())))

# ---------------- C. transposition ----------------
pts = np.column_stack([wl[wland], wo[wland]])                  # 1 km land points of the target area
Hpts = gbm.predict(np.nan_to_num(features(pts[:, 0], pts[:, 1])))
# storm centres: every 1 km point (land or sea) within 30 km of the DEM box, so that coastal land is hit from
# all sides; a centre over the sea takes the climatology of the nearest land point
from scipy.spatial import cKDTree
box_ = (wl > 40.53) & (wl < 41.77) & (wo > 27.54) & (wo < 29.66)   # DEM box + 30 km
ctr = np.column_stack([wl[box_], wo[box_]])
_, nn = cKDTree(pts * [1, np.cos(np.radians(41.1))]).query(ctr * [1, np.cos(np.radians(41.1))])
Hctr = Hpts[nn]
storms = fm.storm.unique()
NEV = 40000
hit = np.zeros(len(pts)); rain_sum = np.zeros(len(pts))
ky = KM_LAT; kx = KM_LAT * np.cos(np.radians(41.1))
for e in range(NEV):
    s = storms[rng.integers(len(storms))]
    idx = rng.choice(np.nonzero(fm.storm.values == s)[0])
    th, st = np.radians(rng.uniform(-30, 30)), rng.uniform(0.8, 1.25)
    cpt = rng.integers(len(ctr))
    scale = Hctr[cpt] / fm.H_orig.iloc[idx]
    dy = (pts[:, 0] - ctr[cpt, 0]) * ky
    dx = (pts[:, 1] - ctr[cpt, 1]) * kx
    near = (np.abs(dy) < H) & (np.abs(dx) < H)
    u = (np.cos(th) * dx[near] + np.sin(th) * dy[near]) / st
    v = (-np.sin(th) * dx[near] + np.cos(th) * dy[near]) / st
    val = ndimage.map_coordinates(lib[idx], [H - v, H + u], order=1, cval=np.nan) * scale
    val = np.nan_to_num(val)
    hit[near] += val > 100
    rain_sum[near] += val
p_hit = hit / NEV
hind_pts = np.zeros(len(pts))                              # where the hindcasts actually put >100 mm
for f in sorted(glob.glob("wrf/cases/*/wrf/rain10min_d03_*.nc")):
    run = os.path.basename(f)[len("rain10min_d03_"):-3]
    if run not in set(fm.run):
        continue
    w_ = 1 / (fm.storm == fm.set_index("run").loc[run, "storm"]).sum() / len(storms)   # each storm weighs the same
    a = xr.open_dataset(f)
    acc = (a.RAINC + a.RAINNC).values
    r24 = (acc[KW:] - acc[:-KW]).max(0) if acc.shape[0] > KW else acc[-1] - acc[0]
    hind_pts += w_ * (r24[wland] > 100)

# spread of the two maps across land points (coefficient of variation): smaller = more even
cv_t = float(p_hit.std() / p_hit.mean())
cv_h = float(hind_pts.std() / max(hind_pts.mean(), 1e-9))
out = dict(
    heterogeneity_model="HistGradientBoostingRegressor on CERRA-Land median annual max, physical predictors only",
    cerra_cells=int(len(y)), cv="5-fold spatial block (0.25 deg) GroupKFold",
    cv_r2_gbm=round(float(cv_gbm), 3), cv_r2_linear=round(float(cv_lin), 3), cv_r2_terrain_only=round(float(cv_elev), 3),
    permutation_importance=imp,
    climatology_on_land_mm={"min": round(float(Hpts.min()), 1), "median": round(float(np.median(Hpts)), 1), "max": round(float(Hpts.max()), 1)},
    footprints=int(len(lib)), storms=list(map(str, storms)),
    core_efolding_km_by_storm={k: (v if np.isfinite(v) else ">30") for k, v in L_storm.items()},
    field_corr_length_km_by_storm=Lc_storm, field_corr_length_km_median=Lc_med,
    hazard_corr_length_km_in_config=40,
    synthetic_storms=NEV, augmentation="rotation +-30 deg, stretch 0.8-1.25",
    land_points_1km=int(len(pts)),
    p_gt100mm_per_storm={"mean": round(float(p_hit.mean()), 4), "p5": round(float(np.percentile(p_hit, 5)), 4),
                         "p95": round(float(np.percentile(p_hit, 95)), 4)},
    spread_cv_transposed=round(cv_t, 2), spread_cv_hindcast=round(cv_h, 2),
    hindcast_land_share_never_gt100=round(float((hind_pts == 0).mean()), 3))
json.dump(out, open("outputs/tables/storm_transposition.json", "w"), indent=2)
fm.drop(columns=["profile", "corr"]).to_csv("outputs/tables/storm_footprints.csv", index=False)
np.savez_compressed("outputs/hazard/storm_footprints.npz", footprints=lib, runs=fm.run.values,
                    storms=fm.storm.values, h_orig=fm.H_orig.values)

# ---------------- figure ----------------
fig, ax = plt.subplots(1, 4, figsize=(19, 4.6))
Hg = np.full(wl.shape, np.nan); Hg[wland] = Hpts
im = ax[0].pcolormesh(wo, wl, Hg, cmap="Blues", shading="nearest"); plt.colorbar(im, ax=ax[0], label="mm/day")
ax[0].set_title(f"a) ML climatology of annual max\n(spatial-CV R² {cv_gbm:.2f}; terrain only {cv_elev:.2f})", fontsize=10)
for s in storms:
    ax[1].plot(CD, corr_storm[list(storms).index(s)], marker="o", ms=3, label=f"{s[3:]} (L = {Lc_storm[s]:.0f} km)")
ax[1].plot(CD, np.exp(-CD / 40), "k--", label="hazard model, 40 km")
ax[1].set_xlabel("distance between points (km)"); ax[1].set_ylabel("correlation of 24 h rain")
ax[1].set_title("b) WRF storms: spatial correlation of the 24 h field", fontsize=10); ax[1].legend(frameon=False, fontsize=8)
Hh = np.full(wl.shape, np.nan); Hh[wland] = hind_pts
im = ax[2].pcolormesh(wo, wl, Hh, cmap="Oranges", shading="nearest", vmin=0); plt.colorbar(im, ax=ax[2])
ax[2].set_title("c) WRF hindcasts: share of storms with >100 mm\n(where the model happened to put them)", fontsize=10)
Ht = np.full(wl.shape, np.nan); Ht[wland] = p_hit
im = ax[3].pcolormesh(wo, wl, Ht, cmap="Oranges", shading="nearest", vmin=0); plt.colorbar(im, ax=ax[3])
ax[3].set_title(f"d) Transposed: chance of >100 mm per storm\n({NEV:,} storms, location random)", fontsize=10)
for a_ in ax[[0, 2, 3]]:
    a_.set_xlim(27.9, 29.3); a_.set_ylim(40.8, 41.5); a_.set_aspect(1 / np.cos(np.radians(41.1)))
for a_ in ax:
    a_.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig("outputs/figures/storm_transposition.png", dpi=140)
print(json.dumps(out, indent=1)); print(fm.drop(columns=["profile", "corr"]).to_string(index=False))
