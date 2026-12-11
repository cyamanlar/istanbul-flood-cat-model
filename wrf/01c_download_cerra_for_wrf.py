"""
Download CERRA upper-air analyses for one WRF case (GRIB2, 3-hourly, 5.5 km), for an experiment
in which CERRA replaces ERA5 above the surface in the initial and boundary conditions.

    python 01c_download_cerra_for_wrf.py ist2009        # case name from events.csv

CERRA (Copernicus European Regional ReAnalysis) is HARMONIE-ALADIN at 5.5 km with 3D-Var data
assimilation, driven at its own boundaries by ERA5. Pressure-level analyses: 29 levels, 1000-1 hPa,
3-hourly. The CDS gives the whole European domain (no area cut), so each day is about 2-3 GB:
run this on the server, and delete cerra/<case>/ after ungrib if space is short.
Surface and soil fields still come from ERA5 (run 01_download_era5_for_wrf.py for the same case).

Needs the cdsapi package and the user's own ~/.cdsapirc (never put the key in this repository).
If the CDS rejects a request key, open the dataset's download form, choose the same options and
compare with its "Show API request" text.
Output: cerra/<case>/cerra_pl_<date>.grib
"""
import csv, os, sys, datetime as dt
import cdsapi

case = sys.argv[1]
ev = {r["case"]: r for r in csv.DictReader(open(os.path.join(os.path.dirname(__file__), "events.csv")))}[case]
t0 = dt.datetime.strptime(ev["start_utc"], "%Y-%m-%d_%H:%M:%S")
t1 = dt.datetime.strptime(ev["end_utc"], "%Y-%m-%d_%H:%M:%S")
days = sorted({(t0 + dt.timedelta(hours=h)).strftime("%Y-%m-%d") for h in range(0, int((t1 - t0).total_seconds() // 3600) + 1, 3)})
out = os.path.join("cerra", case); os.makedirs(out, exist_ok=True)
levels = ["1000", "975", "950", "925", "900", "875", "850", "825", "800", "750", "700", "600", "500", "400",
          "300", "250", "200", "150", "100", "70", "50", "30", "20", "10", "7", "5", "3", "2", "1"]
c = cdsapi.Client()
for d in days:
    y, m, dd = d.split("-")
    f = os.path.join(out, f"cerra_pl_{d}.grib")
    if os.path.exists(f):
        print("skip", f); continue
    c.retrieve("reanalysis-cerra-pressure-levels", {
        "variable": ["geopotential", "temperature", "u_component_of_wind", "v_component_of_wind",
                     "relative_humidity"],
        "pressure_level": levels, "data_type": ["reanalysis"], "product_type": ["analysis"],
        "year": [y], "month": [m], "day": [dd], "time": [f"{h:02d}:00" for h in range(0, 24, 3)],
        "data_format": "grib"}, f)
    print("ok", d)
