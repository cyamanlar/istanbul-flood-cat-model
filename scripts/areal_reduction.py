"""
Point versus grid-cell rainfall: areal reduction factors (ARF) for Istanbul and what they
explain of the gauge/ERA5 gap (v0.7, experimental).

Why. A rain gauge measures a point; an ERA5 value is the mean over a 0.25-degree cell
(about 21 km x 28 km = 584 km2 at 41 N). Even a perfect reanalysis would therefore show
lower extremes than a gauge inside the cell. The ratio of the areal to the point extreme
is the areal reduction factor, ARF(A, D) <= 1, which falls with area A, rises with
duration D and falls with rarity. The v0.3 zonal factors (gauge/ERA5 = 1.69 European side,
1.41 Asian side, mean annual-maximum daily rainfall, 2011-2023) mix this scale effect with
ERA5's own error. This script separates the two:

    gauge / ERA5  =  (1 / ARF)  x  residual ERA5 bias

Two independent estimates of ARF:

1. Literature: Flood Studies Report / Flood Estimation Handbook, Keers and Wescott (1977),
   ARF = 1 - b D^-a, D in hours, A in km2, parameters as tabulated in Kjeldsen (2007,
   FEH Supplementary Report 1, Table 4.1). Derived from UK gauge networks.

2. Istanbul, from the convection-permitting WRF simulations at 1 km (10-minute output,
   six events: 2009, 2011, 2015, 2016, 2017, 2026; plus the seven-member 2009 ensemble
   as a sensitivity). For an area A (block of 1 km cells) and duration D, the event-based
   fixed-area ARF follows the NERC (1975) / Bell (1976) definition as a ratio of averages:

       ARF = max_t mean_A R_D(x, t)  /  mean_A max_t R_D(x, t)

   where R_D(x, t) is the D-hour running total at cell x. The numerator is the largest
   areal total; the denominator is the average of the point maxima, i.e. what a gauge
   placed at random in the area would see. Areas: square blocks of 1, 2, 3, 5, 8, 12, 17
   and 24 km side, and the actual ERA5 cells (0.25 degree) covered by the 1 km domain.
   Two versions are computed. Single-storm: the maxima are taken within one event; for
   durations close to the event length all point maxima fall in the same window, so this ARF
   tends to 1 and is only an upper bound. Six storms pooled: the maxima are taken over all six
   events together, so a point's maximum and the area's maximum may come from different storms,
   as they do for the annual maxima behind the gauge/ERA5 factor. The pooled version is the
   one compared with FEH and used for the decomposition.
   Only area-events with heavy rain are kept (mean point maximum >= the threshold below),
   because ARF depends on rarity and the model's correction is about extremes.
   The first 6 h of each run (model spin-up) are excluded.

Caveats, quantified where possible:
- WRF's effective resolution is several grid lengths (about 5-7 km at 1 km spacing), so
  it is smoother than nature at the smallest scales: WRF ARFs for small areas are biased
  towards 1 (too little reduction). The comparison with FEH across areas shows by how much.
- Six events are a small sample; the spread across events and ensemble members is reported.
- An event-based ARF approximates the annual-maximum ARF; the events are among Istanbul's
  heaviest, so it corresponds to rare return periods (ARF decreases with return period).

Outputs:
  outputs/tables/arf_wrf_by_area.csv         ARF by area, duration and event (block areas)
  outputs/tables/arf_era5_cells.csv          single-storm ARF for the ERA5 cells, by duration and event
  outputs/tables/arf_multistorm.csv          six-storm pooled ARF, blocks and ERA5 cells
  outputs/tables/arf_summary.json            FEH vs WRF at the ERA5 cell area; decomposition
  outputs/figures/areal_reduction.png
"""
import os, glob, json, warnings
import numpy as np, pandas as pd, xarray as xr
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from src import building_level as bl
warnings.filterwarnings("ignore")

DUR_H = [1, 3, 6, 12, 24]
SIDES = [1, 2, 3, 5, 8, 12, 17, 24]
SPINUP_H = 6
THR = {1: 15, 3: 25, 6: 30, 12: 35, 24: 40}      # mm, mean point maximum to count as heavy
EVENTS = ["ist2009", "ist2011", "ist2015", "ist2016", "ist2017", "ist2026"]
_Z = pd.read_csv("outputs/tables/bias_zonal_factors.csv").set_index("zone")   # scripts/bias_matched_period.py
RATIO = {"European side": tuple(_Z.loc["europe", ["factor", "yearblock_p05", "yearblock_p95"]]),
         "Asian side": tuple(_Z.loc["asia", ["factor", "yearblock_p05", "yearblock_p95"]])}  # 90 % CI, year-block bootstrap

def feh_arf(A, D):
    """Keers & Wescott (1977) as tabulated in Kjeldsen (2007), Table 4.1. A km2, D hours.
    One implementation for the whole model: src/building_level.py."""
    return bl.feh_arf(A, D)

def load(path):
    ds = xr.open_dataset(path)
    acc = (ds.RAINC + ds.RAINNC).values.astype("float64")              # accumulated, mm
    steps_h = 6                                                          # 10-minute output
    acc = acc[SPINUP_H * steps_h:]
    lat = ds.XLAT[0].values; lon = ds.XLONG[0].values
    return acc - acc[0], lat, lon, steps_h

def running(acc, n):
    """D-hour running totals from accumulated rain: acc[t+n] - acc[t]."""
    return acc[n:] - acc[:-n]

def arf_blocks(RD, side):
    nt, ny, nx = RD.shape; by, bx = ny // side, nx // side
    R = RD[:, :by * side, :bx * side].reshape(nt, by, side, bx, side)
    areal_max = R.mean(axis=(2, 4)).max(axis=0)                          # max_t mean_A
    point_max = R.max(axis=0).mean(axis=(1, 3))                          # mean_A max_t
    return areal_max, point_max

def arf_cells(RD, lat, lon):
    out = []
    for la in np.arange(40.50, 41.76, 0.25):
        for lo in np.arange(28.00, 29.76, 0.25):
            m = (np.abs(lat - la) <= 0.125) & (np.abs(lon - lo) <= 0.125)
            if m.sum() < 500:                                            # cell not fully in the 1 km domain
                continue
            if lat[m].min() > la - 0.11 or lat[m].max() < la + 0.11 or lon[m].min() > lo - 0.11 or lon[m].max() < lo + 0.11:
                continue
            S = RD[:, m]
            out.append((round(la, 2), round(lo, 2), int(m.sum()), S.mean(axis=1).max(), S.max(axis=0).mean()))
    return out

if __name__ == "__main__":
    os.makedirs("outputs/tables", exist_ok=True); os.makedirs("outputs/figures", exist_ok=True)
    runs = [(e, f"wrf/cases/{e}/wrf/rain10min_d03_{e}.nc", "control") for e in EVENTS]
    runs += [(os.path.basename(p)[14:-3], p, "2009 ensemble") for p in sorted(glob.glob("wrf/cases/ist2009r/wrf/rain10min_d03_ist2009r*.nc"))]
    rows, crow = [], []
    multi = {}                                    # (D, area id) -> lists over control events
    for name, path, kind in runs:
        acc, lat, lon, sph = load(path)
        for D in DUR_H:
            RD = running(acc, D * sph)
            if kind == "control":
                pix = RD.max(axis=0)
                for s in SIDES:
                    nt, ny, nx = RD.shape; by, bx = ny // s, nx // s
                    am = RD[:, :by * s, :bx * s].reshape(nt, by, s, bx, s).mean(axis=(2, 4)).max(axis=0)
                    multi.setdefault((D, f"b{s}"), []).append((am, pix[:by * s, :bx * s]))
                for la, lo, n, am_c, _ in arf_cells(RD, lat, lon):
                    m = (np.abs(lat - la) <= 0.125) & (np.abs(lon - lo) <= 0.125)
                    multi.setdefault((D, f"c{la}_{lo}"), []).append((np.array([am_c]), pix[m]))
            for s in SIDES:
                am, pm = arf_blocks(RD, s)
                k = pm >= THR[D]
                if k.sum() == 0: continue
                rows.append(dict(run=name, kind=kind, D_h=D, side_km=s, area_km2=s * s, n_heavy=int(k.sum()),
                                 arf_ratio_of_means=am[k].sum() / pm[k].sum(), arf_median=float(np.median(am[k] / pm[k])),
                                 point_max_mean_mm=float(pm[k].mean())))
            for la, lo, n, am, pm in arf_cells(RD, lat, lon):
                crow.append(dict(run=name, kind=kind, D_h=D, cell_lat=la, cell_lon=lo, n_1km=n, area_km2=n,
                                 areal_max_mm=round(float(am), 1), point_max_mean_mm=round(float(pm), 1),
                                 arf=round(float(am / pm), 3), heavy=bool(pm >= THR[D])))
    # multi-storm ARF: maxima over all six control events, so point maxima may come from different storms
    mrows = []
    for (D, key), lst in multi.items():
        if len(lst) != len(EVENTS): continue
        am = np.max([a for a, _ in lst], axis=0)
        px = np.max([p for _, p in lst], axis=0)
        if key.startswith("b"):
            s = int(key[1:]); by, bx = am.shape
            pm = px.reshape(by, s, bx, s).mean(axis=(1, 3)); k = pm >= THR[D]
            if k.sum(): mrows.append(dict(D_h=D, area=f"{s * s} km2 block", area_km2=s * s, n=int(k.sum()),
                                         arf=float(am[k].sum() / pm[k].sum())))
        else:
            pm = px.mean()
            if pm >= THR[D]: mrows.append(dict(D_h=D, area=key, area_km2=px.size, n=1, arf=float(am[0] / pm)))
    M = pd.DataFrame(mrows); M.to_csv("outputs/tables/arf_multistorm.csv", index=False, float_format="%.3f")
    B = pd.DataFrame(rows); C = pd.DataFrame(crow)
    B.to_csv("outputs/tables/arf_wrf_by_area.csv", index=False, float_format="%.3f")
    C.to_csv("outputs/tables/arf_era5_cells.csv", index=False)

    # ---- ERA5-cell ARF: control runs, heavy cell-events, ratio of averages + event spread
    Ch = C[(C.kind == "control") & C.heavy]
    A_cell = float(C.area_km2.median())
    summ = {"era5_cell_area_km2_median": A_cell, "heavy_thresholds_mm": THR, "spinup_excluded_h": SPINUP_H,
            "feh": {}, "wrf_control": {}, "wrf_2009_ensemble": {}, "decomposition_daily": {}}
    for D in DUR_H:
        summ["feh"][f"{D}h"] = round(float(feh_arf(A_cell, D)), 3)
        d = Ch[Ch.D_h == D]
        if len(d):
            ev = d.groupby("run").apply(lambda g: g.areal_max_mm.sum() / g.point_max_mean_mm.sum())
            summ["wrf_control"][f"{D}h"] = dict(arf_pooled=round(float(d.areal_max_mm.sum() / d.point_max_mean_mm.sum()), 3),
                                                 events=int(ev.size), cell_events=int(len(d)),
                                                 event_min=round(float(ev.min()), 3), event_max=round(float(ev.max()), 3))
        e = C[(C.kind == "2009 ensemble") & C.heavy & (C.D_h == D)]
        if len(e):
            mem = e.groupby("run").apply(lambda g: g.areal_max_mm.sum() / g.point_max_mean_mm.sum())
            summ["wrf_2009_ensemble"][f"{D}h"] = dict(members=int(mem.size), min=round(float(mem.min()), 3), max=round(float(mem.max()), 3))
        mc = M[(M.D_h == D) & M.area.str.startswith("c")]
        if len(mc):
            summ.setdefault("wrf_multistorm_cells", {})[f"{D}h"] = dict(cells=int(len(mc)), arf_mean=round(float(mc.arf.mean()), 3),
                                                                        min=round(float(mc.arf.min()), 3), max=round(float(mc.arf.max()), 3))

    # ---- decomposition of the daily gauge/ERA5 factor
    # event-based WRF ARFs tend to 1 for long durations (one storm per event, so point maxima coincide in
    # time); the annual-maximum definition behind the gauge/ERA5 factor is matched by the multi-storm ARF.
    arf_d = {"FEH": summ["feh"]["24h"], "WRF": summ.get("wrf_multistorm_cells", {}).get("24h", {}).get("arf_mean")}
    for side, (r, lo_, hi_) in RATIO.items():
        summ["decomposition_daily"][side] = {
            src: dict(scale_factor_1_over_ARF=round(1 / a, 3), residual_ERA5_bias=round(r * a, 3),
                      residual_CI90=[round(lo_ * a, 2), round(hi_ * a, 2)],
                      share_of_log_gap_explained_by_scale=round(float(np.log(1 / a) / np.log(r)), 2))
            for src, a in arf_d.items() if a}
    json.dump(summ, open("outputs/tables/arf_summary.json", "w"), indent=2)

    # ---- figure
    fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
    Aa = np.logspace(0, np.log10(800), 60); cols = plt.cm.viridis(np.linspace(0, 0.9, len(DUR_H)))
    Bc = B[B.kind == "control"]
    for c, D in zip(cols, DUR_H):
        ax[0].plot(Aa, feh_arf(Aa, D), color=c, lw=1.5, ls="--")
        mb = M[(M.D_h == D) & M.area.str.contains("block")].sort_values("area_km2")
        ax[0].plot(mb.area_km2, mb.arf, "o-", color=c, label=f"{D} h")
    ax[0].set_xscale("log"); ax[0].set_ylim(0.3, 1.02); ax[0].set_xlabel("area (km²)"); ax[0].set_ylabel("ARF")
    ax[0].set_title("ARF by area: WRF 1 km, six storms (dots) vs FEH (dashed)"); ax[0].legend(title="duration", fontsize=8)
    ax[0].axvline(A_cell, color="grey", lw=0.8); ax[0].text(A_cell * 0.95, 0.33, "ERA5 cell", ha="right", fontsize=8, color="grey")
    x = np.arange(len(DUR_H)); w = 0.35
    w = 0.27; ms = summ.get("wrf_multistorm_cells", {})
    feh = [summ["feh"][f"{D}h"] for D in DUR_H]
    ev = [summ["wrf_control"].get(f"{D}h", {}).get("arf_pooled", np.nan) for D in DUR_H]
    mu = [ms.get(f"{D}h", {}).get("arf_mean", np.nan) for D in DUR_H]
    ax[1].bar(x - w, feh, w, color="#c9ccd6", label="FEH (UK gauge networks)")
    ax[1].bar(x, mu, w, color="#1f6fe0", label="WRF 1 km, six storms pooled")
    ax[1].bar(x + w, ev, w, color="#9db8e8", label="WRF 1 km, single storm (upper bound)")
    ax[1].set_xticks(x); ax[1].set_xticklabels([f"{D} h" for D in DUR_H]); ax[1].set_ylim(0, 1.05)
    ax[1].set_title(f"ARF for an ERA5 cell (~{A_cell:.0f} km²), mean of 32 cells"); ax[1].legend(fontsize=8)
    labels, tot, sc = [], [], []
    for side in RATIO:
        for src in ("FEH", "WRF"):
            d = summ["decomposition_daily"][side].get(src)
            if d: labels.append(f"{side.split()[0]}\n{src}"); tot.append(RATIO[side][0]); sc.append(d["scale_factor_1_over_ARF"])
    xi = np.arange(len(labels))
    ax[2].bar(xi, sc, color="#e8a13a", label="point vs cell (1/ARF)")
    ax[2].bar(xi, np.array(tot) - np.array(sc), bottom=sc, color="#14213d", label="ERA5 error (residual)")
    for i, t in enumerate(tot): ax[2].text(i, t + 0.02, f"{t:.2f}×", ha="center", fontsize=9)
    ax[2].axhline(1, color="grey", lw=0.8); ax[2].set_ylim(0, 2.0); ax[2].set_xticks(xi); ax[2].set_xticklabels(labels, fontsize=8)
    ax[2].set_title("Daily gauge/ERA5 factor: scale vs ERA5 error"); ax[2].legend(fontsize=8, loc="lower right")
    fig.tight_layout(); fig.savefig("outputs/figures/areal_reduction.png", dpi=150)
    print(json.dumps(summ, indent=2))
