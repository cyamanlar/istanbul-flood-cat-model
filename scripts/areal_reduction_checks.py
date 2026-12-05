"""
Checks on scripts/areal_reduction.py (v0.7). Run after it.

1. FEH implementation: ARF -> 1 as A -> 1 km2; continuity at the table's area breaks
   (100, 500, 1000 km2); monotonic in A (falling) and D (rising).
2. Robustness of the six-storm pooled ARF for the ERA5 cells to:
   - the heavy-rain threshold (x0.5, x1.5),
   - the spin-up excluded (0 h, 12 h),
   - leaving out each storm in turn,
   - replacing the 2009 control run by each member of the 2009 ensemble.
Output: outputs/tables/arf_checks.csv and printed summary.
"""
import os, sys, glob, json
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
import areal_reduction as ar

def cell_masks(lat, lon):
    out = []
    for la, lo, n, _, _ in ar.arf_cells(np.zeros((1,) + lat.shape), lat, lon):
        out.append(((np.abs(lat - la) <= 0.125) & (np.abs(lon - lo) <= 0.125)))
    return out

def per_storm(path, spin_h):
    ds = xr.open_dataset(path)
    acc = (ds.RAINC + ds.RAINNC).values.astype("float64")[spin_h * 6:]
    acc = acc - acc[0]; lat = ds.XLAT[0].values; lon = ds.XLONG[0].values
    masks = cell_masks(lat, lon); res = {}
    for D in (1, 24):
        RD = acc[D * 6:] - acc[:-D * 6]
        res[D] = [(RD[:, m].mean(axis=1).max(), RD.max(axis=0)[m]) for m in masks]
    return res

def pooled(storms, D, thr_scale=1.0):
    vals = []
    for c in range(len(storms[0][D])):
        am = max(s[D][c][0] for s in storms)
        pm = np.max([s[D][c][1] for s in storms], axis=0).mean()
        if pm >= ar.THR[D] * thr_scale: vals.append(am / pm)
    return float(np.mean(vals)), len(vals)

if __name__ == "__main__":
    rows = []
    # 1. FEH
    A = np.array([1, 10, 99.999, 100, 499.999, 500, 999.999, 1000, 588])
    for D in (1, 24):
        f = ar.feh_arf(A, D)
        rows.append(dict(check=f"FEH values D={D}h at A={list(A)}", value=str(np.round(f, 4))))
    grid = np.logspace(0, 3.5, 200)
    for D in (1, 3, 24):
        rows.append(dict(check=f"FEH monotonic falling in A, D={D}h", value=bool(np.all(np.diff(ar.feh_arf(grid, D)) <= 1e-9))))
    rows.append(dict(check="FEH rising in D at 588 km2", value=bool(np.all(np.diff(ar.feh_arf(588, np.array([1, 3, 6, 12, 24]))) > 0))))
    # 2. robustness
    paths = {e: f"wrf/cases/{e}/wrf/rain10min_d03_{e}.nc" for e in ar.EVENTS}
    base = {e: per_storm(p, ar.SPINUP_H) for e, p in paths.items()}
    S = list(base.values())
    for D in (1, 24):
        v, n = pooled(S, D); rows.append(dict(check=f"pooled ARF D={D}h (baseline)", value=round(v, 3), n_cells=n))
        for k in (0.5, 1.5):
            v, n = pooled(S, D, k); rows.append(dict(check=f"pooled ARF D={D}h threshold x{k}", value=round(v, 3), n_cells=n))
        for e in ar.EVENTS:
            v, n = pooled([base[x] for x in ar.EVENTS if x != e], D)
            rows.append(dict(check=f"pooled ARF D={D}h without {e}", value=round(v, 3), n_cells=n))
    for sp in (0, 12):
        alt = [per_storm(p, sp) for p in paths.values()]
        for D in (1, 24):
            v, n = pooled(alt, D); rows.append(dict(check=f"pooled ARF D={D}h spin-up {sp} h", value=round(v, 3), n_cells=n))
    for p in sorted(glob.glob("wrf/cases/ist2009r/wrf/rain10min_d03_ist2009r*.nc")):
        mem = per_storm(p, ar.SPINUP_H)
        alt = [mem] + [base[e] for e in ar.EVENTS if e != "ist2009"]
        for D in (1, 24):
            v, n = pooled(alt, D); rows.append(dict(check=f"pooled ARF D={D}h, 2009 = {os.path.basename(p)[14:-3]}", value=round(v, 3), n_cells=n))
    R = pd.DataFrame(rows); R.to_csv("outputs/tables/arf_checks.csv", index=False)
    print(R.to_string(index=False))
