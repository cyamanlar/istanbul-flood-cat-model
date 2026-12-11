"""
Download CERRA upper-air analyses for one WRF case (GRIB2, 3-hourly, 5.5 km), for an experiment
in which CERRA replaces ERA5 above the surface in the initial and boundary conditions.

    python 01c_download_cerra_for_wrf.py ist2009        # case name from events.csv

CERRA (Copernicus European Regional ReAnalysis) is HARMONIE-ALADIN at 5.5 km with 3D-Var data
assimilation, driven at its own boundaries by ERA5. Pressure-level analyses: 29 levels, 1000-1 hPa,
3-hourly. The CDS gives the whole European domain (no area cut, about 2 GB per day), so each day
is cut at once to an index box around WRF domain 1 (lat 34.5-47.5, lon 18-40) with cdo
selindexbox, which keeps the Lambert grid definition, and the full file is deleted: at most one
uncut day is on disk. Levels 1000-50 hPa only (WRF top 50 hPa). Needs cdo and grib_get_data.
Surface and soil fields still come from ERA5 (run 01_download_era5_for_wrf.py for the same case).

Needs the cdsapi package and the user's own ~/.cdsapirc (never put the key in this repository).
If the CDS rejects a request key, open the dataset's download form, choose the same options and
compare with its "Show API request" text.
Output: cerra/<case>/cerra_pl_<date>.grib
"""
import csv, os, subprocess, sys, datetime as dt
import cdsapi

case = sys.argv[1]
ev = {r["case"]: r for r in csv.DictReader(open(os.path.join(os.path.dirname(__file__), "events.csv")))}[case]
t0 = dt.datetime.strptime(ev["start_utc"], "%Y-%m-%d_%H:%M:%S")
t1 = dt.datetime.strptime(ev["end_utc"], "%Y-%m-%d_%H:%M:%S")
days = sorted({(t0 + dt.timedelta(hours=h)).strftime("%Y-%m-%d") for h in range(0, int((t1 - t0).total_seconds() // 3600) + 1, 3)})
out = os.path.join("cerra", case); os.makedirs(out, exist_ok=True)
levels = ["1000", "975", "950", "925", "900", "875", "850", "825", "800", "750", "700", "600", "500", "400",
          "300", "250", "200", "150", "100", "70", "50"]
BOX = dict(lat=(34.5, 47.5), lon=(18.0, 40.0))       # WRF d01 plus margin


def index_box(grib):
    """i/j range (1-based) of the CERRA grid points inside BOX, from one field's coordinates."""
    out = subprocess.run(["grib_get_data", "-w", "count=1", grib], capture_output=True, text=True, check=True).stdout
    nx = int(subprocess.run(["grib_get", "-w", "count=1", "-p", "Nx", grib], capture_output=True, text=True,
                            check=True).stdout.split()[0])
    i0 = j0 = 10**9; i1 = j1 = -1; n = 0
    for line in out.splitlines()[1:]:
        f = line.split()
        if len(f) < 3:
            continue
        la, lo = float(f[0]), float(f[1]); lo = lo - 360 if lo > 180 else lo
        if BOX["lat"][0] <= la <= BOX["lat"][1] and BOX["lon"][0] <= lo <= BOX["lon"][1]:
            i, j = n % nx + 1, n // nx + 1
            i0, i1, j0, j1 = min(i0, i), max(i1, i), min(j0, j), max(j1, j)
        n += 1
    return i0, i1, j0, j1
c = cdsapi.Client()
for d in days:
    y, m, dd = d.split("-")
    f = os.path.join(out, f"cerra_pl_{d}.grib")
    if os.path.exists(f):
        print("skip", f); continue
    raw = f + ".full"
    c.retrieve("reanalysis-cerra-pressure-levels", {
        "variable": ["geopotential", "temperature", "u_component_of_wind", "v_component_of_wind",
                     "relative_humidity"],
        "pressure_level": levels, "data_type": ["reanalysis"], "product_type": ["analysis"],
        "year": [y], "month": [m], "day": [dd], "time": [f"{h:02d}:00" for h in range(0, 24, 3)],
        "data_format": "grib"}, raw)
    boxf = os.path.join(out, "indexbox.txt")
    if not os.path.exists(boxf):
        open(boxf, "w").write("%d,%d,%d,%d" % index_box(raw))
    i0, i1, j0, j1 = open(boxf).read().split(",")
    subprocess.run(["cdo", "-s", "selindexbox,%s,%s,%s,%s" % (i0, i1, j0, j1), raw, f], check=True)
    os.remove(raw)
    print("ok", d, "cut to i", i0, "-", i1, "j", j0, "-", j1, "size", round(os.path.getsize(f) / 1e6), "MB")
