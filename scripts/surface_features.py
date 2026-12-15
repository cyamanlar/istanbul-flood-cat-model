"""
Surface features per CERRA-Land cell over Istanbul (v0.9, Maronga step 3: surface water)

For every 0.05 deg CERRA-Land land cell whose centre lies in Istanbul province:
  * ESA WorldCover 2021 (10 m): share of built-up, tree cover, grassland/cropland, water
  * GHSL GHS-BUILT-S 2020 (~100 m): built-up surface share; GHS-POP 2020: residents per km2
  * Copernicus DEM (output_hh.tif west of 29.3E, GLO-30 tiles east of it), averaged to 3 arcsec (~90 m):
    mean elevation, mean slope, share of land in closed depressions deeper than 0.5 m (priority-flood
    fill, Barnes et al. 2014) and mean depression depth; share of low-lying land (more than 5 m below the
    mean within about 1 km)
Inputs: data/external/surface/* (scripts/download_surface_data.py), data/external/output_hh.tif,
        data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc, data/raw/istanbul_districts_geoboundaries.geojson
Cells: CERRA land cells with at least 30 % of their area in the province, named after the district
with the largest share. Depressions under WorldCover water (lakes, reservoirs) are not counted.
Output: outputs/tables/surface_features.csv, outputs/figures/surface_features.png
"""
import heapq, json, os, time, warnings
import numpy as np, pandas as pd, xarray as xr, rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from scipy import ndimage
from shapely.geometry import shape, box
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
t0 = time.time()
S = "data/external/surface/"
W, E, SO, N = 27.90, 29.95, 40.80, 41.60
D = 0.05

# CERRA cells inside the province
c = xr.open_dataset("data/hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc")
lat, lon = c.lat.values, c.lon.values
land = np.isfinite(c.tp.isel(time=slice(0, 60)).values).any(0)
gj = json.load(open("data/raw/istanbul_districts_geoboundaries.geojson", encoding="utf-8"))
polys = [(f["properties"].get("shapeName"), shape(f["geometry"])) for f in gj["features"]]
rows = []
for i, la in enumerate(lat):
    for j, lo in enumerate(lon):
        if not land[i, j] or not (W <= lo <= E and SO <= la <= N):
            continue
        b = box(lo - D / 2, la - D / 2, lo + D / 2, la + D / 2)
        ov = {n: p.intersection(b).area for n, p in polys if p.intersects(b)}
        if ov and sum(ov.values()) / b.area >= 0.3:              # at least 30 % of the cell in the province
            rows.append(dict(i=i, j=j, lat=round(float(la), 3), lon=round(float(lo), 3), district=max(ov, key=ov.get),
                             province_share=round(sum(ov.values()) / b.area, 3)))
cells = pd.DataFrame(rows)
print(f"{len(cells)} CERRA land cells in the province, {time.time() - t0:.0f}s", flush=True)


def block_stats(arr, a_lat0, a_lon0, res, fn):
    """Apply fn to the pixels of arr (north-up, top-left at a_lat0/a_lon0) inside each CERRA cell."""
    out = []
    for r in cells.itertuples():
        r0 = int(round((a_lat0 - (r.lat + D / 2)) / res)); r1 = int(round((a_lat0 - (r.lat - D / 2)) / res))
        c0 = int(round(((r.lon - D / 2) - a_lon0) / res)); c1 = int(round(((r.lon + D / 2) - a_lon0) / res))
        out.append(fn(arr[max(r0, 0):r1, max(c0, 0):c1]))
    return np.array(out)


# WorldCover classes (10 built-up = 50, tree 10, grass 30, crop 40, water 80)
with rasterio.open(S + "ESA_WorldCover_10m_2021_v200_N39E027_Map.tif") as r:
    win = from_bounds(W - D, SO - D, E + D, N + D, r.transform)
    wc = r.read(1, window=win); tr = r.window_transform(win)
res = tr.a
for k, cls in (("wc_built", [50]), ("wc_tree", [10]), ("wc_open", [20, 30, 40, 60]), ("wc_water", [80, 90, 95])):
    cells[k] = block_stats(wc, tr.f, tr.c, res, lambda a, cls=cls: np.isin(a, cls).mean() if a.size else np.nan)
h10, w10 = wc.shape[0] // 10, wc.shape[1] // 10
water90 = np.isin(wc[:h10 * 10, :w10 * 10], [80, 90]).reshape(h10, 10, w10, 10).mean((1, 3)) > 0.5
del wc
print(f"WorldCover done, {time.time() - t0:.0f}s", flush=True)

for key, fname, how in (("ghsl_built_share", "GHS_BUILT_S_E2020_GLOBE_R2023A_4326_3ss_V1_0_R5_C21.tif", "share"),
                        ("pop_per_km2", "GHS_POP_E2020_GLOBE_R2023A_4326_3ss_V1_0_R5_C21.tif", "density")):
    with rasterio.open(S + fname) as r:
        win = from_bounds(W - D, SO - D, E + D, N + D, r.transform)
        a = r.read(1, window=win).astype("float64"); tr = r.window_transform(win); nod = r.nodata
    if nod is not None:
        a[a == nod] = np.nan
    a = np.where(a < 0, np.nan, a)
    cell_km2 = (D * 111.32) * (D * 111.32 * np.cos(np.radians(cells.lat.values)))
    tot = block_stats(a, tr.f, tr.c, tr.a, lambda x: np.nansum(x))
    cells[key] = tot / (cell_km2 * 1e6) if how == "share" else tot / cell_km2
print(f"GHSL done, {time.time() - t0:.0f}s", flush=True)

# DEM at 3 arcsec over the box
R3 = 1 / 1200
nx, ny = int(round((E + D - (W - D)) / R3)), int(round((N + D - (SO - D)) / R3))
dst_tr = from_origin(W - D, N + D, R3, R3)
dem = np.full((ny, nx), np.nan, "float32")
for f in ("data/external/output_hh.tif", S + "Copernicus_DSM_COG_10_N40_00_E029_00_DEM.tif", S + "Copernicus_DSM_COG_10_N41_00_E029_00_DEM.tif"):
    tmp = np.full((ny, nx), np.nan, "float32")
    with rasterio.open(f) as r:
        reproject(rasterio.band(r, 1), tmp, dst_transform=dst_tr, dst_crs="EPSG:4326", dst_nodata=np.nan,
                  resampling=Resampling.average, src_nodata=r.nodata)
    dem = np.where(np.isnan(dem), tmp, dem)
sea = ~np.isfinite(dem) | (dem <= 0.5)
z = np.where(sea, 0, dem).astype("float64")
print(f"DEM {dem.shape}, {np.isfinite(dem).mean():.2f} covered, {time.time() - t0:.0f}s", flush=True)

# priority-flood depression filling (Barnes et al. 2014), seeded at the sea and the box edge
filled = z.copy(); done = np.zeros(z.shape, bool); pq = []
seed = sea.copy(); seed[0, :] = seed[-1, :] = seed[:, 0] = seed[:, -1] = True
for r_, c_ in zip(*np.nonzero(seed & ~sea | (sea & ndimage.binary_dilation(~sea)))):
    heapq.heappush(pq, (filled[r_, c_], r_, c_)); done[r_, c_] = True
done |= sea
NB = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
H, Wd = z.shape
while pq:
    e, r_, c_ = heapq.heappop(pq)
    for dr, dc in NB:
        rr, cc = r_ + dr, c_ + dc
        if 0 <= rr < H and 0 <= cc < Wd and not done[rr, cc]:
            done[rr, cc] = True
            if filled[rr, cc] < e:
                filled[rr, cc] = e
            heapq.heappush(pq, (filled[rr, cc], rr, cc))
depth = np.where(sea, 0, filled - z)
wm = np.zeros_like(sea); hh, ww = min(water90.shape[0], H), min(water90.shape[1], Wd); wm[:hh, :ww] = water90[:hh, :ww]
depth = np.where(wm, 0, depth)                                   # lakes and reservoirs are not surface-water sinks
print(f"depressions filled, {time.time() - t0:.0f}s", flush=True)
dy = 111320 * R3; dx = dy * np.cos(np.radians(41.1))
gy, gx = np.gradient(z, dy, dx)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
low = (z - ndimage.uniform_filter(z, 11)) < -5                 # >5 m below the ~1 km mean
landm = ~sea
lat0 = N + D; lon0 = W - D
cells["elev_m"] = block_stats(np.where(landm, z, np.nan), lat0, lon0, R3, lambda a: np.nanmean(a))
cells["slope_deg"] = block_stats(np.where(landm, slope, np.nan), lat0, lon0, R3, lambda a: np.nanmean(a))
cells["sink_share"] = block_stats(np.where(landm, depth > 0.5, np.nan), lat0, lon0, R3, lambda a: np.nanmean(a))
cells["sink_depth_m"] = block_stats(np.where(landm, depth, np.nan), lat0, lon0, R3, lambda a: np.nanmean(a))
cells["low_share"] = block_stats(np.where(landm, low, np.nan), lat0, lon0, R3, lambda a: np.nanmean(a))
cells["land_share"] = block_stats(landm.astype(float), lat0, lon0, R3, lambda a: a.mean())
cells = cells.round(4)
cells.to_csv("outputs/tables/surface_features.csv", index=False)
print(cells.describe().T[["mean", "min", "max"]].round(3).to_string())
print(cells[["wc_built", "ghsl_built_share", "pop_per_km2", "slope_deg", "sink_share", "low_share"]].corr(method="spearman").round(2).to_string())

F = ["wc_built", "ghsl_built_share", "pop_per_km2", "elev_m", "slope_deg", "sink_share"]
fig, ax = plt.subplots(2, 3, figsize=(18, 8)); ax = ax.ravel()
for a, f in zip(ax, F):
    v = cells[f].values; v = np.log10(v + 1) if f == "pop_per_km2" else v
    sc = a.scatter(cells.lon, cells.lat, c=v, s=34, marker="s", cmap="viridis")
    plt.colorbar(sc, ax=a, shrink=0.8); a.set_title(f + (" (log10)" if f == "pop_per_km2" else ""), fontsize=10); a.set_aspect(1 / np.cos(np.radians(41.1)))
plt.tight_layout(); plt.savefig("outputs/figures/surface_features.png", dpi=110)
print(f"done {time.time() - t0:.0f}s")
