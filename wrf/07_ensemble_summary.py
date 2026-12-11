"""Summarise the 2009 WRF ensemble for 9 Sep 2009 (the Ayamama day).

    python wrf/07_ensemble_summary.py

Reads wrf/cases/ist2009r/wrf/rain10min_d03_ist2009r[_<member>].nc and, if present, the
CERRA-driven run wrf/cases/ist2009r_cerra/wrf/rain10min_d03_*, and writes
outputs/wrf/ensemble/ens_2009_summary.csv and ens_2009_members.png.
"""
import glob, os, re
import numpy as np, pandas as pd, xarray as xr
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

CHANGE = {"control (ist2009r)": "Thompson + YSU", "e2": "Morrison microphysics",
          "e5": "no convection scheme at 3 km", "e6": "SKEBS seed 11", "e7": "SKEBS seed 23",
          "e3b": "MYJ PBL + Eta surface layer", "e4b": "Morrison + MYJ PBL",
          "cerra": "CERRA 5.5 km upper air (ERA5 surface), Thompson + YSU"}
BOX = dict(lon=(28.72, 28.88), lat=(40.96, 41.13))          # Ayamama basin box
st = pd.read_csv("data/hazard/stations_2009_sep.csv")
eu = st[st.lon < 29.0]                                       # European-side gauges

def day9(path):
    ds = xr.open_mfdataset(path, combine="nested", concat_dim="Time") if isinstance(path, list) else xr.open_dataset(path)
    t = pd.to_datetime([str(x.decode() if isinstance(x, bytes) else x) for x in ds["Times"].values], format="%Y-%m-%d_%H:%M:%S")
    acc = (ds["RAINNC"] + ds["RAINC"]).values
    i0, i1 = t.get_loc(pd.Timestamp("2009-09-09 00:00")), t.get_loc(pd.Timestamp("2009-09-10 00:00"))
    return acc[i1] - acc[i0], ds["XLAT"].isel(Time=0).values, ds["XLONG"].isel(Time=0).values

def best10(f, lat, lon, lo, la):
    dk = np.hypot((lat - la) * 111.0, (lon - lo) * 111.0 * np.cos(np.radians(la)))
    return np.nan if dk.min() > 3 else float(f[dk <= 10].max())

rows, fields = [], {}
runs = [(re.search(r"ist2009r_?(\w*)\.nc", p).group(1) or "control (ist2009r)", p)
        for p in sorted(glob.glob("wrf/cases/ist2009r/wrf/rain10min_d03_ist2009r*.nc"))]
cer = sorted(glob.glob("wrf/cases/ist2009r_cerra/wrf/rain10min_d03_*"))   # CERRA-driven run (BC=cerra)
if cer: runs.append(("cerra", cer))
for m, p in runs:
    f, lat, lon = day9(p); fields[m] = f
    olim = st[st.station.str.lower().str.startswith("olimp")].iloc[0]
    box = (lon >= BOX["lon"][0]) & (lon <= BOX["lon"][1]) & (lat >= BOX["lat"][0]) & (lat <= BOX["lat"][1])
    r = [best10(f, lat, lon, s.lon, s.lat) / s.obs_9sep_mm for _, s in eu.iterrows() if s.obs_9sep_mm > 0]
    k = np.unravel_index(f.argmax(), f.shape)
    rows.append(dict(member=m, change=CHANGE.get(m, ""), olimpiyat_max_10km_mm=round(best10(f, lat, lon, olim.lon, olim.lat), 1),
                     ayamama_mean_mm=round(float(f[box].mean()), 1), eu_median_ratio_10km=round(float(np.nanmedian(r)), 2),
                     max_location=f"{lat[k]:.2f}N {lon[k]:.2f}E", max_daily_mm=round(float(f.max()), 1)))
order = list(CHANGE)
df = pd.DataFrame(rows).set_index("member").reindex([o for o in order if o in fields]).reset_index()
df = pd.concat([df, pd.DataFrame([dict(member="observed", change="9 Sep 2009 gauges", olimpiyat_max_10km_mm=175.2,
                                       ayamama_mean_mm="about 150", eu_median_ratio_10km=1.00)])])
os.makedirs("outputs/wrf/ensemble", exist_ok=True)
df.to_csv("outputs/wrf/ensemble/ens_2009_summary.csv", index=False); print(df.to_string(index=False))

n = len(fields); fig, ax = plt.subplots(2, (n + 1) // 2, figsize=(3.2 * ((n + 1) // 2), 6.4), constrained_layout=True)
for a_, m in zip(ax.ravel(), [o for o in order if o in fields]):
    pc = a_.pcolormesh(lon, lat, fields[m], vmin=0, vmax=200, cmap="Blues", shading="auto")
    a_.add_patch(plt.Rectangle((BOX["lon"][0], BOX["lat"][0]), 0.16, 0.17, fill=False, ec="red", lw=1.2))
    a_.set_title(m.split(" ")[0], fontsize=10); a_.set_xticks([]); a_.set_yticks([])
for a_ in ax.ravel()[n:]: a_.axis("off")
fig.colorbar(pc, ax=ax, shrink=0.8, label="9 Sep 2009 rain (mm)")
fig.suptitle("WRF 1 km ensemble, 9 Sep 2009 (red box = Ayamama; observed about 150-175 mm)")
fig.savefig("outputs/wrf/ensemble/ens_2009_members.png", dpi=130)
