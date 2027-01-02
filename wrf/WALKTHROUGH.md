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

## 5. namelist.input explained: physics and time step

`namelist.input` tells the model how to compute the weather: the physics schemes decide how clouds make rain, and the time step decides how often the atmosphere is updated. Each row gives values for d01, d02, d03 and the unused d04.

**`&physics` (schemes)**

| Setting | Value | Scheme | What it does |
| --- | --- | --- | --- |
| `mp_physics` | 8 | Thompson | Microphysics: cloud droplets, rain, snow, ice and graupel; produces the rainfall directly |
| `ra_lw_physics`, `ra_sw_physics` | 4, 4 | RRTMG | Long- and short-wave radiation |
| `radt` | 9 | every 9 min | Radiation update interval; rule of thumb: the outer grid spacing in km, in minutes |
| `sf_sfclay_physics` | 1 | Revised MM5 (Monin–Obukhov) | Surface layer: exchange of heat, moisture and momentum between ground and air |
| `sf_surface_physics` | 4 | Noah-MP | Land surface: soil moisture, vegetation, snow |
| `bl_pbl_physics` | 1 | YSU | Boundary layer: turbulent mixing in the lowest 1–2 km; requires surface-layer option 1 |
| `cu_physics` | 3, 3, 0 | Grell–Freitas (scale-aware) | Convection parameterisation: on at 9 and 3 km, off at 1 km |
| `sf_urban_physics` | 1 | Single-layer urban canopy model | Heat storage, shading and sealed surfaces of buildings |
| `num_land_cat` | 21 | MODIS land use | 20 MODIS classes plus lakes |
| `bldt`, `cudt` | 0 | every step | Boundary layer and convection computed at every time step |
| `isfflx`, `icloud` | 1, 1 | on | Surface heat and moisture fluxes on; clouds affect radiation |

**Why convection is switched off at 1 km.** A shower cell is a few kilometres wide. At 9 km it is smaller than a grid box, so a scheme must estimate its effect. At 1 km the cell spans several grid points and the equations resolve it, so a scheme would count the same shower twice. At 3 km the model is in the grey zone between the two, which is why a scale-aware scheme (Grell–Freitas) is used: it reduces its own share as the grid gets finer.

**`&domains` (time step and vertical grid)**

| Setting | Value | Meaning |
| --- | --- | --- |
| `time_step` | 45 | d01 advances 45 s per step |
| `parent_time_step_ratio` | 1, 3, 3 | d02 uses 15 s and d03 uses 5 s |
| `e_vert` | 51 | 51 vertical levels |
| `p_top_requested` | 5000 | Model top at 50 hPa (about 20 km) |
| `num_metgrid_levels`, `num_metgrid_soil_levels` | 38, 4 | ERA5's 37 pressure levels plus the surface; 4 soil layers |
| `feedback` | 1 | Two-way nesting: each nest feeds its solution back to its parent |
| `smooth_option` | 0 | No smoothing after feedback |

**Why the time step follows the grid spacing.** In one step air must not travel further than one grid box, or the computation becomes unstable (the CFL condition). A rule of thumb is a time step in seconds of at most 6 × dx in km: 54 s for 9 km, so 45 s leaves a margin. When the grid shrinks by 3, the step shrinks by 3, which is why `parent_time_step_ratio` equals `parent_grid_ratio`.

## 6. namelist.input explained: output

`&time_control` runs the model for 84 hours and writes two streams: the full model state every 3 hours and the rainfall every 10 minutes on the 1 km grid.

| Setting | Value | Meaning |
| --- | --- | --- |
| `run_hours` | 84 | Length of the run (12 Oct 12 UTC to 16 Oct 00 UTC) |
| `history_interval` | 180 | Full output (`wrfout`) every 180 min |
| `frames_per_outfile` | 1000 | All output times in one file |
| `restart`, `restart_interval` | false, 1440 | Cold start; a restart file every 24 h so a crashed run can continue |
| `io_form_*` | 2 | All files in NetCDF |
| `auxhist2_interval` | 0, 0, 10, 10 | Extra stream: off on d01 and d02, every 10 min on d03 |
| `auxhist2_outname` | `rain10min_d<domain>_<date>` | Name of the 10-minute rainfall file |
| `iofields_filename` | `rain_fields.txt` | List of variables written to the extra stream |

**Why 1.2 GB against 60 MB.** `wrfout_d03` has 84 ÷ 3 + 1 = 29 frames, each holding dozens of three-dimensional fields on 51 levels. `rain10min_d03` has 84 × 6 + 1 = 505 frames, each holding only a few two-dimensional rainfall fields.

**`rain_fields.txt`** contains one line, `+:h:2:RAINNC,RAINC,I_RAINNC,I_RAINC,XLAT,XLONG,Times`: add these variables to history stream 2.

| Variable | Meaning |
| --- | --- |
| `RAINNC` | Grid-scale rainfall from the microphysics (mm); all rainfall on d03 |
| `RAINC` | Rainfall from the convection scheme (mm); zero on d03, where the scheme is off |
| `I_RAINNC`, `I_RAINC` | Bucket counters: total = `RAINNC` + `I_RAINNC` × `bucket_mm` |
| `XLAT`, `XLONG`, `Times` | Latitude, longitude and time of each frame |

`RAINNC` accumulates from the start of the run. The rainfall of one 10-minute interval is the difference between two consecutive frames, an hourly total is the difference over six frames, and the 12-hour spin-up is removed by subtracting the accumulation at 13 October 00 UTC.

## 7. Run log result

The run finished with `DONE ist2026` on 26 November 2026. The last lines of `run.log` list two outputs on the 1 km domain:

| File | Size | Content |
| --- | --- | --- |
| `wrfout_d03_2026-10-12_12:00:00` | 1.2 GB | Full model output on the 1 km grid |
| `rain10min_d03_2026-10-12_12:00:00` | 60 MB | Rainfall every 10 minutes on the 1 km grid; the file used in the study and archived on Zenodo |

### Re-run check (January 2027)

The case was run again from the start under the name `ist2026rerun`, with the same `events.csv` dates, the same ERA5 files, the same static data and 24 MPI tasks. WPS, `real.exe` and `wrf.exe` all completed their steps. The run was stopped at 15 October 06 UTC (66 of 84 hours) because the shared disk filled; the last frames written after that point were incomplete and were left out.

For the 394 valid 10-minute frames in common (12 October 12 UTC to 15 October 05:50 UTC), the accumulated rainfall (`RAINNC` + `RAINC`) of the re-run is bit-for-bit identical to the archived file at every grid point:

| Time (UTC) | Maximum, archived / re-run | Domain mean, archived / re-run | Largest difference |
| --- | --- | --- | --- |
| 13 Oct 12:00 | 77.8 / 77.8 mm | 5.06 / 5.06 mm | 0.000 mm |
| 14 Oct 12:00 | 251.7 / 251.7 mm | 47.95 / 47.95 mm | 0.000 mm |
| 15 Oct 05:50 | 464.2 / 464.2 mm | 94.44 / 94.44 mm | 0.000 mm |

This shows that the archived rainfall can be reproduced from the scripts in this folder on the same machine, build and task count. Another compiler, machine or number of MPI tasks may give small numerical differences.

**Disk space.** A full three-domain run writes about 3.5 GB (about 2.2 GB of `wrfout` for d01 to d03, about 1 GB of restart and initial files, 60 MB of 10-minute rainfall). Check `df -h ~` before starting, and keep a margin for other users of a shared machine.

## 8. Self-check questions

- How many hours does the ist2026 run cover, and how many remain after the 12-hour spin-up?
- Why does each nest refine the grid by exactly 3, and what would go wrong with a ratio of 10?
- Why is the fourth domain (333 m) switched off for the reference run?
- What does `interval_seconds = 10800` control, and why not hourly?
- Why was 2009 used for calibration and 2026 kept as the independent test?
- Why is convection parameterised at 9 and 3 km but not at 1 km, and what is the grey zone?
- Does the 5 s time step of d03 satisfy the rule of thumb of 6 × dx?
- How do you get hourly rainfall from `RAINNC`, and why is `RAINC` zero on d03?

## 9. Next steps (to be added to this walkthrough)

1. A complete re-run to 16 October 00 UTC, with enough free disk space.
2. A check of the rainfall against station totals with `03_wrf_rain_check.py`.

© 2027 cyamanlar · [github.com/cyamanlar/istanbul-flood-cat-model](https://github.com/cyamanlar/istanbul-flood-cat-model) · MIT License · istanbul-flood-cat-model v0.10.4
