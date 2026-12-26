# Data sources and licences

| Path | Content | Source | Licence / terms |
|---|---|---|---|
| `hazard/era5_raw/tp_levels_YYYY.nc` | ERA5 hourly total precipitation, Istanbul box (41.6N, 27.9E, 40.7N, 29.95E), 1950–2025 | Copernicus Climate Data Store, *ERA5 hourly data on single levels* (Hersbach et al., 2020) | Copernicus licence: free use with attribution ("Contains modified Copernicus Climate Change Service information") |
| `hazard/era5_annual_max.csv` | Annual maximum daily rainfall per 0.25° cell (processed from the files above) | Derived, `scripts/process_era5.py` | As above |
| `hazard/stations_2009_sep.csv` | Daily station totals, 7–9 September 2009 (18 stations used) | *HIRLAM Newsletter* 56 (2010), Table 2 (full reference in `docs/paper.md`) | Published values, cited |
| `hazard/station_records_mgm.csv` | All-time daily rainfall records, 5 stations | Turkish State Meteorological Service (MGM), official climate statistics for Istanbul | Public statistics, cited |
| `raw/ayamama_buildings.geojson` | 79,578 building footprints, western Istanbul (attributes reduced to id, type, storeys, height) | OpenStreetMap | © OpenStreetMap contributors, ODbL 1.0 |
| `raw/ayamama_waterways.geojson`, `raw/ayamama_river_systems.geojson` | Streams, drains and the Ayamama, Haramidere and Alibey river systems | OpenStreetMap | © OpenStreetMap contributors, ODbL 1.0 |
| `raw/rasters_COP30.tar.gz` | Copernicus DEM GLO-30, 27.9–29.3E, 40.8–41.5N | ESA, Copernicus DEM (doi:10.5270/ESA-c5d3d65) | Copernicus DEM licence: free use with attribution |
| `exposure/istanbul_portfolio_OED_*.csv` | Illustrative property portfolio, OED format | Synthetic, `src/exposure.py` | MIT |
| `exposure/west_istanbul_buildings.csv.gz` | Processed building table (value, HAND index, 2009 depth and loss) | Derived from OSM and Copernicus DEM | ODbL (derived database) |

No personal data are included. OpenStreetMap address and name tags were removed from the building file.

### Added in v0.3 (22 November 2026)

| Path | Content | Source | Licence / terms |
|---|---|---|---|
| `ibb/ibb_dam_rainfall_daily.xlsx` | Daily rainfall at 10 Istanbul water-supply dams, 2011–2024 | Istanbul Metropolitan Municipality open data portal, data.ibb.gov.tr (dataset "İstanbul Barajlarına Düşen Yağış ve Günlük Tüketim Verileri") | IBB Open Data Licence |
| `ibb/akom_awos_stations.csv` | Names and coordinates of AKOM automatic weather stations | data.ibb.gov.tr (dataset "Meteoroloji Gözlem İstasyon Konumları") | IBB Open Data Licence |
| `raw/ayamama_buildings_ms_gapfill.geojson` | 71,106 building footprints in the Ayamama box that do not overlap OSM (68,159 used after the size filter) | Microsoft Global ML Building Footprints, release 2026-02-03 | ODbL 1.0 |
| `events/era5_tp_2026-10-10_20.nc` | ERA5 hourly precipitation, 10–20 October 2026, same box as `era5_raw` (kept apart: partial year) | Copernicus Climate Data Store, downloaded 22 Nov 2026 | Copernicus licence |
| `events/istanbul_2026-10_stations.csv` | Rainfall at 10 stations, 13–15 October 2026 | İBB statement of 15 Oct 2026 with AKOM Meteoroloji station totals (press copies of the full statement linked in the file); coordinates from the MGM station list, the IBB AWOS list or district centres | Cited facts |
| `external/` (not in the repository) | MGM hourly gauges and Istanbul radar, September 2009 | MGM, supplied for research | Not redistributed; only derived tables are published |
| `external/groundsource/groundsource_enriched.parquet` (not in the repository, 151 MB) | 2.65 million flood reports extracted from news, 2000–2026, with polygon centroids; 3,048 fall in the Istanbul box | Google Research Groundsource (Zenodo DOI 10.5281/zenodo.18647054), enriched copy from Hugging Face `rdjarbeng/groundsource-enriched`, downloaded 4 Dec 2026 | CC BY 4.0 |
| `raw/istanbul_districts_geoboundaries.geojson` | Outlines of the 39 Istanbul districts (simplified) | geoBoundaries Türkiye ADM2, gbOpen (github.com/wmgeolab/geoBoundaries), downloaded 4 Dec 2026 | CC BY 4.0 |

### Added in v0.9 (14–19 December 2026)

Large gridded files are not stored in the repository (GitHub refuses files over 100 MB, and the sources keep the authoritative copies). Each script below downloads them again from the open source; the small derived tables that the results rest on are in the repository.

| Path | Content | Source | Licence / terms | Size | Get it with |
|---|---|---|---|---|---|
| `hazard/cerra_land/cerra_land_tp_daily_istanbul_wide.nc` (not in the repository) | CERRA-Land daily precipitation, 1985–2025, 26.5–31.0E, 40.3–42.2N, 0.05° | Copernicus Climate Change Service, CERRA-Land (MESCAN analysis), analysis-ready store | Copernicus licence: free use with attribution | 205 MB | `scripts/download_cerra_land.py --wide` (needs a free CDS account key) |
| `hazard/cerra_land_annual_max_wide.csv` (in the repository) | Annual maximum daily rainfall per CERRA-Land cell, derived from the file above | Derived | Copernicus licence | 3.6 MB | same script |
| `hazard/imerg/imerg_daily_istanbul.nc` (not in the repository) | Daily total and largest 30 min, 1 h and 3 h rain, 0.1°, 2001–Aug 2025, from GPM IMERG Final half-hourly (V06 to 2023, V07 from 2024) | NASA GES DISC GPM_3IMERGHH (Huffman et al., doi:10.5067/GPM/IMERG/3B-HH/06 and /07), copy on NOAA AOML ERDDAP | NASA open data, no restrictions | 40 MB (raw monthly files about 400 MB) | `scripts/download_imerg.py` (no account; about 6 h) |
| `external/surface/ESA_WorldCover_10m_2021_v200_N39E027_Map.tif` (not in the repository) | Land cover, 10 m | ESA WorldCover 2021 v200 (Zanaga et al. 2022, doi:10.5281/zenodo.7254221) | CC BY 4.0 | 76 MB | `scripts/download_surface_data.py` |
| `external/surface/GHS_BUILT_S_E2020_…_R5_C21.tif`, `GHS_POP_E2020_…_R5_C21.tif` (not in the repository) | Built-up surface and residential population 2020, 3 arcsec | European Commission JRC, Global Human Settlement Layer R2023A | CC BY 4.0 | 32 + 121 MB (zipped) | `scripts/download_surface_data.py` |
| `external/surface/Copernicus_DSM_COG_10_N4{0,1}_00_E029_00_DEM.tif` (not in the repository) | Copernicus DEM GLO-30 tiles east of 29.3E | ESA, Copernicus DEM (doi:10.5270/ESA-c5d3d65), AWS open data | Copernicus DEM licence: free use with attribution | 39 + 9 MB | `scripts/download_surface_data.py` |
| `outputs/tables/surface_features.csv` (in the repository) | Per-cell land cover, built-up surface, population, elevation, slope and depressions derived from the files above | Derived, `scripts/surface_features.py` | CC BY 4.0 / Copernicus | 30 kB | — |
| `outputs/hazard/*.npz` (in the repository) | Storm catalogue, SLAM regions, WRF footprints on the CERRA grid | Derived | as their sources | 4.7 MB | the v0.9 scripts |

### Added in v0.10.3 (26 December 2026)

| Path | Content | Source | Licence / terms |
|---|---|---|---|
| `wrf/cases/<case>/wrf/rain10min_d03_*.nc` (not in the repository, 402 MB) | 1 km WRF rainfall, 10-minute accumulations, six storms and the 2009 sensitivity runs | This project, WRF-ARW 4.6 driven by ERA5 | CC BY 4.0, archived on Zenodo, [doi:10.5281/zenodo.25655185](https://doi.org/10.5281/zenodo.25655185) |
