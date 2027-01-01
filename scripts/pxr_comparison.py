"""
Compare ERA5 extremes and the dam gauges with the published ERA5 IDF product PXR-4 (Courty et al., 2019).

PXR-4 v2.0.1 (Zenodo doi:10.5281/zenodo.2651343, ODbL) gives, per 0.25 deg cell, scaling parameters of the
GEV location and scale with duration d (hours), from ERA5 1979-2018 with a fixed shape parameter:
location(d) = a * d**alpha, scale(d) = b * d**beta (intensity, mm/h). The fixed shape value is not stored in the
file, so this script compares medians, which barely depend on it (the Gumbel median is used; any shape between 0 and 0.15
changes it by less than 0.3 %). Only summary ratios are written; the PXR values themselves are not redistributed.

    python scripts/pxr_comparison.py   # downloads pxr4-2.0.1.nc (183 MB) to data/external/ once; writes outputs/tables/pxr_comparison.json

Inputs: data/hazard/era5_annual_max.csv (ERA5 fixed-day annual maxima), outputs/tables/bias_matched_period.csv
(dam gauge and ERA5 annual maxima, 2011-2023).
"""
import json
import os
import urllib.request

import numpy as np
import pandas as pd
import xarray as xr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
PXR = "data/external/pxr4-2.0.1.nc"
RECORD = "https://zenodo.org/api/records/2651343"
FIXED_ARF_24H = 0.89   # areal reduction factor applied to PXR by Green et al. (2026) for 24 h

if not os.path.exists(PXR):
    os.makedirs(os.path.dirname(PXR), exist_ok=True)
    rec = json.load(urllib.request.urlopen(RECORD, timeout=60))
    url = next(f["links"]["self"] for f in rec["files"] if f["key"] == "pxr4-2.0.1.nc")
    urllib.request.urlretrieve(url, PXR)

ds = xr.open_dataset(PXR)
am = pd.read_csv("data/hazard/era5_annual_max.csv")
cells = am[["lat", "lon"]].drop_duplicates()


def pxr_median24(lat, lon):
    p = ds.sel(latitude=lat, longitude=lon % 360, method="nearest")
    loc = float(p["a"]) * 24 ** float(p["alpha"])
    scale = float(p["b"]) * 24 ** float(p["beta"])
    return 24 * (loc - scale * np.log(np.log(2)))      # Gumbel median of the 24 h total, mm


cells["pxr_med24"] = [pxr_median24(r.lat, r.lon) for r in cells.itertuples()]
era5 = am[am["year"].between(1979, 2018)].groupby(["lat", "lon"])["pmax_mm"].median().rename("era5_med").reset_index()
c = cells.merge(era5, on=["lat", "lon"])
ratio_cells = c["pxr_med24"] / c["era5_med"]

bm = pd.read_csv("outputs/tables/bias_matched_period.csv")
bm["lat"] = bm["cell"].str.slice(0, 5).astype(float)
bm["lon"] = bm["cell"].str.extract(r" (\d+\.\d+)E")[0].astype(float)
g = bm.groupby(["dam", "lat", "lon"]).agg(gauge_med=("gauge_amax", "median"), era5_med=("era5_amax", "median")).reset_index()
g = g.merge(c[["lat", "lon", "pxr_med24"]], on=["lat", "lon"])
r_pxr = g["gauge_med"] / g["pxr_med24"]
r_era5 = g["gauge_med"] / g["era5_med"]

q = lambda s: [round(float(s.quantile(0.05)), 3), round(float(s.median()), 3), round(float(s.quantile(0.95)), 3)]
out = {
    "source": "PXR-4 v2.0.1, ERA5 1979-2018 (Courty et al., 2019; doi:10.5281/zenodo.2651343, ODbL)",
    "n_cells": int(len(c)),
    "pxr_over_era5_fixed_day_median_24h_p05_p50_p95": q(ratio_cells),
    "gauge_over_pxr_median_24h_by_dam": {d: round(float(v), 2) for d, v in zip(g["dam"], r_pxr)},
    "gauge_over_pxr_median_24h_median_over_dams": round(float(r_pxr.median()), 2),
    "gauge_over_era5_median_matched_2011_2023_median_over_dams": round(float(r_era5.median()), 2),
    "gauge_over_pxr_point_equivalent_with_arf_0.89": round(float((r_pxr * FIXED_ARF_24H).median()), 2),
    "note": "Gauges 2011-2023 against PXR 1979-2018: periods differ. Medians of annual maxima; Gumbel median for PXR.",
}
json.dump(out, open("outputs/tables/pxr_comparison.json", "w", encoding="utf-8"), indent=2)
print(json.dumps(out, indent=2))
