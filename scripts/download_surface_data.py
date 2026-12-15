"""
Open surface data for the surface-water module (v0.9, Maronga step 3)

    python scripts/download_surface_data.py

Downloads (no account needed) into data/external/surface/ (git-ignored):
  * ESA WorldCover 2021 v200, 10 m, tile N39E027 (CC BY 4.0)                 built-up / land cover
  * GHSL GHS-BUILT-S E2020 R2023A, 3 arcsec (~100 m), tile R5_C21 (CC BY 4.0)  built-up surface (m2 per cell)
  * GHSL GHS-POP E2020 R2023A, 3 arcsec, tile R5_C21 (CC BY 4.0)              residential population
  * Copernicus DEM GLO-30 tiles N40E029, N41E029 (ESA, Copernicus licence)    extends output_hh.tif east of 29.3E
Existing files are skipped. After download each GeoTIFF's bounds are printed so the tiles can be checked.
"""
import os, sys, urllib.request, zipfile

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "external", "surface")
GHSL = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL"
DEM = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{t}_DEM/Copernicus_DSM_COG_10_{t}_DEM.tif"
FILES = {
    "ESA_WorldCover_10m_2021_v200_N39E027_Map.tif":
        "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N39E027_Map.tif",
    "GHS_BUILT_S_E2020_GLOBE_R2023A_4326_3ss_V1_0_R5_C21.zip":
        f"{GHSL}/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_4326_3ss/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_4326_3ss_V1_0_R5_C21.zip",
    "GHS_POP_E2020_GLOBE_R2023A_4326_3ss_V1_0_R5_C21.zip":
        f"{GHSL}/GHS_POP_GLOBE_R2023A/GHS_POP_E2020_GLOBE_R2023A_4326_3ss/V1-0/tiles/GHS_POP_E2020_GLOBE_R2023A_4326_3ss_V1_0_R5_C21.zip",
    "Copernicus_DSM_COG_10_N40_00_E029_00_DEM.tif": DEM.format(t="N40_00_E029_00"),
    "Copernicus_DSM_COG_10_N41_00_E029_00_DEM.tif": DEM.format(t="N41_00_E029_00"),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, url in FILES.items():
        p = os.path.join(OUT, name)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            print("skip", name, flush=True)
        else:
            print("get ", name, flush=True)
            urllib.request.urlretrieve(url, p + ".part")
            os.replace(p + ".part", p)
        if name.endswith(".zip"):
            with zipfile.ZipFile(p) as z:
                for m in z.namelist():
                    if m.endswith(".tif") and not os.path.exists(os.path.join(OUT, os.path.basename(m))):
                        z.extract(m, OUT)
    try:
        import glob, rasterio
        for f in sorted(glob.glob(os.path.join(OUT, "**", "*.tif"), recursive=True)):
            with rasterio.open(f) as r:
                print(os.path.relpath(f, OUT), r.crs, [round(v, 3) for v in r.bounds], r.shape)
    except ImportError:
        print("rasterio not installed: bounds not checked", file=sys.stderr)


if __name__ == "__main__":
    main()
