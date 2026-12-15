"""
Effective drainage threshold from reported floods, and its surface controls (v0.9, Maronga step 3)

Stage 1 (per cell, no ML). Groundsource flood reports (news, 2001-2025, localised to <= 50 km2) are put
on the nearest CERRA-Land cell in the province. For each cell with enough report days a hinge-logistic
model is fitted to all days:
        logit P(report on day t) = a_c + s_c * max(0, R_t - T_c)
R_t is the CERRA-Land rain of day t (max of the windows ending on t and t+1, since CERRA stores a
06-06 UTC total on its end date). a_c absorbs how often floods are reported there at all (population,
media attention); T_c, the rain above which reports rise, is the cell's effective drainage threshold.
T_c is found by profile likelihood over 10-90 mm; a profile-likelihood interval (log-likelihood within 1.92 of the best, about 95 %) gives its spread; a likelihood-
ratio test against a rain-free model says whether the cell responds to rain at all.
Stage 2 (ML). Gradient boosting (and a linear baseline) maps T_c of the responsive cells to surface
features (scripts/surface_features.py), evaluated with spatial-block cross-validation, then predicts a
threshold for every cell. Population is left out on purpose: it measures reporting as much as runoff.
Result (15 Dec 2026): not identifiable. Report rates rise smoothly from 0.5 mm with no step, T sits at the
lower grid bound (10 mm) in 31 of 37 cells, and 17 % of report days have under 2 mm anywhere in the city.
A threshold-free measure, the wet/dry report rate ratio (>= 15 vs < 5 mm), differs between cells more than
noise (variance ratio 2.4) but is highest in rural cells and not predicted by surface features (spatial-block
CV R2 about 0). Both checks are written to surface_water_ml.json.
T is in CERRA-Land units; the gauge-scale threshold multiplies by the side's gauge factor (1.47 Europe,
1.04 Asia, scripts/stochastic_rescaling.py).
Outputs: outputs/tables/surface_water_thresholds.csv, surface_water_ml.json, outputs/figures/surface_water_ml.png
"""
import json, os, time, warnings
import numpy as np, pandas as pd, xarray as xr
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
t0 = time.time(); rng = np.random.default_rng(2026)
MIN_DAYS = 15; TGRID = np.arange(10, 90.1, 2.5)

cells = pd.read_csv("outputs/tables/surface_features.csv")
c = xr.open_dataset("data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc")
cd = pd.to_datetime(c.time.values)
P = c.tp.transpose("time", "lat", "lon").values[:, cells.i.values, cells.j.values].astype("float64")
P = np.nan_to_num(P)
days = pd.date_range("2001-01-01", "2025-12-30")
k0 = pd.Index(cd).get_indexer(days); k1 = pd.Index(cd).get_indexer(days + pd.Timedelta(days=1))
R = np.maximum(P[k0], P[k1])                                           # (n_days, n_cells)

g = pd.read_parquet("data/external/groundsource/groundsource_enriched.parquet",
                    columns=["latitude", "longitude", "area_km2", "start_date", "end_date"])
g = g[g.latitude.between(40.75, 41.65) & g.longitude.between(27.85, 30.0) & (g.area_km2 <= 50)].copy()
d2 = (g.latitude.values[:, None] - cells.lat.values[None]) ** 2 + ((g.longitude.values[:, None] - cells.lon.values[None]) * 0.75) ** 2
g["cell"] = d2.argmin(1); g = g[np.sqrt(d2.min(1)) <= 0.06]           # within about one cell
Y = np.zeros(R.shape, bool); di = pd.Index(days)
for r in g.itertuples():
    s, e = pd.Timestamp(r.start_date), pd.Timestamp(r.end_date)
    idx = di.get_indexer(pd.date_range(s, min(e, s + pd.Timedelta(days=2))))
    Y[idx[idx >= 0], r.cell] = True
n_rep = Y.sum(0)
print(f"{len(g)} localised reports on {len(cells)} cells; {Y.any(1).sum()} report days; "
      f"{(n_rep >= MIN_DAYS).sum()} cells with >= {MIN_DAYS} report days, {time.time() - t0:.0f}s", flush=True)


def fit_hinge(r, y, w=None):
    """Profile likelihood over TGRID; returns (T, a, s, loglik) at the best T and loglik of the rain-free model."""
    w = np.ones_like(r) if w is None else w
    X = np.maximum(0, r[None, :] - TGRID[:, None])                    # (nT, n)
    a = np.full(len(TGRID), np.log(max(y.mean(), 1e-4) / (1 - y.mean()))); s = np.zeros(len(TGRID))
    for _ in range(25):                                                # Newton, all T at once
        eta = np.clip(a[:, None] + s[:, None] * X, -30, 30); p = 1 / (1 + np.exp(-eta))
        gA = (w * (y - p)).sum(1); gS = (w * (y - p) * X).sum(1)
        v = w * p * (1 - p); hAA = v.sum(1) + 1e-9; hAS = (v * X).sum(1); hSS = (v * X * X).sum(1) + 1e-9
        det = hAA * hSS - hAS ** 2
        a += (hSS * gA - hAS * gS) / det; s += (hAA * gS - hAS * gA) / det
        s = np.clip(s, 0, 5)                                           # reports can only rise with rain
    eta = np.clip(a[:, None] + s[:, None] * X, -30, 30); p = 1 / (1 + np.exp(-eta))
    ll = (w * (y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12))).sum(1)
    b = int(ll.argmax()); p0 = np.average(y, weights=w)
    ll0 = (w * (y * np.log(p0) + (1 - y) * np.log(1 - p0))).sum()
    return TGRID[b], a[b], s[b], ll[b], ll0, ll


rows = []
for ci in np.where(n_rep >= MIN_DAYS)[0]:
    r, y = R[:, ci], Y[:, ci].astype(float)
    T, a, s, ll, ll0, prof = fit_hinge(r, y)
    lr = 2 * (ll - ll0); p_lr = stats.chi2.sf(lr, 2)                  # T and s added (conservative)
    inside = TGRID[prof >= ll - 1.92]
    rate_lo = y[r < 5].mean(); rate_hi = y[r >= 40].mean() if (r >= 40).sum() > 5 else np.nan
    rows.append(dict(cell=int(ci), report_days=int(y.sum()), T_mm=T, T_lo=float(inside.min()), T_hi=float(inside.max()),
                     slope=round(s, 3), LR=round(lr, 1), p_rain=p_lr, rate_dry=round(rate_lo, 5), rate_ge40=rate_hi))
fit = pd.DataFrame(rows)
fit["responsive"] = (fit.p_rain < 0.01) & (fit.slope > 0) & ((fit.T_hi - fit.T_lo) <= 40)
fit["T_at_lower_bound"] = fit.T_mm <= TGRID[0]

# threshold-free checks: pooled report rate by rain bin, and the wet/dry rate ratio per cell
sel = n_rep >= MIN_DAYS
bins = [0, 0.5, 2, 5, 10, 15, 20, 30, 40, 60, 200]
rb = pd.DataFrame({"b": pd.cut(R[:, sel].ravel(), bins, right=False), "y": Y[:, sel].ravel()}).groupby("b").y.agg(["mean", "count"])
rate_by_bin = {str(k): dict(rate=round(float(v["mean"]), 5), cell_days=int(v["count"])) for k, v in rb.iterrows()}
rr = []
for ci in np.where(sel)[0]:
    r, y = R[:, ci], Y[:, ci]; hi, lo = r >= 15, r < 5
    rr.append(dict(cell=int(ci), log_rr=np.log((y[hi].sum() + .5) / hi.sum()) - np.log((y[lo].sum() + .5) / lo.sum()),
                   se=np.sqrt(1 / (y[hi].sum() + .5) + 1 / (y[lo].sum() + .5))))
rr = pd.DataFrame(rr).merge(cells.reset_index().rename(columns={"index": "cell"}), on="cell")
city_max = R.max(1)[Y.any(1)]
print(f"stage 1: {len(fit)} cells fitted, {fit.responsive.sum()} responsive, {time.time() - t0:.0f}s", flush=True)

# stage 2: surface controls of T
F = ["wc_built", "wc_tree", "wc_water", "ghsl_built_share", "elev_m", "slope_deg", "sink_share", "sink_depth_m", "low_share"]
cells["block"] = (np.floor(cells.lat / 0.15) * 100 + np.floor(cells.lon / 0.15)).astype(int)
tr = fit[fit.responsive].merge(cells.reset_index().rename(columns={"index": "cell"}), on="cell")
X, y, grp = tr[F].values, tr.T_mm.values, tr.block.values
ml = {}
if len(tr) >= 12:
    nf = min(5, len(np.unique(grp)))
    cv = GroupKFold(nf)
    gbm = HistGradientBoostingRegressor(max_depth=2, learning_rate=0.05, max_iter=150, min_samples_leaf=4, l2_regularization=1.0)
    r2 = lambda yy, pp: 1 - ((yy - pp) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()
    pg = cross_val_predict(gbm, X, y, cv=cv, groups=grp); pl = cross_val_predict(LinearRegression(), X, y, cv=cv, groups=grp)
    ml = dict(n_cells=int(len(tr)), cv_folds=nf, cv_r2_gbm=round(r2(y, pg), 3), cv_r2_linear=round(r2(y, pl), 3),
              spearman_with_T={f: round(float(stats.spearmanr(tr[f], y)[0]), 2) for f in F})
    gbm.fit(X, y); cells["T_ml_mm"] = gbm.predict(cells[F].values)
else:
    cells["T_ml_mm"] = np.nan
m_, v_ = rr.log_rr.mean(), rr.log_rr.var()
gr = (np.floor(rr.lat / 0.15) * 100 + np.floor(rr.lon / 0.15)).astype(int)
r2f = lambda yy, pp: 1 - ((yy - pp) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()
pr = cross_val_predict(HistGradientBoostingRegressor(max_depth=2, learning_rate=0.05, max_iter=150, min_samples_leaf=4, l2_regularization=1.0),
                       rr[F].values, rr.log_rr.values, cv=GroupKFold(min(5, gr.nunique())), groups=gr)
rr_summary = dict(cells=int(len(rr)), mean_rate_ratio=round(float(np.exp(m_)), 1),
                  variance_ratio_to_noise=round(float(v_ / (rr.se ** 2).mean()), 2),
                  spearman_with_features={f: round(float(stats.spearmanr(rr[f], rr.log_rr)[0]), 2) for f in F},
                  cv_r2_gbm=round(float(r2f(rr.log_rr.values, pr)), 3))
out = cells.reset_index().rename(columns={"index": "cell"}).merge(fit, on="cell", how="left")
europe = out.lon < 29.0 + 0.4 * (out.lat - 41.0)
fac = np.where(europe, 1.468, 1.04)
out["T_gauge_scale_mm"] = (out.T_mm.where(out.responsive == True) * fac).round(1)
out["T_ml_gauge_scale_mm"] = (out.T_ml_mm * fac).round(1)
out.round(4).to_csv("outputs/tables/surface_water_thresholds.csv", index=False)
summ = dict(reports_localised=int(len(g)), report_days_any_cell=int(Y.any(1).sum()), cells=int(len(cells)), min_report_days=MIN_DAYS,
            cells_fitted=int(len(fit)), cells_responsive=int(fit.responsive.sum()),
            T_responsive_cerra_mm=dict(median=float(fit[fit.responsive].T_mm.median()) if fit.responsive.any() else None,
                                      p10=float(fit[fit.responsive].T_mm.quantile(.1)) if fit.responsive.any() else None,
                                      p90=float(fit[fit.responsive].T_mm.quantile(.9)) if fit.responsive.any() else None),
            T_gauge_scale_mm_median=float(out.T_gauge_scale_mm.median()) if out.T_gauge_scale_mm.notna().any() else None,
            model_drainage_capacity_mm=dict(prone=70, standard=140), ml=ml,
            cells_T_at_lower_bound=int(fit.T_at_lower_bound.sum()),
            report_days_city_max_rain_below_2mm=round(float((city_max < 2).mean()), 3),
            report_days_city_max_rain_below_10mm=round(float((city_max < 10).mean()), 3),
            pooled_report_rate_by_rain_bin=rate_by_bin, wet_dry_ratio=rr_summary)
json.dump(summ, open("outputs/tables/surface_water_ml.json", "w"), indent=2, default=float)
print(json.dumps(summ, indent=1, default=float))
print(fit.sort_values("report_days", ascending=False).merge(cells[["lat", "lon", "district"]].reset_index().rename(columns={"index": "cell"}), on="cell")
      [["district", "lat", "lon", "report_days", "T_mm", "T_lo", "T_hi", "slope", "LR", "responsive"]].head(25).to_string())

fig, ax = plt.subplots(1, 3, figsize=(20, 5.5))
asp = 1 / np.cos(np.radians(41.1))
sc = ax[0].scatter(out.lon, out.lat, c=np.log10(n_rep + 1), s=40, marker="s", cmap="Blues")
plt.colorbar(sc, ax=ax[0], shrink=.8); ax[0].set_title("Report days per cell (log10 of n+1), 2001–2025", fontsize=10)
m = out.responsive == True
ax[1].scatter(out.lon, out.lat, c="0.9", s=40, marker="s")
sc = ax[1].scatter(out.lon[m], out.lat[m], c=out.T_gauge_scale_mm[m], s=40, marker="s", cmap="magma_r", vmin=20, vmax=110)
plt.colorbar(sc, ax=ax[1], shrink=.8); ax[1].set_title("Stage 1: drainage threshold where reports allow (gauge scale, mm/day)", fontsize=10)
sc = ax[2].scatter(out.lon, out.lat, c=out.T_ml_gauge_scale_mm, s=40, marker="s", cmap="magma_r", vmin=20, vmax=110)
plt.colorbar(sc, ax=ax[2], shrink=.8); ax[2].set_title(f"Stage 2: ML from surface features (CV R² {ml.get('cv_r2_gbm', 'n/a')})", fontsize=10)
for a in ax:
    a.set_aspect(asp); a.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig("outputs/figures/surface_water_ml.png", dpi=110)
print(f"done {time.time() - t0:.0f}s")
