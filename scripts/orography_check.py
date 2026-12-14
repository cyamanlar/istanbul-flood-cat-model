"""
Does heavy rain over Istanbul depend on terrain? (v0.9, step 1)

Tests the point raised in review that spatial differences in flood risk are more likely
driven by surface properties and orographic effects than by the atmosphere itself.

Inputs (all in the repository):
  data/hazard/cerra_land_annual_max.csv   CERRA-Land annual-maximum daily rain, 0.05 deg, 1985-2025
  data/external/output_hh.tif             Copernicus DEM GLO-30 (from data/raw/rasters_COP30.tar.gz)
  wrf/cases/*/wrf/rain10min_d03_*.nc      1 km WRF rain of six independent storms
  outputs/tables/cerra_land_vs_dams.csv   annual maxima at the seven dam gauges, 2011-2023

Outputs:
  outputs/tables/orography_check.csv, orography_check.json
  outputs/figures/orography_check.png
"""
import json, os, warnings
import numpy as np, pandas as pd, xarray as xr, rasterio
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.makedirs("outputs/figures", exist_ok=True)

# ---------- terrain ----------
dem = rasterio.open("data/external/output_hh.tif")
Z = dem.read(1).astype("float32")
Z[Z <= 0] = np.nan                       # sea and coastal no-data
W, N, res = dem.bounds.left, dem.bounds.top, dem.res[0]


def box(lat, lon, half):
    """mean elevation and land share of a box centred on lat, lon (NaN outside the DEM)"""
    r0, r1 = int(round((N - (lat + half)) / res)), int(round((N - (lat - half)) / res))
    c0, c1 = int(round((lon - half - W) / res)), int(round((lon + half - W) / res))
    if r0 < 0 or c0 < 0 or r1 > Z.shape[0] or c1 > Z.shape[1] or r1 <= r0 or c1 <= c0:
        return np.nan, np.nan
    b = Z[r0:r1, c0:c1]
    return (float(np.nanmean(b)) if np.isfinite(b).any() else np.nan), float(np.isfinite(b).mean())


def side(lon):  # Bosphorus at about 29.0E
    return "Europe" if lon < 28.98 else ("Asia" if lon > 29.06 else "Bosphorus")


# ---------- 1. CERRA-Land climatology of annual maxima ----------
c = pd.read_csv("data/hazard/cerra_land_annual_max.csv")
g = c.groupby(["lat", "lon"]).pmax_mm.median().rename("median").reset_index()
g[["elev_m", "land"]] = [box(a, o, 0.025) for a, o in zip(g.lat, g.lon)]
g["side"] = g.lon.map(side)
cl = g[(g.land >= 0.5) & g.elev_m.notna()].copy()          # land cells inside the DEM
rho_e, p_e = stats.spearmanr(cl.elev_m, cl["median"])
X = np.column_stack([np.ones(len(cl)), cl.elev_m / 100, cl.lat - 41, cl.lon - 28.6])
beta, *_ = np.linalg.lstsq(X, cl["median"].values, rcond=None)
resid = cl["median"].values - X @ beta
se = np.sqrt(resid.var(ddof=4) * np.diag(np.linalg.inv(X.T @ X)))
r2 = 1 - resid.var() / cl["median"].var()
eu, asia = cl[cl.side == "Europe"]["median"], cl[cl.side == "Asia"]["median"]
mw = stats.mannwhitneyu(eu, asia)

# ---------- 2. WRF composite of six independent storms ----------
STORMS = ["ist2009", "ist2011", "ist2015", "ist2016", "ist2017", "ist2026"]
comp, rows = None, []
for s in STORMS:
    d = xr.open_dataset(f"wrf/cases/{s}/wrf/rain10min_d03_{s}.nc")
    r = d.RAINC + d.RAINNC
    tot = (r.isel(Time=-1) - r.isel(Time=0)).values
    if comp is None:
        la, lo = d.XLAT.isel(Time=0).values, d.XLONG.isel(Time=0).values
        ez = np.array([[box(a, o, 0.0045)[0] for a, o in zip(ra, ro)] for ra, ro in zip(la, lo)])
        land = np.isfinite(ez)
        comp = np.zeros_like(tot)
    q99 = np.nanpercentile(tot[land], 99)
    comp += tot / q99 / len(STORMS)                          # each storm scaled by its own 99th percentile
    core = land & (tot >= np.nanpercentile(tot[land], 95))
    rows.append(dict(storm=s, q99_mm=round(float(q99), 1),
                     rho_elev=round(float(stats.spearmanr(ez[land], tot[land])[0]), 3),
                     core_mean_elev_m=round(float(np.nanmean(ez[core]))),
                     land_mean_elev_m=round(float(np.nanmean(ez[land])))))
w = pd.DataFrame(rows)
rho_wc, p_wc = stats.spearmanr(ez[land], comp[land])
eb = pd.cut(ez[land], [0, 50, 100, 150, 200, 300, 600])
wbin = pd.Series(comp[land]).groupby(eb).median()

# ---------- 3. dam gauges ----------
dv = pd.read_csv("outputs/tables/cerra_land_vs_dams.csv")
DAMS = {"Ömerli": (41.04, 29.35), "Darlik": (41.09, 29.58), "Elmali": (41.08, 29.10),
        "Terkos": (41.33, 28.60), "B.çekmece": (41.05, 28.55), "Sazlidere": (41.13, 28.69),
        "Alibey": (41.10, 28.92)}
gd = dv.groupby(["dam", "side"]).agg(gauge=("gauge_amax", "median"), cerra=("cerra_amax", "median")).reset_index()
gd["elev_m"] = [box(*DAMS[n], 0.01)[0] for n in gd.dam]
gside = gd.groupby("side")[["gauge", "cerra"]].mean().round(1)

out = dict(
    cerra_cells_land=int(len(cl)), period="1985-2025",
    cerra_spearman_elev=round(float(rho_e), 3), cerra_spearman_elev_p=float(f"{p_e:.2g}"),
    cerra_regression_mm_per_100m=round(float(beta[1]), 2), cerra_regression_mm_per_100m_se=round(float(se[1]), 2),
    cerra_regression_mm_per_deg_lat=round(float(beta[2]), 1), cerra_regression_mm_per_deg_lon=round(float(beta[3]), 1),
    cerra_regression_r2=round(float(r2), 3),
    cerra_median_amax_Europe=round(float(eu.median()), 1), cerra_median_amax_Asia=round(float(asia.median()), 1),
    cerra_Europe_vs_Asia_p=float(f"{mw.pvalue:.2g}"),
    wrf_storms=STORMS, wrf_composite_spearman_elev=round(float(rho_wc), 3),
    wrf_composite_by_elev_bin={str(k): round(float(v), 3) for k, v in wbin.items()},
    gauge_median_amax_by_side=gside["gauge"].to_dict(), cerra_at_dams_by_side=gside["cerra"].to_dict())
json.dump(out, open("outputs/tables/orography_check.json", "w"), indent=2, ensure_ascii=False)
pd.concat([w.assign(kind="wrf_storm"), gd.assign(kind="dam")]).to_csv("outputs/tables/orography_check.csv", index=False)

# ---------- figure ----------
fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
p = g.pivot(index="lat", columns="lon", values="median")
im = ax[0].pcolormesh(p.columns, p.index, p.values, cmap="Blues", shading="nearest")
k = 20
ax[0].contour(W + (np.arange(0, Z.shape[1], k) + .5) * res, N - (np.arange(0, Z.shape[0], k) + .5) * res,
              np.nan_to_num(Z[::k, ::k]), levels=[100, 200, 300], colors="0.3", linewidths=0.6)
for n, (a, o) in DAMS.items():
    ax[0].plot(o, a, "k^", ms=5)
plt.colorbar(im, ax=ax[0], label="median annual max (mm/day)")
ax[0].set_title("a) CERRA-Land annual maximum, 1985–2025\ncontours: terrain 100/200/300 m; triangles: dam gauges", fontsize=10)
for s_, col in [("Europe", "#2f78d6"), ("Asia", "#e0712b")]:
    q = cl[cl.side == s_]
    ax[1].scatter(q.elev_m, q["median"], s=10, alpha=.6, c=col, label=s_)
ax[1].set_xlabel("mean cell elevation (m)"); ax[1].set_ylabel("median annual max (mm/day)")
ax[1].set_title(f"b) CERRA-Land vs terrain (Spearman {rho_e:.2f})", fontsize=10); ax[1].legend(frameon=False)
x = np.arange(len(wbin))
ax[2].bar(x, wbin.values, color="#6aa5ec")
ax[2].set_xticks(x); ax[2].set_xticklabels([f"{b.left}–{b.right}" for b in wbin.index], fontsize=8)
ax[2].set_xlabel("elevation band (m)"); ax[2].set_ylabel("storm rain / storm 99th percentile (median)")
ax[2].set_title(f"c) WRF 1 km, six storms pooled (Spearman {rho_wc:.2f})", fontsize=10)
for a_ in ax:
    a_.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig("outputs/figures/orography_check.png", dpi=150)
print(json.dumps(out, indent=1, ensure_ascii=False)); print(w.to_string(index=False)); print(gd.round(1).to_string(index=False))
