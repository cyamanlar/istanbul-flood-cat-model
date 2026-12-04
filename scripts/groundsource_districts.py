"""
Where do Istanbul's reported floods happen, and does the model point to the same districts? (v0.6, experimental)

Reports: Google Research Groundsource (CC BY 4.0, Zenodo DOI 10.5281/zenodo.18647054), enriched copy with
  polygon centroids (data/external/groundsource/groundsource_enriched.parquet; see data/README.md).
Districts: geoBoundaries Türkiye ADM2, simplified (CC BY 4.0), the 39 Istanbul districts, saved to
  data/raw/istanbul_districts_geoboundaries.geojson (downloaded once with --download).
Model: outputs/tables/district_risk_ranking.csv (portfolio AAL per mille by district, from run_model.py).

Each report is placed in the district containing its centroid. Reports describing large areas
(polygon > 50 km2, e.g. "Istanbul" as a whole) are left out of the district counts, as their centroid
says nothing about where the flooding was. Counted per district: reports, distinct flood days, and
flood days per 100 km2, 2009-2025.

Comparison: Spearman rank correlation between district flood days and the model's AAL per mille.
Reports follow news attention and population, so a high count partly means a dense, much-reported
district; flood days per km2 and the rank comparison are read with that in mind.

Outputs:
  outputs/tables/groundsource_districts.csv
  outputs/tables/groundsource_districts_summary.json
  outputs/figures/groundsource_districts.png
"""
import os, sys, json, unicodedata, subprocess
import numpy as np, pandas as pd
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.collections import PatchCollection

GB_URL = ("https://github.com/wmgeolab/geoBoundaries/raw/main/releaseData/gbOpen/TUR/ADM2/"
          "geoBoundaries-TUR-ADM2_simplified.geojson")
DIST_FILE = "data/raw/istanbul_districts_geoboundaries.geojson"
MAX_AREA = 50.0
Y0, Y1 = 2009, 2025

def norm(x):
    x = x.replace("ı", "i").replace("İ", "I")
    return unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower().replace(" ", "")

def districts():
    names = sorted(pd.read_csv("data/exposure/istanbul_portfolio_OED_location.csv").AreaName1.unique())
    want = {norm(n): n for n in names}; want["princeislands"] = "Adalar"
    if not os.path.exists(DIST_FILE) or "--download" in sys.argv:
        tmp = "/tmp/tur_adm2.geojson"
        subprocess.run(["curl", "-sSL", "-o", tmp, GB_URL], check=True)
        g = json.load(open(tmp)); keep = []
        for f in g["features"]:
            c = shape(f["geometry"]).centroid
            n = norm(f["properties"]["shapeName"])
            if 27.9 < c.x < 30.0 and 40.7 < c.y < 41.7 and n in want:
                f["properties"] = {"district": want[n], "shapeName": f["properties"]["shapeName"],
                                   "source": "geoBoundaries TUR ADM2 (CC BY 4.0)"}
                keep.append(f)
        json.dump({"type": "FeatureCollection", "features": keep}, open(DIST_FILE, "w"), ensure_ascii=False)
    g = json.load(open(DIST_FILE))
    assert len(g["features"]) == 39, len(g["features"])
    return [(f["properties"]["district"], shape(f["geometry"])) for f in g["features"]]

if __name__ == "__main__":
    os.makedirs("outputs/tables", exist_ok=True); os.makedirs("outputs/figures", exist_ok=True)
    D = districts()
    geoms = [g for _, g in D]; tree = STRtree(geoms)
    km2 = {n: g.area * (111.32 ** 2) * np.cos(np.radians(g.centroid.y)) for n, g in D}

    r = pd.read_parquet("data/external/groundsource/groundsource_enriched.parquet",
                        columns=["uuid", "start_date", "longitude", "latitude", "area_km2"])
    r = r[r.longitude.between(27.9, 30.0) & r.latitude.between(40.7, 41.7)].copy()
    r["date"] = pd.to_datetime(r.start_date); r = r[r.date.dt.year.between(Y0, Y1)]
    n_box = len(r); r = r[r.area_km2 <= MAX_AREA].copy()
    def which(lon, lat):
        p = Point(lon, lat)
        for i in tree.query(p):
            if geoms[i].contains(p): return D[i][0]
        return None
    r["district"] = [which(a, b) for a, b in zip(r.longitude, r.latitude)]
    r = r.dropna(subset=["district"])

    t = r.groupby("district").agg(reports=("uuid", "size"), flood_days=("date", "nunique"))
    t = t.reindex([n for n, _ in D], fill_value=0)
    t["area_km2"] = pd.Series(km2).round(1)
    t["flood_days_per_100km2"] = (100 * t.flood_days / t.area_km2).round(2)
    m = pd.read_csv("outputs/tables/district_risk_ranking.csv", index_col=0)
    m.index = [norm(i) for i in m.index]
    t["model_AAL_per_mille"] = [m.AAL_per_mille.get(norm(n), np.nan) for n in t.index]
    t["model_TIV_EUR_m"] = [round(m.TIV_EUR.get(norm(n), np.nan) / 1e6, 1) for n in t.index]
    t = t.sort_values("flood_days", ascending=False)
    t.index.name = "district"
    t.to_csv("outputs/tables/groundsource_districts.csv")

    sp = lambda a, b: round(float(t[a].rank().corr(t[b].rank())), 2)
    summ = {"period": f"{Y0}-{Y1}", "reports_in_box": int(n_box),
            "reports_localised_le_50km2_in_districts": int(len(r)),
            "spearman_flood_days_vs_model_AAL_per_mille": sp("flood_days", "model_AAL_per_mille"),
            "spearman_flood_days_per_km2_vs_model_AAL_per_mille": sp("flood_days_per_100km2", "model_AAL_per_mille"),
            "spearman_flood_days_vs_model_TIV": sp("flood_days", "model_TIV_EUR_m"),
            "top10_by_flood_days": t.head(10).index.tolist(),
            "top10_by_model_AAL_per_mille": t.model_AAL_per_mille.sort_values(ascending=False).head(10).index.tolist()}
    json.dump(summ, open("outputs/tables/groundsource_districts_summary.json", "w"), indent=2, ensure_ascii=False)

    # figure: map of flood days per 100 km2, and ranks vs model
    fig, ax = plt.subplots(1, 2, figsize=(15, 5.6), gridspec_kw={"width_ratios": [1.5, 1]})
    vals = t.flood_days_per_100km2; vmax = np.nanpercentile(vals, 95)
    patches, colors = [], []
    for n, g in D:
        for poly in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
            patches.append(MplPolygon(np.asarray(poly.exterior.coords), closed=True)); colors.append(vals[n])
    pc = PatchCollection(patches, cmap="Blues", edgecolor="#555", linewidth=0.4)
    pc.set_array(np.array(colors)); pc.set_clim(0, vmax); ax[0].add_collection(pc)
    ax[0].set_xlim(27.95, 29.95); ax[0].set_ylim(40.8, 41.6); ax[0].set_aspect(1 / np.cos(np.radians(41.1)))
    plt.colorbar(pc, ax=ax[0], label="reported flood days per 100 km² (2009–2025)")
    ax[0].set_title("Groundsource: where Istanbul floods are reported")
    ax[1].scatter(t.model_AAL_per_mille, t.flood_days, color="#1f6fe0")
    for n in t.head(8).index:
        ax[1].annotate(n, (t.model_AAL_per_mille[n], t.flood_days[n]), fontsize=8, xytext=(3, 3), textcoords="offset points")
    ax[1].set_xlabel("model AAL per mille (portfolio)"); ax[1].set_ylabel("reported flood days")
    ax[1].set_title(f"Reports vs model, Spearman ρ = {summ['spearman_flood_days_vs_model_AAL_per_mille']}")
    fig.tight_layout(); fig.savefig("outputs/figures/groundsource_districts.png", dpi=150)
    print(json.dumps(summ, indent=2, ensure_ascii=False))
    print(t.head(15).to_string())
