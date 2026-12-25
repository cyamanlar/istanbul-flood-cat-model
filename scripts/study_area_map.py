"""Study-area map for the ERA5 scale/error paper (v0.10.1, review of 25 Dec 2026).

Shows the Istanbul districts (geoBoundaries ADM2, data/raw/istanbul_districts_geoboundaries.geojson),
the 32 ERA5 0.25-degree cells of the hazard module, the seven dam gauges used in the benchmark, and
the outline of the 1 km WRF domain (d03), computed from wrf/namelist.wps.template with the WRF
spherical Lambert conformal projection (R = 6370 km).
Output: outputs/figures/study_area_map.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DAMS = {"Terkos": (41.33, 28.60), "Büyükçekmece": (41.05, 28.55), "Sazlıdere": (41.13, 28.69),
        "Alibey": (41.10, 28.92), "Elmalı": (41.08, 29.10), "Ömerli": (41.04, 29.35), "Darlık": (41.09, 29.58)}
LABEL_OFFSET = {"Büyükçekmece": (0, -0.05, "center"), "Ömerli": (0, -0.05, "center"),
                "Sazlıdere": (-0.03, 0.04, "right"), "Alibey": (0, -0.05, "center"), "Elmalı": (0.03, 0.04, "left")}
LAT_C = [40.75, 41.00, 41.25, 41.50]
LON_C = np.arange(28.0, 29.76, 0.25)
R = 6370.0
REF_LAT, REF_LON, T1, T2 = 41.10, 28.90, 38.0, 44.0


def lcc_inverse(x, y):
    """Spherical Lambert conformal conic, x/y in km from the reference point -> lat, lon."""
    p1, p2, p0 = np.radians([T1, T2, REF_LAT])
    n = np.log(np.cos(p1) / np.cos(p2)) / np.log(np.tan(np.pi / 4 + p2 / 2) / np.tan(np.pi / 4 + p1 / 2))
    F = np.cos(p1) * np.tan(np.pi / 4 + p1 / 2) ** n / n
    rho0 = R * F / np.tan(np.pi / 4 + p0 / 2) ** n
    rho = np.sign(n) * np.hypot(x, rho0 - y)
    th = np.arctan2(x, rho0 - y)
    lat = 2 * np.arctan((R * F / rho) ** (1 / n)) - np.pi / 2
    return np.degrees(lat), REF_LON + np.degrees(th / n)


def d03_outline():
    # d01: 121 x 101 points at 9 km centred on the reference point; d02 starts at (36, 31) of d01 at 3 km;
    # d03 starts at (46, 36) of d02 at 1 km, 181 x 151 points.
    x0 = -(121 - 1) / 2 * 9 + (36 - 1) * 9 + (46 - 1) * 3
    y0 = -(101 - 1) / 2 * 9 + (31 - 1) * 9 + (36 - 1) * 3
    w, h = (181 - 1) * 1.0, (151 - 1) * 1.0
    xs = np.r_[np.linspace(x0, x0 + w, 50), np.full(50, x0 + w), np.linspace(x0 + w, x0, 50), np.full(50, x0)]
    ys = np.r_[np.full(50, y0), np.linspace(y0, y0 + h, 50), np.full(50, y0 + h), np.linspace(y0 + h, y0, 50)]
    return lcc_inverse(xs, ys)


def make_figure(figsize=(7.2, 4.4)):
    g = json.loads((ROOT / "data/raw/istanbul_districts_geoboundaries.geojson").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=figsize)
    for f in g["features"]:
        geom = f["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for poly in polys:
            ring = np.array(poly[0])
            ax.fill(ring[:, 0], ring[:, 1], color="#ece8df", ec="#b9b2a3", lw=0.4, zorder=1)
    for la in LAT_C:
        for lo in LON_C:
            ax.add_patch(plt.Rectangle((lo - 0.125, la - 0.125), 0.25, 0.25, fill=False, ec="#6b8fb8", lw=0.6, zorder=2))
    lat, lon = d03_outline()
    ax.plot(lon, lat, color="#b8610e", lw=1.4, ls="--", zorder=3)
    ax.text(lon.min() + 0.04, lat.max() - 0.04, "WRF 1 km domain (d03)", color="#8a4a0b", fontsize=8, va="top")
    for name, (la, lo) in DAMS.items():
        europe = lo < 29.0
        ax.plot(lo, la, marker="o" if europe else "s", ms=6, color="#14213d" if europe else "#3a6ea5",
                mec="white", mew=0.8, zorder=4)
        dx, dy, ha = LABEL_OFFSET.get(name, (0, 0.04, "center"))
        ax.text(lo + dx, la + dy, name, fontsize=7.5, ha=ha, va="bottom" if dy > 0 else "top", zorder=5)
    ax.plot([], [], "o", color="#14213d", label="dam gauge, European side")
    ax.plot([], [], "s", color="#3a6ea5", label="dam gauge, Asian side")
    ax.plot([], [], color="#6b8fb8", lw=1, label="ERA5 0.25° cell (32 cells)")
    ax.plot([], [], color="#b8610e", lw=1.4, ls="--", label="WRF 1 km domain")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False, fontsize=7.5)
    ax.set_xlim(27.7, 30.1); ax.set_ylim(40.35, 41.85)
    ax.set_aspect(1 / np.cos(np.radians(41.1)))
    ax.set_xlabel("Longitude (°E)"); ax.set_ylabel("Latitude (°N)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return fig


def main():
    fig = make_figure()
    out = ROOT / "outputs/figures/study_area_map.png"
    fig.savefig(out, dpi=300, bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main()
