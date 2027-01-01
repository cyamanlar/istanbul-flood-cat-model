# WRF walkthrough: the October 2026 Istanbul case (ist2026)

A step-by-step reading of one complete WRF run in this repository, from the case list to the 1 km rainfall, so that every setting can be explained and the run repeated. Checked on 1 January 2027 against the run that finished on 26 November 2026.

- **Model:** WRF-ARW 4.6.0 with WPS 4.6.0.11, driven by ERA5.
- **Case:** 12 October 2026 12:00 UTC to 16 October 2026 00:00 UTC, the independent test of the model (not used for calibration).
- **Domains:** three nested grids at 9, 3 and 1 km; the 1 km grid covers Istanbul.
- **Output used in the study:** 10-minute rainfall on the 1 km grid, archived on Zenodo ([doi:10.5281/zenodo.25655185](https://doi.org/10.5281/zenodo.25655185)).

## 1. Folder layout on a WRF machine

| Folder | What it holds |
| --- | --- |
| `~/WPS-4.6.0.11` | WRF Preprocessing System: builds the domains and puts ERA5 on the WRF grid |
| `~/WRF-4.6.0-ARW` | The WRF model itself |
| `~/WPS_GEOG` | Static geography for WPS (terrain, land use, soil); set `GEOG` if it is elsewhere |
| `istanbul-flood-cat-model/wrf/` | This folder: scripts, templates, case list and one folder per case under `cases/` |

To find the repository on a machine: `find ~ -maxdepth 3 -name events.csv`.

## 2. The workflow scripts

The numbered scripts run in order: download the driving data, run WPS and WRF, then check and use the rainfall.

1. `01_download_era5_for_wrf.py` downloads ERA5 for the case dates (`01c_download_cerra_for_wrf.py` does the same for CERRA-Land).
2. `02_run_case.sh` runs WPS (geogrid, ungrib, metgrid) and then WRF (real.exe, wrf.exe) in the background.
3. `03_wrf_rain_check.py` compares WRF rainfall with station totals.
4. `04_wrf_building_replay.py` passes WRF rainfall to the building-level loss model.
5. `05_run_queue.sh`, `06_run_ensemble.sh` and `07_ensemble_summary.py` run several cases or ensemble members and summarise them.

| File | Role |
| --- | --- |
| `events.csv` | The list of cases with start and end times |
| `namelist.wps.template` | WPS settings: where the domains are, their size and grid spacing |
| `namelist.input.template` | WRF settings: physics schemes, time step, output |
| `Vtable.ECMWF.ERA5`, `Vtable.ERA5.SFC`, `Vtable.CERRA` | Tables that map ERA5 or CERRA variables to the names WPS expects |

## 3. The case list and the ist2026 case

| Case | Start (UTC) | End (UTC) | Role |
| --- | --- | --- | --- |
| ist2009 | 2009-09-07 12:00 | 2009-09-10 00:00 | Calibration (Ayamama flood) |
| ist2009r | 2009-09-08 12:00 | 2009-09-10 00:00 | Sensitivity (re-initialised closer to the storm) |
| ist2026 | 2026-10-12 12:00 | 2026-10-16 00:00 | Independent test |
| ist2017 | 2017-07-17 12:00 | 2017-07-19 00:00 | Extra extreme (summer convection) |
| ist2011 | 2011-08-10 12:00 | 2011-08-12 00:00 | Extra extreme (largest ERA5 day 1950–2026) |
| ist2015 | 2015-09-28 12:00 | 2015-09-30 00:00 | Extra extreme (autumn, Asian side) |
| ist2016 | 2016-11-27 12:00 | 2016-11-29 00:00 | Extra extreme (late-autumn organised system) |

The storm of 13–15 October 2026 was an organised system; IBB/AKOM station totals reached 277 mm. The run starts at 12:00 UTC on 12 October so that clouds and rain can develop before the rainy days. This first part is the spin-up and is left out of the analysis. 2009 was used to tune the set-up, so 2026 is the case the model never saw.

The case folder `cases/ist2026/` holds `wps/` (preparation), `wrf/` (model run and output) and `run.log` (the record of both).

## 4. namelist.wps explained

`namelist.wps` is the map of the model: three nested domains refine the grid from 9 km over the Balkans and the Black Sea to 1 km over Istanbul.

**`&share` (general settings)**

- `max_dom = 3`: three domains are used. The file also lists values for a fourth (d04, 333 m), which is switched off.
- `start_date` / `end_date`: 2026-10-12 12:00 to 2026-10-16 00:00 UTC, as in `events.csv`.
- `interval_seconds = 10800`: ERA5 boundary conditions are updated every 3 hours.

**`&geogrid` (size and position of the domains)**

| | d01 | d02 | d03 |
| --- | --- | --- | --- |
| Grid spacing | 9 km (`dx = 9000`) | 3 km (9 ÷ 3) | 1 km (3 ÷ 3) |
| Grid points (`e_we` × `e_sn`) | 121 × 101 | 151 × 121 | 181 × 151 |
| Area covered | 1,080 × 900 km (Balkans–Black Sea) | 450 × 360 km (Marmara) | 180 × 150 km (Istanbul) |
| Parent (`parent_id`) | none | d01 | d02 |
| Start in parent (`i_parent_start`, `j_parent_start`) | none | point 36, 31 of d01 | point 46, 36 of d02 |

Each nest refines its parent by `parent_grid_ratio = 3`. The outer domain carries the large-scale weather system; about 1 km is needed for the model to resolve convection (showers) directly instead of parameterising it.

**Projection**

- `map_proj = 'lambert'`, centred at `ref_lat = 41.10`, `ref_lon = 28.90` (Istanbul).
- `truelat1 = 38.0`, `truelat2 = 44.0`: the two latitudes where the map is not distorted. Istanbul (41° N) lies between them, so distortion is smallest there.
- `geog_data_path`: the static geography (terrain height, land use, soil type). `02_run_case.sh` fills it from `GEOG`, default `$HOME/WPS_GEOG`.

**`&ungrib` and `&metgrid`**

- ungrib reads the ERA5 GRIB files and writes intermediate files with the prefix `FILE`.
- metgrid interpolates those fields horizontally onto the three domains.

**Check that d03 fits inside d02.** d03 is 180 km wide, which is 180 ÷ 3 = 60 points of d02. It starts at point 46, so it ends at point 106, inside d02's 151 points. North–south it spans 150 ÷ 3 = 50 points, from point 36 to point 86, inside 121.

## 5. Run log result

The run finished with `DONE ist2026` on 26 November 2026. The last lines of `run.log` list two outputs on the 1 km domain:

| File | Size | Content |
| --- | --- | --- |
| `wrfout_d03_2026-10-12_12:00:00` | 1.2 GB | Full model output on the 1 km grid |
| `rain10min_d03_2026-10-12_12:00:00` | 60 MB | Rainfall every 10 minutes on the 1 km grid; the file used in the study and archived on Zenodo |

## 6. Self-check questions

- How many hours does the ist2026 run cover, and how many remain after the 12-hour spin-up?
- Why does each nest refine the grid by exactly 3, and what would go wrong with a ratio of 10?
- Why is the fourth domain (333 m) switched off for the reference run?
- What does `interval_seconds = 10800` control, and why not hourly?
- Why was 2009 used for calibration and 2026 kept as the independent test?

## 7. Next steps (to be added to this walkthrough)

1. `namelist.input`: physics schemes (Thompson microphysics, RRTMG radiation, Noah-MP with the urban canopy model, YSU boundary layer, Grell-Freitas convection on d01 and d02), time step and output.
2. A full re-run of ist2026 with `02_run_case.sh`, reading `run.log` at each stage (geogrid, ungrib, metgrid, real, wrf).
3. A comparison of the new 1 km rainfall with the archived file.
4. A check of the rainfall against station totals with `03_wrf_rain_check.py`.

© 2027 cyamanlar · [github.com/cyamanlar/istanbul-flood-cat-model](https://github.com/cyamanlar/istanbul-flood-cat-model) · MIT License · istanbul-flood-cat-model v0.10.4
