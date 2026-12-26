"""Fixed-day versus sliding 24 h areal reduction factor from the 1 km WRF runs (v0.10.2, review of 26 Dec 2026).

The gauge/ERA5 ratio R is computed from fixed-day annual maxima (UTC day for ERA5 in the model, 07-07 local day
at the gauges), whereas the WRF ARF in scripts/areal_reduction.py uses sliding 24 h maxima. For a fixed area the
ARF is a ratio of areal to point maxima of the same kind, so the window convention partly cancels, but not
exactly. Here the multi-storm ARF of each ERA5 cell (largest cell-mean total over the six control storms divided
by the mean over the 1 km cells of each cell's largest total) is computed three ways:
  * sliding 24 h (as before; a check that the earlier value is reproduced),
  * fixed UTC days (00-00 UTC),
  * fixed gauge days (07-07 local = 04-04 UTC), where every run holds a whole such day.
Only whole days after the 6 h spin-up are used. Cells must lie fully in the 1 km domain and have a mean point
maximum of at least 40 mm, as before. A bootstrap over cells gives 90 % intervals.
Output: outputs/tables/arf_fixed_day.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ["ist2009", "ist2011", "ist2015", "ist2016", "ist2017", "ist2026"]
SPINUP_H, STEPS_H, THR = 6, 6, 40.0


def load(e):
    ds = xr.open_dataset(ROOT / f"wrf/cases/{e}/wrf/rain10min_d03_{e}.nc")
    acc = (ds.RAINC + ds.RAINNC).values.astype("float64")
    t = pd.to_datetime([s.decode() for s in ds["Times"].values], format="%Y-%m-%d_%H:%M:%S")
    if len(t) != acc.shape[0]:
        raise RuntimeError("time axis does not match in " + e)
    return acc, pd.DatetimeIndex(t), ds.XLAT[0].values, ds.XLONG[0].values


def day_totals(acc, t, start_hour):
    t0 = t[0] + pd.Timedelta(hours=SPINUP_H)
    b = [i for i, ti in enumerate(t) if ti >= t0 and ti.minute == 0 and ti.hour == start_hour]
    out = [acc[j] - acc[i] for i, j in zip(b[:-1], b[1:]) if (t[j] - t[i]) == pd.Timedelta(days=1)]
    return np.array(out)


def sliding(acc):
    a = acc[SPINUP_H * STEPS_H:]
    n = 24 * STEPS_H
    return a[n:] - a[:-n]


def cell_masks(lat, lon):
    out = {}
    for la in np.arange(40.50, 41.76, 0.25):
        for lo in np.arange(28.00, 29.76, 0.25):
            m = (np.abs(lat - la) <= 0.125) & (np.abs(lon - lo) <= 0.125)
            if m.sum() < 500:
                continue
            if lat[m].min() > la - 0.11 or lat[m].max() < la + 0.11 or lon[m].min() > lo - 0.11 or lon[m].max() < lo + 0.11:
                continue
            out[(round(la, 2), round(lo, 2))] = m
    return out


def main():
    store = {k: {} for k in ["sliding_24h", "fixed_utc_day", "fixed_0707_day"]}
    masks = None
    for e in EVENTS:
        acc, t, lat, lon = load(e)
        masks = masks or cell_masks(lat, lon)
        fields = {"sliding_24h": sliding(acc), "fixed_utc_day": day_totals(acc, t, 0),
                  "fixed_0707_day": day_totals(acc, t, 4)}
        for k, R in fields.items():
            if len(R) == 0:
                continue
            for c, m in masks.items():
                S = R[:, m]
                store[k].setdefault(c, []).append((S.mean(axis=1).max(), S.max(axis=0)))
    rng = np.random.default_rng(2026)
    out = {"events": EVENTS, "threshold_mm": THR, "spinup_h": SPINUP_H}
    for k, d in store.items():
        arfs = []
        for c, lst in d.items():
            if len(lst) != len(EVENTS):
                continue
            am = max(a for a, _ in lst)
            pm = np.max([p for _, p in lst], axis=0).mean()
            if pm >= THR:
                arfs.append(am / pm)
        a = np.array(arfs)
        if len(a) == 0:
            out[k] = {"cells": 0, "note": "not computable: not every run holds a whole day of this kind after spin-up "
                                          "(runs end at 00 UTC, before the 04 UTC end of the gauge day)"}
            continue
        b = np.array([rng.choice(a, len(a)).mean() for _ in range(5000)])
        lo, hi = np.percentile(b, [5, 95])
        out[k] = {"cells": int(len(a)), "arf_mean": round(float(a.mean()), 3), "arf_ci90": [round(float(lo), 3), round(float(hi), 3)],
                  "scale_factor": round(float(1 / a.mean()), 3), "scale_factor_ci90": [round(float(1 / hi), 3), round(float(1 / lo), 3)]}
    (ROOT / "outputs/tables/arf_fixed_day.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
