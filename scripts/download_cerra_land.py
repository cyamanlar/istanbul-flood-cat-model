"""
Download CERRA-Land daily precipitation over Istanbul (5.5 km reanalysis with a gauge-based
precipitation analysis) from the Copernicus ARCO store, 1985 onwards.

Dataset: Copernicus European Regional ReAnalysis - Land (CERRA-Land), Copernicus Climate Change
  Service, DOI 10.24381/cds.a7f3cd0b. Precipitation is the MESCAN 24-hour analysis: the CERRA
  model first guess corrected with in-situ gauges, on the 5.5 km Lambert grid; the ARCO copy used
  here is remapped conservatively to a regular 0.05 deg grid.
Access: the analysis-ready Zarr store (geo-chunked, fast for long series over a small area), read
  with your own CDS API key sent as a bearer token. The key is read at run time from the
  environment variable CDSAPI_KEY or from the "key:" line of ~/.cdsapirc. It is never printed or
  written to any file.

    python scripts/download_cerra_land.py --test          # September 2009 only: a quick check
    python scripts/download_cerra_land.py                 # 1985 to the latest year
    python scripts/download_cerra_land.py --wide          # wider box for storm transposition (v0.9)

Needs: pip install xarray zarr fsspec aiohttp netCDF4
Outputs:
  data/hazard/cerra_land/cerra_land_tp_daily_istanbul.nc   daily rain, Istanbul box (not in git)
  data/hazard/cerra_land_annual_max.csv                    annual max daily rain per 0.05 deg cell
  with --wide: ..._wide.nc and cerra_land_annual_max_wide.csv over 40.3-42.2N, 26.5-31.0E
  (Thrace, Kocaeli and the Black Sea coast: the storm-transposition domain)
"""
import argparse, os, sys

import numpy as np
import pandas as pd
import xarray as xr

URL = ("https://arco.datastores.ecmwf.int/cadl-arco-geo-045/arco/reanalysis_cerra_land/"
       "total-precipitation/geoChunked.zarr")
BOX = dict(lat=(40.70, 41.60), lon=(27.90, 29.95))    # same box as the ERA5 download
WIDE = dict(lat=(40.30, 42.20), lon=(26.50, 31.00))   # storm-transposition domain (v0.9)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def api_key():
    k = os.environ.get("CDSAPI_KEY", "").strip()
    if k:
        return k
    rc = os.path.join(os.path.expanduser("~"), ".cdsapirc")
    if os.path.exists(rc):
        for line in open(rc, encoding="utf-8"):
            if line.strip().lower().startswith("key:"):
                return line.split(":", 1)[1].strip()
    sys.exit("No CDS key: set CDSAPI_KEY in this terminal or create ~/.cdsapirc (see the CDS 'How to API' page).")


def coord(ds, *names):
    for n in names:
        if n in ds.coords or n in ds.dims:
            return n
    sys.exit(f"coordinate not found, have: {list(ds.coords)}")


def box(ds):
    la, lo = coord(ds, "latitude", "lat"), coord(ds, "longitude", "lon")
    lat = ds[la].values
    lsl = slice(*BOX["lat"]) if lat[0] < lat[-1] else slice(*BOX["lat"][::-1])
    lon = ds[lo]
    if float(lon.max()) > 180:                       # 0..360 longitudes
        lon_box = slice(BOX["lon"][0] % 360, BOX["lon"][1] % 360)
    else:
        lon_box = slice(*BOX["lon"])
    out = ds.sel({la: lsl, lo: lon_box}).rename({la: "lat", lo: "lon"})
    return out.sortby("lat")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1985)
    ap.add_argument("--end", type=int, default=2100)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--wide", action="store_true", help="wider box for storm transposition")
    a = ap.parse_args()
    if a.wide:
        BOX.update(WIDE)
    tag = "_wide" if a.wide else ""
    ds = xr.open_zarr(URL, consolidated=True,
                      storage_options={"headers": {"Authorization": f"Bearer {api_key()}"}})
    v = "total_precipitation" if "total_precipitation" in ds else ("tp" if "tp" in ds else list(ds.data_vars)[0])
    t = coord(ds, "valid_time", "time")
    print("store period:", str(ds[t].values[0])[:10], "to", str(ds[t].values[-1])[:10], "| variable:", v)
    if a.test:
        s = box(ds[[v]].sel({t: slice("2009-09-06", "2009-09-11")}))[v].load()
        print("\nCERRA-Land daily rain, Istanbul box (max over cells, mm):")
        for i in range(s.sizes[t]):
            day = s.isel({t: i})
            j = np.unravel_index(int(np.nanargmax(day.values)), day.shape)
            print(f"  {str(s[t].values[i])[:16]}  max {float(day.max()):6.1f} mm  at "
                  f"{float(s.lat[j[0]]):.2f}N {float(s.lon[j[1]]):.2f}E")
        for name, la_, lo_ in (("Catalca", 41.14, 28.46), ("Olimpiyat", 41.08, 28.77), ("Florya", 40.98, 28.79)):
            p = s.sel(lat=la_, lon=lo_, method="nearest")
            print(f"  {name:10s} " + "  ".join(f"{x:5.1f}" for x in p.values))
        print("\n(Station totals 8+9 Sep 2009 for comparison: Catalca 240 mm, Olimpiyat 175 mm on 9 Sep.)")
        return
    y1 = min(a.end, int(str(ds[t].values[-1])[:4]))
    parts = []
    for y in range(a.start, y1 + 1):                 # year by year: a dropped connection costs one year
        p_ = box(ds[[v]].sel({t: slice(f"{y}-01-01", f"{y}-12-31")})).load()
        parts.append(p_); print(f"  {y}: {p_[v].shape}", flush=True)
    sub = xr.concat(parts, dim=t).rename({v: "tp", t: "time"})
    sub["tp"].attrs.update(units="mm/day", long_name="CERRA-Land 24 h precipitation analysis")
    out = os.path.join(ROOT, "data/hazard/cerra_land"); os.makedirs(out, exist_ok=True)
    nc = os.path.join(out, f"cerra_land_tp_daily_istanbul{tag}.nc")
    sub.to_netcdf(nc); print("wrote", nc)
    yr = sub.tp.groupby("time.year")
    am = yr.max().to_dataframe(name="pmax_mm").reset_index()
    am["ndays"] = yr.count().to_dataframe(name="n").reset_index()["n"].values
    am = am.dropna(subset=["pmax_mm"])
    am[["lat", "lon", "year", "pmax_mm", "ndays"]].round(3).to_csv(
        os.path.join(ROOT, f"data/hazard/cerra_land_annual_max{tag}.csv"), index=False)
    print(f"wrote data/hazard/cerra_land_annual_max{tag}.csv", len(am), "rows")


if __name__ == "__main__":
    main()
