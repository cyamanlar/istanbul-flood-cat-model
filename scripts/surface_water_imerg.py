"""
Surface water with sub-daily rainfall: does IMERG intensity explain reported floods better than daily totals?
(v0.9, follow-up to scripts/surface_water_ml.py)

Same reports and cells as surface_water_ml.py (Groundsource, localised to <= 50 km2, nearest CERRA-Land
cell in the province), period 2001-2023 (IMERG V06 only; scripts/download_imerg.py). Each CERRA cell reads
the IMERG 0.1 deg cell that contains it. Rain metrics for report day t (local dates, so the UTC days t-1
and t are both searched, as CERRA's window is for the daily total):
  cerra_daily   CERRA-Land 24 h total (max of the windows ending on t and t+1)
  imerg_daily   IMERG 24 h total             imerg_max3h   largest 3 h total
  imerg_max1h   largest 1 h total            imerg_max30   largest half-hour rate (mm/h)
For each metric:
  1. skill: ROC AUC of the metric for report cell-days (cells with >= 15 report days) and for city report
     days (city maximum of the metric);
  2. shape: pooled report rate by metric decile (wet days) - a drainage threshold would show as a step;
  3. per-cell threshold: hinge-logistic model as in surface_water_ml.py, grid scaled to the metric
     (10th to 99.5th percentile of wet cell-days); share of cells whose threshold sits on the lower bound;
  4. surface controls: wet/dry report-rate ratio per cell (top 2 % of the metric vs below its median),
     variance ratio to sampling noise, and spatial-block CV R2 of gradient boosting on surface features.
Outputs: outputs/tables/surface_water_imerg.json, outputs/figures/surface_water_imerg.png
"""
import json, os, time, warnings
import numpy as np, pandas as pd, xarray as xr
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
t0 = time.time()
MIN_DAYS = 15
days = pd.date_range("2001-01-02", "2023-12-30")

cells = pd.read_csv("outputs/tables/surface_features.csv")
c = xr.open_dataset("data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc")
cd = pd.Index(pd.to_datetime(c.time.values))
P = np.nan_to_num(c.tp.transpose("time", "lat", "lon").values[:, cells.i.values, cells.j.values].astype("float64"))
M = {"cerra_daily": np.maximum(P[cd.get_indexer(days)], P[cd.get_indexer(days + pd.Timedelta(days=1))])}

im = xr.open_dataset("data/hazard/imerg/imerg_daily_istanbul.nc")
it = pd.DatetimeIndex(im.time.values); im = im.isel(time=np.where(~it.duplicated(keep="first"))[0])
it = pd.DatetimeIndex(im.time.values)
ii = np.abs(im.lat.values[None, :] - cells.lat.values[:, None]).argmin(1)
jj = np.abs(im.lon.values[None, :] - cells.lon.values[:, None]).argmin(1)
k0, k1 = it.get_indexer(days - pd.Timedelta(days=1)), it.get_indexer(days)
assert (k0 >= 0).all() and (k1 >= 0).all(), "IMERG days missing"
for name, var in (("imerg_daily", "total_mm"), ("imerg_max3h", "max3h_mm"), ("imerg_max1h", "max1h_mm"), ("imerg_max30", "max30_mmh")):
    a = np.nan_to_num(im[var].values[:, ii, jj].astype("float64"))
    M[name] = np.maximum(a[k0], a[k1])
print(f"rain metrics ready, {time.time() - t0:.0f}s", flush=True)

g = pd.read_parquet("data/external/groundsource/groundsource_enriched.parquet",
                    columns=["latitude", "longitude", "area_km2", "start_date", "end_date"])
g = g[g.latitude.between(40.75, 41.65) & g.longitude.between(27.85, 30.0) & (g.area_km2 <= 50)].copy()
d2 = (g.latitude.values[:, None] - cells.lat.values[None]) ** 2 + ((g.longitude.values[:, None] - cells.lon.values[None]) * 0.75) ** 2
g["cell"] = d2.argmin(1); g = g[np.sqrt(d2.min(1)) <= 0.06]
Y = np.zeros((len(days), len(cells)), bool); di = pd.Index(days)
for r in g.itertuples():
    s, e = pd.Timestamp(r.start_date), pd.Timestamp(r.end_date)
    idx = di.get_indexer(pd.date_range(s, min(e, s + pd.Timedelta(days=2))))
    Y[idx[idx >= 0], r.cell] = True
n_rep = Y.sum(0); sel = n_rep >= MIN_DAYS
print(f"{int(Y.any(1).sum())} report days 2001-2023, {int(sel.sum())} cells with >= {MIN_DAYS}", flush=True)


def fit_hinge(r, y, grid):
    X = np.maximum(0, r[None, :] - grid[:, None])
    a = np.full(len(grid), np.log(y.mean() / (1 - y.mean()))); s = np.zeros(len(grid))
    for _ in range(25):
        eta = np.clip(a[:, None] + s[:, None] * X, -30, 30); p = 1 / (1 + np.exp(-eta))
        gA = (y - p).sum(1); gS = ((y - p) * X).sum(1)
        v = p * (1 - p); hAA = v.sum(1) + 1e-9; hAS = (v * X).sum(1); hSS = (v * X * X).sum(1) + 1e-9
        det = hAA * hSS - hAS ** 2
        a += (hSS * gA - hAS * gS) / det; s += (hAA * gS - hAS * gA) / det
        s = np.clip(s, 0, 5)
    eta = np.clip(a[:, None] + s[:, None] * X, -30, 30); p = 1 / (1 + np.exp(-eta))
    ll = (y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12)).sum(1)
    return grid[int(ll.argmax())], ll


F = ["wc_built", "wc_tree", "wc_water", "ghsl_built_share", "elev_m", "slope_deg", "sink_share", "sink_depth_m", "low_share"]
cs = cells[sel].reset_index(drop=True)
grp = (np.floor(cs.lat / 0.15) * 100 + np.floor(cs.lon / 0.15)).astype(int)
r2 = lambda yy, pp: 1 - ((yy - pp) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()
res, curves = {}, {}
for name, R in M.items():
    Rs, Ys = R[:, sel], Y[:, sel]
    auc_cell = roc_auc_score(Ys.ravel(), Rs.ravel())
    auc_city = roc_auc_score(Y.any(1), R.max(1))
    wet = Rs[Rs > 0.5]
    edges = np.unique(np.r_[0, 0.5, np.percentile(wet, np.arange(10, 100, 10)), np.percentile(wet, [99]), Rs.max() + 1])
    b = np.digitize(Rs.ravel(), edges) - 1
    rate = pd.Series(Ys.ravel()).groupby(b).mean(); mid = pd.Series(Rs.ravel()).groupby(b).median()
    curves[name] = (mid.values, rate.values / rate.iloc[0])
    grid = np.linspace(np.percentile(wet, 10), np.percentile(wet, 99.5), 33)
    Ts, rr = [], []
    for k in range(Rs.shape[1]):
        r, y = Rs[:, k], Ys[:, k].astype(float)
        T, ll = fit_hinge(r, y, grid); Ts.append(T)
        hi, lo = r >= np.percentile(r, 98), r < np.percentile(r, 50)
        a_, b_ = y[hi].sum() + .5, y[lo].sum() + .5
        rr.append((np.log(a_ / hi.sum()) - np.log(b_ / lo.sum()), np.sqrt(1 / a_ + 1 / b_)))
    Ts = np.array(Ts); rr = np.array(rr)
    pr = cross_val_predict(HistGradientBoostingRegressor(max_depth=2, learning_rate=0.05, max_iter=150, min_samples_leaf=4, l2_regularization=1.0),
                           cs[F].values, rr[:, 0], cv=GroupKFold(min(5, grp.nunique())), groups=grp)
    res[name] = dict(auc_cell_days=round(float(auc_cell), 3), auc_city_days=round(float(auc_city), 3),
                     rate_ratio_top_decile_vs_dry=round(float(rate.iloc[-2] / rate.iloc[0]), 1),
                     threshold_grid=[round(float(grid[0]), 1), round(float(grid[-1]), 1)],
                     cells_threshold_at_lower_bound=int((Ts <= grid[0]).sum()), cells=int(sel.sum()),
                     threshold_median=round(float(np.median(Ts)), 1),
                     wet_dry_ratio=dict(mean=round(float(np.exp(rr[:, 0].mean())), 1),
                                        variance_ratio_to_noise=round(float(rr[:, 0].var() / (rr[:, 1] ** 2).mean()), 2),
                                        spearman_built=round(float(stats.spearmanr(cs.wc_built, rr[:, 0])[0]), 2),
                                        spearman_sink=round(float(stats.spearmanr(cs.sink_share, rr[:, 0])[0]), 2),
                                        cv_r2_gbm=round(float(r2(rr[:, 0], pr)), 3)))
    print(name, res[name], f"{time.time() - t0:.0f}s", flush=True)

summ = dict(period="2001-2023 (IMERG V06)", report_days=int(Y.any(1).sum()), cells_with_15_report_days=int(sel.sum()),
            metrics=res, imerg_duplicate_days_dropped=int(len(pd.DatetimeIndex(xr.open_dataset("data/hazard/imerg/imerg_daily_istanbul.nc").time.values)) - len(it)))
json.dump(summ, open("outputs/tables/surface_water_imerg.json", "w"), indent=2)

lab = {"cerra_daily": "CERRA-Land daily", "imerg_daily": "IMERG daily", "imerg_max3h": "IMERG max 3 h",
       "imerg_max1h": "IMERG max 1 h", "imerg_max30": "IMERG max 30 min (mm/h)"}
fig, ax = plt.subplots(1, 2, figsize=(15, 5.2))
for name, (x, y) in curves.items():
    ax[0].plot(np.arange(len(y)), y, "o-", label=lab[name], lw=1.6, ms=4)
ax[0].set_yscale("log"); ax[0].set_xlabel("rain class (dry, then wet-day deciles, top 1 %)"); ax[0].set_ylabel("report rate / dry-day rate")
ax[0].set_title("Report rate rises with rain: a step would mark a drainage threshold", fontsize=10); ax[0].legend(frameon=False, fontsize=8)
names = list(res)
ax[1].bar(np.arange(len(names)) - 0.2, [res[n]["auc_cell_days"] for n in names], 0.4, label="cell-days", color="#2f78d6")
ax[1].bar(np.arange(len(names)) + 0.2, [res[n]["auc_city_days"] for n in names], 0.4, label="city days", color="#e0a02b")
ax[1].set_xticks(range(len(names))); ax[1].set_xticklabels([lab[n] for n in names], rotation=20, fontsize=8)
ax[1].set_ylim(0.5, 1); ax[1].set_ylabel("ROC AUC for reported floods"); ax[1].legend(frameon=False)
ax[1].set_title("Which rain measure separates flood days best?", fontsize=10)
for a in ax:
    a.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig("outputs/figures/surface_water_imerg.png", dpi=110)
print(f"done {time.time() - t0:.0f}s")
