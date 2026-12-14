"""
Data for the simulator's Validation and Scale (ARF) tabs -> docs/simulator/validation_data.json,
also embedded in docs/simulator/index.html between /*VAL_DATA*/ markers.

    python scripts/groundsource_validation.py && python scripts/groundsource_districts.py \
      && python scripts/areal_reduction.py && python scripts/build_validation_data.py

Sources (all produced by scripts in this repository):
  outputs/tables/groundsource_istanbul_days.csv    rain on reported flood days (v0.6)
  outputs/tables/groundsource_districts.csv        reported flood days by district (v0.6)
  data/raw/istanbul_districts_geoboundaries.geojson district outlines (geoBoundaries, CC BY 4.0)
  outputs/tables/arf_multistorm.csv, arf_summary.json  areal reduction factors (v0.7)
  outputs/tables/cerra_land_summary.json  CERRA-Land vs dam gauges (v0.8)
  outputs/tables/sst_losses.json          storm transposition losses (v0.9)
  outputs/tables/bias_zonal_factors.csv            zonal factors and year-block intervals (v0.7.1)
"""
import json, os, re, sys, unicodedata
import numpy as np, pandas as pd
from shapely.geometry import shape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT); sys.path.insert(0, ROOT)

def norm(x):
    x = x.replace("ı", "i").replace("İ", "I")
    return unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower().replace(" ", "")

# ---- rain on reported flood days (days with >= 3 reports, gauge years, rain on the day or the day before)
D = pd.read_csv("outputs/tables/groundsource_istanbul_days.csv", parse_dates=["date"])
D = D[D.gauge_max.notna()]
fl = D.reports >= 3
thr = list(range(10, 85, 5))
gs = dict(period=f"{D.date.dt.year.min()}-{D.date.dt.year.max()}", flood_days=int(fl.sum()), other_days=int((~fl).sum()),
          thresholds=thr,
          hit_gauge=[round(float((D.gauge_max_2d[fl] >= t).mean()), 3) for t in thr],
          hit_era5=[round(float((D.era5_max_2d[fl] >= t).mean()), 3) for t in thr],
          false_gauge=[round(float((D.gauge_max_2d[~fl] >= t).mean()), 4) for t in thr],
          false_era5=[round(float((D.era5_max_2d[~fl] >= t).mean()), 4) for t in thr])
s = json.load(open("outputs/tables/groundsource_summary.json"))
gs["auc_gauge"] = s["auc_3plus_reports_Dam gauges"]; gs["auc_era5"] = s["auc_3plus_reports_ERA5 (gauge years)"]
gs["median_gauge"] = s["median_rain_flood_days_3plus_reports_Dam gauges"]; gs["median_era5"] = s["median_rain_flood_days_3plus_reports_ERA5 (gauge years)"]
assert abs(gs["hit_gauge"][thr.index(40)] - 0.285) < 0.01 and abs(gs["hit_era5"][thr.index(40)] - 0.064) < 0.01, "flood-day shares changed"

# ---- districts
T = pd.read_csv("outputs/tables/groundsource_districts.csv", index_col=0)
sd = json.load(open("outputs/tables/groundsource_districts_summary.json"))
g = json.load(open("data/raw/istanbul_districts_geoboundaries.geojson", encoding="utf-8"))
dist = []
for f in g["features"]:
    name = f["properties"]["district"]; geom = shape(f["geometry"]).simplify(0.003, preserve_topology=True)
    polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    rings = [[[round(x, 3), round(y, 3)] for x, y in p.exterior.coords] for p in polys if p.area > 1e-5]
    r = T.loc[name]
    dist.append(dict(name=f["properties"]["shapeName"].replace("Prince Islands", "Adalar"), key=norm(name), rings=rings,
                     flood_days=int(r.flood_days), per100=float(r.flood_days_per_100km2),
                     aal_pm=None if pd.isna(r.model_AAL_per_mille) else float(r.model_AAL_per_mille)))
assert len(dist) == 39

# ---- areal reduction
M = pd.read_csv("outputs/tables/arf_multistorm.csv")
blk = M[M.area.str.contains("block")]
durs = sorted(blk.D_h.unique().tolist()); areas = sorted(blk.area_km2.unique().tolist())
grid = [[round(float(blk[(blk.D_h == d) & (blk.area_km2 == a)].arf.iloc[0]), 3) for a in areas] for d in durs]
A = json.load(open("outputs/tables/arf_summary.json"))
Z = pd.read_csv("outputs/tables/bias_zonal_factors.csv").set_index("zone")
dec = {}
for side, key in (("europe", "European side"), ("asia", "Asian side")):
    d = A["decomposition_daily"][key]["FEH"]
    dec[side] = dict(factor=float(Z.loc[side, "factor"]), ci=[float(Z.loc[side, "yearblock_p05"]), float(Z.loc[side, "yearblock_p95"])],
                     scale=d["scale_factor_1_over_ARF"], residual=d["residual_ERA5_bias"], residual_ci=d["residual_CI90"])
arf = dict(durations=durs, areas=areas, wrf_block=grid, era5_cell_km2=A["era5_cell_area_km2_median"],
           wrf_cell={k: v["arf_mean"] for k, v in A["wrf_multistorm_cells"].items()}, feh_cell=A["feh"], decomposition=dec)

# full-model ensemble (40 runs over every uncertain input) - scripts/epistemic_uncertainty.py
E = pd.read_csv("outputs/tables/epistemic_uncertainty_summary.csv", index_col=0)
ens = {k: [float(E.loc[k, c]) for c in ("P5", "P50", "P95")] for k in ("AAL_m", "L200_m", "TVaR995_m")}
assert abs(ens["L200_m"][1] - 34) < 1, "ensemble median 1-in-200 loss should be about EUR 34 m"

# building-level module (run_building_level.py, catchment ARF = FEH)
B = json.load(open("outputs/building_level/summary.json"))
v9 = B["validation_2009"]
pts = pd.read_csv("outputs/building_level/validation_2009_pointwise.csv")
bl = dict(n=B["n_buildings"], tiv_bn=round(B["TIV_EUR"] / 1e9, 1), can_flood=B["buildings_can_flood"],
          aal_m=round(B["AAL_EUR"] / 1e6, 1), pml_m={k: round(v / 1e6) for k, v in B["PML_EUR_by_RP"].items()},
          arf={k: round(json.load(open(f"outputs/building_level/{f}.json"))["AAL_EUR"] / 1e6, 1)
               for k, f in (("none", "summary_arf_none"), ("feh", "summary"), ("wrf", "summary_arf_wrf"))},
          points=[dict(loc=r.location, obs=r.observed_depth_m, med=r.model_median_m, p90=r.model_p90_m, n=int(r.n_flooded_buildings_1km))
                  for r in pts.itertuples()],
          mae=v9["pointwise_model_median_m_MAE"], bias=v9["pointwise_model_median_m_bias"],
          flooded_2009=v9["all_flooded_buildings"], loss_2009_m=round(v9["event_loss_eur"] / 1e6),
          reported_usd_m=[round(x / 1e6) for x in v9["reported_economic_loss_2009_usd"]])
assert bl["n"] == 145978 and abs(bl["aal_m"] - 91.6) < 0.1, "building summary differs from the paper (v0.7)"

C = json.load(open("outputs/tables/cerra_land_summary.json"))
cerra = dict(period=C["period"], dam_years=C["dam_years"],
             eu=[C["factor_Europe_ERA5"], C["factor_Europe_CERRA"], *C["factor_Europe_CERRA_90ci"]],
             as_=[C["factor_Asia_ERA5"], C["factor_Asia_CERRA"], *C["factor_Asia_CERRA_90ci"]],
             share40=[C["flood_days_share_above_40mm_gauges"], C["flood_days_share_above_40mm_ERA5"], C["flood_days_share_above_40mm_CERRA"]],
             auc=[C["auc_3plus_reports_gauges"], C["auc_3plus_reports_ERA5"], C["auc_3plus_reports_CERRA"]],
             arf=[C["arf_24h_FEH_588km2"], C["arf_24h_0.25deg_CERRA_median"]])

T = json.load(open("outputs/tables/sst_losses.json"))["table"]
pick = [("current: ERA5 GEV x zonal factor, copula L=40 km", "cur40"), ("current: ERA5 GEV x zonal factor, copula L=66 km", "cur66"),
        ("SST CERRA, gauge correction: fixed", "sst_c"), ("SST hybrid, gauge correction: none", "hyb_n"),
        ("SST hybrid, gauge correction: fixed", "hyb_f"), ("SST hybrid, gauge correction: magnitude", "hyb_m")]
sst = [dict(k=k, aal=round(r["AAL"] / 1e6, 2), l100=round(r["L100"] / 1e6, 1), l200=round(r["L200"] / 1e6, 1), tvar=round(r["TVaR99_5"] / 1e6, 1))
       for h, k in pick for r in T if r["hazard"] == h and r["basis"] != "AEP"]
assert len(sst) == 6, "sst_losses.json rows missing"

V = dict(version="v0.9-dev", sst=sst, gs=gs, districts=dist, spearman=sd["spearman_flood_days_vs_model_AAL_per_mille"],
         reports_districts=sd["reports_localised_le_50km2_in_districts"], arf=arf, ens=ens, bl=bl, cerra=cerra)
js = json.dumps(V, separators=(",", ":"), ensure_ascii=False)
open("docs/simulator/validation_data.json", "w", encoding="utf-8").write(js)
p = "docs/simulator/index.html"; h = open(p, encoding="utf-8").read()
h2, n = re.subn(r"/\*VAL_DATA\*/.*?/\*VAL_DATA\*/", lambda m: "/*VAL_DATA*/" + js + "/*VAL_DATA*/", h, flags=re.S)
assert n == 1, "VAL_DATA markers not found in index.html"
open(p, "w", encoding="utf-8").write(h2)
print("validation data", len(js), "bytes;", len(dist), "districts")
