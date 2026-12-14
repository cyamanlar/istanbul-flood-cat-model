"""
SLAM homogeneity test for an Istanbul storm-transposition domain (v0.9, step 4)

Implements the Spatial L-moments of Annual Maxima test of FitzGerald et al. (2026, J. Hydrol.,
doi:10.1016/j.jhydrol.2026.135617) on CERRA-Land daily rain (0.05 deg, 1985-2025):
  1. target block: 5 x 5 cells (~25 x 25 km) over Istanbul; its 41 annual-maximum days of
     block-mean 24 h rain; their composite annual maximum (CAM) = mean of the 25 cell values over
     those days; the 4 L-moments of the 25 CAM values (L-mean, L-CV, L-skewness, L-kurtosis);
  2. 2,000 bootstrap resamples of the 41 events give the sampling distribution of each L-moment;
  3. the same block is moved to every land position of the wide domain; each position's CAM
     L-moments get two-sided empirical p-values against the target's distributions;
  4. Benjamini-Hochberg false discovery rate (q = 0.05), applied iteratively (FitzGerald et al.);
  5. the passing positions contiguous with the target form the domain.
Two variants:
  * full   : all 4 L-moments (domain for transposition WITHOUT rescaling);
  * shape  : L-CV, L-skewness, L-kurtosis only, i.e. homogeneous up to a scale factor (the
             index-flood idea); this is the domain for transposition WITH rescaling by the local
             climatology, which is what this model does.

Input : data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc
Output: outputs/hazard/slam_domains.npz, outputs/tables/slam_istanbul.json, outputs/figures/slam_istanbul.png
"""
import json, os, warnings
import numpy as np, xarray as xr, pandas as pd
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rng = np.random.default_rng(2026)
B, H, NB, Q = 5, 2, 2000, 0.05

ds = xr.open_dataset("data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc")
P = ds.tp.transpose("time", "lat", "lon").values.astype("float32")
lat, lon = ds.lat.values, ds.lon.values
yrs = pd.to_datetime(ds.time.values).year.values
land = np.isfinite(P[:60]).any(0)
P = np.nan_to_num(P)
ny, nx = land.shape
okpos = ndimage.uniform_filter(land.astype("float32"), B, mode="constant") > 0.999
okpos[:H, :] = okpos[-H:, :] = okpos[:, :H] = okpos[:, -H:] = False

# block means for every day and position, and each position's annual-maximum days
M = ndimage.uniform_filter(P, size=(1, B, B), mode="constant")
years = np.unique(yrs)
tev = np.stack([np.where(yrs == y)[0][np.argmax(M[yrs == y], 0)] for y in years])   # (n_years, ny, nx)
offs = [(di, dj) for di in range(-H, H + 1) for dj in range(-H, H + 1)]
I, J = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")


def lmom(x):
    """first four sample L-moments along the last axis: l1, L-CV, t3, t4"""
    x = np.sort(x, axis=-1); n = x.shape[-1]; i = np.arange(n)
    b0 = x.mean(-1)
    b1 = (x * (i / (n - 1))).mean(-1)
    b2 = (x * (i * (i - 1) / ((n - 1) * (n - 2)))).mean(-1)
    b3 = (x * (i * (i - 1) * (i - 2) / ((n - 1) * (n - 2) * (n - 3)))).mean(-1)
    l1, l2 = b0, 2 * b1 - b0
    l3, l4 = 6 * b2 - 6 * b1 + b0, 20 * b3 - 30 * b2 + 12 * b1 - b0
    return np.stack([l1, l2 / l1, l3 / l2, l4 / l2], -1)


# CAM for every position: mean over its annual-maximum days of the 25 cell values
vals = np.zeros((len(years), ny, nx, len(offs)), "float32")
for k, (di, dj) in enumerate(offs):
    ii, jj = np.clip(I + di, 0, ny - 1), np.clip(J + dj, 0, nx - 1)
    for y in range(len(years)):
        vals[y, :, :, k] = P[tev[y], ii, jj]
LM = lmom(vals.mean(0))                                   # (ny, nx, 4)


def bh_iterative(p):
    """FitzGerald et al. (2026): drop the smallest p-value and retest until BH rejects nothing"""
    keep = np.ones(len(p), bool)
    order = np.argsort(p)
    for r in range(len(p)):
        pk = np.sort(p[keep]); m = len(pk)
        if not np.any(pk <= np.arange(1, m + 1) / m * Q):
            break
        keep[order[r]] = False
    return keep


def slam(it, jt, moments):
    ev = vals[:, it, jt, :]                               # (n_years, 25)
    boot = lmom(ev[rng.integers(0, len(years), (NB, len(years)))].mean(1))   # (NB, 4)
    pos = np.argwhere(okpos)
    passing = np.ones(len(pos), bool)
    for m in moments:
        v = LM[pos[:, 0], pos[:, 1], m]
        pct = (boot[:, m][None, :] < v[:, None]).mean(1)
        p = 2 * np.minimum(pct, 1 - pct)
        p = np.maximum(p, 1 / NB)
        passing &= bh_iterative(p)
    grid = np.zeros((ny, nx), bool); grid[pos[passing, 0], pos[passing, 1]] = True
    lab, _ = ndimage.label(grid, structure=np.ones((3, 3)))
    dom = lab == lab[it, jt] if grid[it, jt] else np.zeros_like(grid)
    return dom


TARGETS = {"European side (41.10N 28.75E)": (41.10, 28.75), "Asian side (41.05N 29.30E)": (41.05, 29.30)}
res, doms = {}, {}
for name, (la, lo) in TARGETS.items():
    it, jt = int(np.abs(lat - la).argmin()), int(np.abs(lon - lo).argmin())
    for var, mom in (("full", [0, 1, 2, 3]), ("shape", [1, 2, 3])):
        d = slam(it, jt, mom); doms[f"{name}|{var}"] = d
        res[f"{name} | {var}"] = dict(positions=int(d.sum()), share_of_land_positions=round(float(d.sum() / okpos.sum()), 3),
                                      area_km2_of_centres=int(d.sum() * 5.5 ** 2),
                                      lat_range=[float(lat[d.any(1)].min()), float(lat[d.any(1)].max())] if d.any() else None,
                                      lon_range=[float(lon[d.any(0)].min()), float(lon[d.any(0)].max())] if d.any() else None)
res["land_positions_tested"] = int(okpos.sum()); res["block_cells"] = B * B; res["bootstrap"] = NB; res["fdr_q"] = Q
json.dump(res, open("outputs/tables/slam_istanbul.json", "w"), indent=2)
np.savez_compressed("outputs/hazard/slam_domains.npz", lat=lat, lon=lon, okpos=okpos,
                    **{k.replace(" ", "_").replace("(", "").replace(")", "").replace(".", "p").replace("|", "__"): v for k, v in doms.items()})

fig, ax = plt.subplots(2, 3, figsize=(18, 7))
LO, LA = np.meshgrid(lon, lat)
for r, (name, (la, lo)) in enumerate(TARGETS.items()):
    for c_, var in enumerate(("full", "shape")):
        a_ = ax[r, c_]
        z = np.where(okpos, 0.3, np.nan); z[doms[f"{name}|{var}"]] = 1
        a_.pcolormesh(LO, LA, np.where(land, z, np.nan), cmap="Greens", vmin=0, vmax=1, shading="nearest")
        a_.plot(lo, la, "r*", ms=12)
        a_.set_title(f"{name}: {var} ({int(doms[f'{name}|{var}'].sum())} positions)", fontsize=9)
        a_.set_aspect(1 / np.cos(np.radians(41.2)))
    im = ax[r, 2].pcolormesh(LO, LA, np.where(okpos, LM[..., 1], np.nan), cmap="viridis", shading="nearest")
    plt.colorbar(im, ax=ax[r, 2]); ax[r, 2].set_title("L-CV of the CAM (spatial variability in storms)", fontsize=9)
    ax[r, 2].set_aspect(1 / np.cos(np.radians(41.2)))
plt.suptitle("SLAM homogeneity test (FitzGerald et al. 2026) on CERRA-Land, 5x5-cell block, q = 0.05: dark green = homogeneous with the target", fontsize=10)
plt.tight_layout(); plt.savefig("outputs/figures/slam_istanbul.png", dpi=120)
print(json.dumps(res, indent=1))
