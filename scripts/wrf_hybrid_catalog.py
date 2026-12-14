"""
WRF 1 km storm days on the CERRA-Land grid, for the hybrid SST catalogue (v0.9, step 7)

For each WRF run (wrf/cases/*/wrf/rain10min_d03_*.nc, 1 km, 27.8-30.0E, 40.4-41.8N):
  * 24 h totals over CERRA-Land's own accumulation window, 06 UTC to 06 UTC, labelled with the end date
    (checked: in every case the CERRA maximum sits on the WRF calendar day + 1); a window must be covered
    for at least 18 h; the storm day is the window with the largest 99th percentile over land;
  * the 1 km field is averaged into the 0.05 deg CERRA-Land cells (land cells with >= 10 WRF points),
    i.e. the same 5.5 km scale the portfolio reads, so the two sources are compared like for like.
Why: CERRA-Land is a gauge-corrected analysis and smooths convective cores; WRF reproduces their
intensity but not their position. In SST the position is drawn at random anyway, so the hybrid takes
the CERRA catalogue's dates and frequency and WRF's structure where a WRF run exists (sst_losses.py).

Output: outputs/hazard/wrf_on_cerra_grid.npz (fields, runs, storms, dates, covered), outputs/tables/wrf_on_cerra_grid.csv
"""
import glob, os, warnings
import numpy as np, pandas as pd, xarray as xr

warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
c = xr.open_dataset("data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc")
lat, lon = c.lat.values, c.lon.values
cdates = pd.to_datetime(c.time.values).strftime("%Y-%m-%d")
land = np.isfinite(c.tp.transpose("time", "lat", "lon").values[:60]).any(0)
dla, dlo = float(np.diff(lat).mean()), float(np.diff(lon).mean())

fields, rows, covered = [], [], None
for f in sorted(glob.glob("wrf/cases/*/wrf/rain10min_d03_*.nc")):
    run = os.path.basename(f)[len("rain10min_d03_"):-3]
    if run.endswith("_cerra"):
        continue
    d = xr.open_dataset(f)
    acc = (d.RAINC + d.RAINNC).values.astype("float64")
    t = pd.to_datetime([s.decode().replace("_", " ") for s in d.Times.values])
    wl, wo = d.XLAT.isel(Time=0).values, d.XLONG.isel(Time=0).values
    ii = np.rint((wl - lat[0]) / dla).astype(int); jj = np.rint((wo - lon[0]) / dlo).astype(int)
    ok = (ii >= 0) & (ii < len(lat)) & (jj >= 0) & (jj < len(lon))
    cnt = np.zeros(land.shape); np.add.at(cnt, (ii[ok], jj[ok]), 1)
    cov = (cnt >= 10) & land
    covered = cov if covered is None else covered & cov
    best = None
    for day in pd.unique(t.normalize()) + pd.Timedelta(days=1):
        w0, w1 = day - pd.Timedelta(hours=18), day + pd.Timedelta(hours=6)
        inw = np.where((t >= w0) & (t <= w1))[0]
        if not len(inw) or (t[inw[-1]] - t[inw[0]]) < pd.Timedelta(hours=18):
            continue
        tot = acc[inw[-1]] - acc[inw[0]]
        sm = np.zeros(land.shape); np.add.at(sm, (ii[ok], jj[ok]), tot[ok])
        g = np.where(cov, sm / np.maximum(cnt, 1), np.nan)
        q = np.nanpercentile(g[cov], 99)
        if best is None or q > best[0]:
            best = (q, day, g, float(tot.max()))
    q, day, g, peak1 = best
    ds = pd.Timestamp(day).strftime("%Y-%m-%d")
    k = np.where(cdates == ds)[0]
    cer = c.tp.isel(time=int(k[0])).values if len(k) else np.full(land.shape, np.nan)
    fields.append(g)
    rows.append(dict(run=run, storm=run.split("_")[0].replace("ist2009r", "ist2009"), storm_day=ds,
                     wrf_1km_peak_mm=round(peak1, 1), wrf_5km_peak_mm=round(float(np.nanmax(g)), 1),
                     wrf_5km_p99_mm=round(float(q), 1),
                     cerra_peak_same_area_mm=round(float(np.nanmax(np.where(cov, cer, np.nan))), 1) if len(k) else None,
                     cells_over_100mm_wrf=int((g > 100).sum()),
                     cells_over_100mm_cerra=int((np.where(cov, cer, 0) > 100).sum()) if len(k) else None))
fields = np.array(fields, "float32")
tab = pd.DataFrame(rows)
tab.to_csv("outputs/tables/wrf_on_cerra_grid.csv", index=False)
np.savez_compressed("outputs/hazard/wrf_on_cerra_grid.npz", fields=fields, runs=tab.run.values, storms=tab.storm.values,
                    dates=tab.storm_day.values, covered=covered, lat=lat, lon=lon)
print(tab.to_string()); print("covered land cells:", int(covered.sum()))
