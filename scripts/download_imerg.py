"""
GPM IMERG Final half-hourly rainfall (0.1 deg) for the Istanbul box, and daily intensity summaries
(v0.9, surface-water module: test with sub-daily intensity instead of daily totals)

    python scripts/download_imerg.py              # download 2001-2025 month by month (resumes), then build
    python scripts/download_imerg.py --build      # only rebuild the daily file from what is downloaded
    python scripts/download_imerg.py --years 2017 2017   # a range of years

Source: NOAA AOML ERDDAP copy of NASA GES DISC GPM_3IMERGHH (no account needed):
  2001-2023 V06B (dataset precipitation_<year>, variable precipitationCal, mm/h),
  2024-2025 V07B (dataset precipitation_<year>_v07, variable precipitation, mm/h; 2025 ends in August).
  (The server's V06 copy of 2024 stops on 2 June, so 2024 is taken from V07.)
Huffman et al., GPM IMERG Final Precipitation L3 Half Hourly 0.1 deg, doi:10.5067/GPM/IMERG/3B-HH/06 and /07.
The two versions are kept apart in the daily file (variable `version`); analyses use 2001-2023 (V06) by default.

Box: 40.75-41.65 N, 27.85-29.95 E (cell centres). Raw monthly files: data/hazard/imerg/raw/ (git-ignored).
Daily file (UTC days): data/hazard/imerg/imerg_daily_istanbul.nc with
  total_mm (daily total), max30_mmh (largest half-hour rate), max1h_mm (largest 1 h total),
  max3h_mm (largest 3 h total), valid_share (share of half-hours with data).
"""
import argparse, calendar, glob, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, xarray as xr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "hazard", "imerg", "raw")
OUT = os.path.join(ROOT, "data", "hazard", "imerg", "imerg_daily_istanbul.nc")
ERDDAP = "https://erddap.aoml.noaa.gov/hdb/erddap/griddap"
LAT, LON = (40.75, 41.65), (27.85, 29.95)
FILL = -9999.9


def source(year):
    return (f"precipitation_{year}_v07", "precipitation", "V07") if year >= 2024 else (f"precipitation_{year}", "precipitationCal", "V06")


def fetch_month(year, month):
    ds, var, _ = source(year)
    p = os.path.join(RAW, f"imerg_{year}_{month:02d}.nc")
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        return "skip"
    last = calendar.monthrange(year, month)[1]
    q = (f"{var}%5B({year}-{month:02d}-01T00:00:00Z):1:({year}-{month:02d}-{last:02d}T23:30:00Z)%5D"
         f"%5B({LAT[0]}):1:({LAT[1]})%5D%5B({LON[0]}):1:({LON[1]})%5D")
    url = f"{ERDDAP}/{ds}.nc?{q}"
    for attempt in range(5):
        try:
            urllib.request.urlretrieve(url, p + ".part")
            os.replace(p + ".part", p)
            return "ok"
        except urllib.error.HTTPError as e:
            if os.path.exists(p + ".part"):
                os.remove(p + ".part")
            if e.code == 404:                                     # month not on the server (e.g. after the record ends)
                return "missing"
            wait = 30 * (attempt + 1)
            print(f"  {year}-{month:02d} attempt {attempt + 1} failed (HTTP {e.code}); retry in {wait}s", flush=True)
            time.sleep(wait)
        except Exception as e:                                    # server busy or network hiccup: wait and retry
            if os.path.exists(p + ".part"):
                os.remove(p + ".part")
            wait = 30 * (attempt + 1)
            print(f"  {year}-{month:02d} attempt {attempt + 1} failed ({type(e).__name__}: {e}); retry in {wait}s", flush=True)
            time.sleep(wait)
    return "failed"


def read_month(p):
    d = xr.open_dataset(p, decode_times=False, mask_and_scale=False)
    var = "precipitation" if "precipitation" in d else "precipitationCal"
    a = d[var].values.astype("float32")
    a[(a <= FILL + 1) | (a < 0)] = np.nan                         # only the -9999.9 fill is missing; 0 is dry
    t = pd.to_datetime(d["time"].values, unit="s")
    return t, d["latitude"].values, d["longitude"].values, a


def build():
    files = sorted(glob.glob(os.path.join(RAW, "imerg_*_*.nc")))
    if not files:
        sys.exit("no raw files yet")
    parts = []
    for p in files:
        t, lat, lon, a = read_month(p)
        mm30 = a * 0.5                                            # mm in each half-hour
        df_day = pd.DatetimeIndex(t).normalize()
        for day in pd.unique(df_day):
            k = np.where(df_day == day)[0]
            x = mm30[k]                                           # (n, lat, lon), n = 48 when complete
            n = x.shape[0]
            r1 = np.nansum(np.stack([x[i:n - 1 + i] for i in range(2)]), 0) if n >= 2 else x
            r3 = np.nansum(np.stack([x[i:n - 5 + i] for i in range(6)]), 0) if n >= 6 else x
            parts.append(dict(day=day, total=np.nansum(x, 0), max30=np.nanmax(a[k], 0), max1h=np.nanmax(r1, 0),
                              max3h=np.nanmax(r3, 0), valid=np.isfinite(x).mean(0),
                              version=source(pd.Timestamp(day).year)[2]))
    days = pd.DatetimeIndex([q["day"] for q in parts])
    stack = lambda k: np.stack([q[k] for q in parts]).astype("float32")
    out = xr.Dataset({"total_mm": (("time", "lat", "lon"), stack("total")),
                      "max30_mmh": (("time", "lat", "lon"), stack("max30")),
                      "max1h_mm": (("time", "lat", "lon"), stack("max1h")),
                      "max3h_mm": (("time", "lat", "lon"), stack("max3h")),
                      "valid_share": (("time", "lat", "lon"), stack("valid")),
                      "version": (("time",), np.array([q["version"] for q in parts]))},
                     coords={"time": days, "lat": lat, "lon": lon},
                     attrs={"source": "GPM IMERG Final half-hourly via NOAA AOML ERDDAP; V06B to 2024, V07B from 2025",
                            "days": "UTC calendar days"})
    keep = ~pd.Index(days).duplicated(keep="first")              # a stray half-hour can repeat a day in the next month's file
    out = out.isel(time=np.where(keep)[0]).sortby("time")
    out.to_netcdf(OUT)
    print(f"wrote {OUT}: {out.sizes['time']} days, {days.min().date()} to {days.max().date()}, "
          f"grid {len(lat)} x {len(lon)}; largest half-hour rate {float(np.nanmax(out.max30_mmh)):.1f} mm/h", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs=2, type=int, default=[2001, 2025])
    ap.add_argument("--build", action="store_true", help="only build the daily file")
    a = ap.parse_args()
    os.makedirs(RAW, exist_ok=True)
    if not a.build:
        t0 = time.time(); failed = []
        months = [(y, m) for y in range(a.years[0], a.years[1] + 1) for m in range(1, 13)]
        with ThreadPoolExecutor(3) as ex:                         # three requests at a time, to be fair to the server
            for (y, m), s in zip(months, ex.map(lambda ym: fetch_month(*ym), months)):
                if s == "failed":
                    failed.append(f"{y}-{m:02d}")
                print(f"{y}-{m:02d} {s}  ({(time.time() - t0) / 60:.1f} min)", flush=True)
        if failed:
            print("FAILED months (run the script again to retry):", " ".join(failed), flush=True)
    build()


if __name__ == "__main__":
    main()
