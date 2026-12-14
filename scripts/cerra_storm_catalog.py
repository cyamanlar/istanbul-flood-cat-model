"""
Storm catalogue from CERRA-Land daily rain for stochastic storm transposition (v0.9, step 3)

Design follows Wright et al. (2013, 2017), Zhou et al. (2019), Lawler et al. (2025) and
Dilshan et al. (2026):
  * catalogue size m = 10 n storms (n = years; lambda = m / n = 10 per year); m = 20 n is kept as
    a sensitivity variant (the RainyDay default);
  * storms are ranked by their AREA-AVERAGED 24 h rain in the wettest window of a district-sized
    area (3 x 3 cells, about 15 x 15 km), not by a single-cell peak, which is more prone to
    analysis errors (Lawler et al. 2025);
  * temporally non-overlapping: within +-1 day only the larger storm is kept (Wright et al. 2013);
  * the catalogue is built from UNCORRECTED CERRA-Land, so that every storm comes from one
    consistent dataset; the gauge correction (magnitude dependent, scripts/stochastic_rescaling.py)
    is applied after transposition, at the Istanbul target, where the dam gauges inform it.
Diagnostics: storm-centre density and mean rain per storm (as in RainyDay), season, annual counts
and their index of dispersion (Poisson check, Zhou et al. 2019).

Input : data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc (scripts/download_cerra_land.py --wide)
Output: outputs/hazard/cerra_storm_catalog.npz (fields), outputs/tables/cerra_storm_catalog.csv,
        outputs/tables/cerra_storm_catalog.json, outputs/figures/cerra_storm_catalog.png
"""
import json, os, warnings
import numpy as np, pandas as pd, xarray as xr
from scipy import ndimage, stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for d_ in ("outputs/figures", "outputs/hazard", "outputs/tables"):
    os.makedirs(d_, exist_ok=True)

W3 = 3                                   # window: 3 x 3 cells of 0.05 deg (~15 km)
ds = xr.open_dataset("data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc")
tp = ds.tp.transpose("time", "lat", "lon")
lat, lon, time = ds.lat.values, ds.lon.values, pd.to_datetime(ds.time.values)
n_years = len(np.unique(time.year))
land = np.isfinite(tp.isel(time=slice(0, 60)).values).any(0)         # CERRA-Land: NaN over the sea

# daily maximum of the 3x3-window mean (windows must be fully on land)
P = tp.values.astype("float32")
valid = ndimage.uniform_filter(land.astype("float32"), W3, mode="constant") > 0.999
score = np.empty(len(time), "float32"); where = np.empty((len(time), 2), int)
for t in range(len(time)):
    m = ndimage.uniform_filter(np.nan_to_num(P[t]), W3, mode="constant")
    m[~valid] = -1
    k = int(np.argmax(m)); score[t] = m.flat[k]; where[t] = np.unravel_index(k, m.shape)


def catalogue(m_storms):
    order = np.argsort(-score); taken = np.zeros(len(time), bool); keep = []
    for t in order:
        if taken[max(t - 1, 0):t + 2].any():        # within +-1 day of a larger storm
            continue
        keep.append(t); taken[t] = True
        if len(keep) == m_storms:
            break
    return np.array(sorted(keep))


out = {"years": f"{time.year.min()}-{time.year.max()}", "n_years": int(n_years),
       "grid": [int(len(lat)), int(len(lon))], "window_cells": W3}
cats = {}
for mult in (10, 20):
    idx = catalogue(mult * n_years); cats[mult] = idx
    yrs = pd.Series(time[idx].year).value_counts().reindex(np.unique(time.year), fill_value=0)
    out[f"m{mult}n"] = dict(m=int(len(idx)), lam=round(len(idx) / n_years, 2),
                            min_window_mm=round(float(score[idx].min()), 1),
                            median_window_mm=round(float(np.median(score[idx])), 1),
                            max_window_mm=round(float(score[idx].max()), 1),
                            index_of_dispersion=round(float(yrs.var() / yrs.mean()), 2),
                            share_jun_oct=round(float(np.isin(time[idx].month, [6, 7, 8, 9, 10]).mean()), 3))

# save the main catalogue (m = 10 n): full daily fields, centres, magnitudes
idx = cats[10]
fields = np.nan_to_num(P[idx]).astype("float32")
cat = pd.DataFrame({"date": time[idx].strftime("%Y-%m-%d"), "month": time[idx].month,
                    "window_mm": score[idx].round(1),
                    "centre_lat": lat[where[idx, 0]].round(3), "centre_lon": lon[where[idx, 1]].round(3),
                    "cell_max_mm": np.nanmax(P[idx].reshape(len(idx), -1), 1).round(1),
                    "area_gt50_km2": ((P[idx] > 50).sum((1, 2)) * 5.5 ** 2).round(0),
                    "in_m20n_only": False})
cat.to_csv("outputs/tables/cerra_storm_catalog.csv", index=False)
np.savez_compressed("outputs/hazard/cerra_storm_catalog.npz", fields=fields, lat=lat, lon=lon,
                    dates=cat.date.values, centre=where[idx], window_mm=score[idx], land=land)
cl = (cat.centre_lat.values, cat.centre_lon.values)

# largest storms and whether known Istanbul events are in the catalogue
out["top10"] = cat.sort_values("window_mm", ascending=False).head(10)[["date", "window_mm", "centre_lat", "centre_lon"]].to_dict("records")
for dte in ("2009-09-09", "2017-07-18", "2026-10-14", "2011-08-11", "2015-09-29", "2016-11-28"):
    hit = cat[(pd.to_datetime(cat.date) - pd.Timestamp(dte)).abs() <= pd.Timedelta(days=1)]
    out.setdefault("known_events", {})[dte] = (hit[["date", "window_mm", "centre_lat", "centre_lon"]].to_dict("records") or "not in catalogue")
json.dump(out, open("outputs/tables/cerra_storm_catalog.json", "w"), indent=2, default=str)

# ---------------- figure (RainyDay-style diagnostics)
fig, ax = plt.subplots(1, 4, figsize=(20, 4.4))
LO, LA = np.meshgrid(lon, lat)
dens = np.zeros(land.shape)
np.add.at(dens, (where[idx, 0], where[idx, 1]), 1)
dens = ndimage.gaussian_filter(dens, 3); dens[~land] = np.nan
im = ax[0].pcolormesh(LO, LA, dens / np.nansum(dens), cmap="Reds", shading="nearest"); plt.colorbar(im, ax=ax[0])
ax[0].scatter(cl[1], cl[0], s=cat.window_mm / 8, c="k", alpha=.4)
ax[0].set_title(f"a) Storm centres ({len(idx)} storms) and smoothed density", fontsize=10)
mean_rain = fields.mean(0); mean_rain[~land] = np.nan
im = ax[1].pcolormesh(LO, LA, mean_rain, cmap="Blues", shading="nearest"); plt.colorbar(im, ax=ax[1], label="mm")
ax[1].set_title("b) Mean 24 h rain per catalogue storm", fontsize=10)
for a_ in ax[:2]:
    a_.plot([27.9, 29.3, 29.3, 27.9, 27.9], [40.8, 40.8, 41.5, 41.5, 40.8], "k--", lw=0.8)
    a_.set_aspect(1 / np.cos(np.radians(41.2)))
ax[2].bar(range(1, 13), cat.month.value_counts().reindex(range(1, 13), fill_value=0).values, color="#6aa5ec")
ax[2].set_xticks(range(1, 13)); ax[2].set_xlabel("month"); ax[2].set_title("c) Season of catalogue storms", fontsize=10)
yrs = pd.Series(time[idx].year).value_counts().sort_index()
ax[3].bar(yrs.index, yrs.values, color="0.6"); ax[3].axhline(out["m10n"]["lam"], color="r", lw=1)
ax[3].set_title(f"d) Storms per year (λ = {out['m10n']['lam']}, dispersion {out['m10n']['index_of_dispersion']})", fontsize=10)
for a_ in ax[2:]:
    a_.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig("outputs/figures/cerra_storm_catalog.png", dpi=130)
print(json.dumps(out, indent=1, default=str))
