# WRF event re-runs (v0.4, in progress)

**Status (26 Nov 2026):** 2009 and October 2026 runs done (results below); 2009 re-initialisation and four extra events queued.

Goal: replace reanalysis rainfall with convection-permitting WRF rainfall for single storms, and pass it through the model's
hydrology and building-level modules. This answers three review points: an atmospheric model coupled to urban hydrology,
testing on more extreme events, and (with `scripts/cordex_change_factors.py`) climate projections from regional models.

## Domains

| Domain | Grid | Size | Area | Convection |
|---|---|---|---|---|
| d01 | 9 km | 121 × 101 | about 1,080 × 900 km, Balkans–western Black Sea | Grell-Freitas (scale-aware) |
| d02 | 3 km | 151 × 121 | Marmara region | Grell-Freitas (scale-aware) |
| d03 | 1 km | 181 × 151 | Istanbul, 180 × 150 km | explicit |
| d04 (optional) | 333 m | 121 × 121 | Ayamama and the western districts, 40 × 40 km | explicit |

Lambert projection centred at 41.10N, 28.90E; 51 levels, top 50 hPa. Physics: Thompson microphysics, RRTMG radiation,
Noah-MP land surface with the single-layer urban canopy model, YSU boundary layer. Boundary data: ERA5, 3-hourly.
d04 is in the boundary-layer grey zone (333 m with a 1-D PBL scheme); use it for sensitivity, not as the reference run.
Rain is also written every 10 minutes on d03/d04 (`rain10min_*` files) for sub-hourly intensities.

## Cases (`events.csv`)

2009 (calibration event), October 2026 (independent test) and four further extreme days chosen from
`outputs/tables/extreme_event_catalogue.csv` (`scripts/extreme_event_catalogue.py`), mixing summer convective and
autumn organised storms on both sides of the Bosphorus. The 8–9 September 2009 storm is not among ERA5's 25 largest
days 1950–2026, although it was the most damaging flood: this is the reason to re-run it with WRF.
Each run starts 12 hours before the first rainfall day (spin-up, excluded from the analysis).

## Steps

A commented walkthrough of one complete run (ist2026: case list, `namelist.wps`, domains, outputs) is in [`WALKTHROUGH.md`](WALKTHROUGH.md).


On the server (your own account, your own CDS key in `~/.cdsapirc`):

```bash
cd ~/istanbul-flood-cat-model/wrf
python 01_download_era5_for_wrf.py ist2009        # ERA5 GRIB for the case, about 1 GB
bash 02_run_case.sh ist2009                       # WPS + WRF in the background (nohup)
tail -f cases/ist2009/run.log                     # progress; ends with "DONE"
```

Paths default to `~/WPS-4.6.0.11`, the first `~/WRF*/run`, and `WPS_GEOG` beside WPS; override with `WPS_DIR=`,
`WRF_DIR=`, `GEOG=`. `NP=` sets the MPI tasks (default 16). `MAX_DOM=4` adds the 333 m domain.

Copy `cases/<case>/wrf/wrfout_d03_*` back to this repository (same path), then on any machine:

```bash
python wrf/03_wrf_rain_check.py ist2009           # WRF vs stations, 0.25 deg cells, return periods, portfolio loss
python wrf/04_wrf_building_replay.py ist2009      # WRF rainfall -> Ayamama building depths vs observed 2009 depths
```

Outputs go to `outputs/wrf/<case>/`. wrfout files and ERA5 GRIB stay out of git (`.gitignore`). The 1 km rain fields of all runs used in the paper (`rain10min_d03_*.nc`, 10-minute accumulations, 402 MB) are archived on Zenodo, [doi:10.5281/zenodo.25655185](https://doi.org/10.5281/zenodo.25655185) (CC BY 4.0); copy them to `wrf/cases/<case>/wrf/` to reproduce the ARF tables without rerunning WRF.

## What is checked

* Station rainfall: nearest grid point and best point within 10 km (a common allowance for displaced cells).
* Whether WRF puts the 2009 core over Çatalca/Olimpiyat, where ERA5 failed.
* Hourly and 10-minute peaks, which ERA5 cannot give (input for IDF curves and drainage).
* Building depths in Ayamama against the five published 2009 locations (point-wise MAE, as for the station replay).

Next (hydraulics): drive an EPA SWMM model of Ayamama with the 10-minute WRF rainfall, then HEC-RAS 2D.

## First result: 2009

![WRF 2009](../outputs/wrf/ist2009/wrf_2009_rain_vs_stations.png)

| | Observed (stations) | WRF 1 km |
|---|---|---|
| Çatalca, 8+9 Sep | 240 mm | 124 mm at the grid point, 180 mm within 10 km |
| Olimpiyat, 9 Sep | 175 mm | 9 mm (26 mm within 10 km) |
| Ayamama basin, 8+9 Sep | 107–225 mm at the nearby stations (Florya, Hadımköy, Olimpiyat) | 20 mm basin mean |
| Peak intensities | – | 208 mm/day, 99 mm/h, 30 mm/10 min |

WRF gets the 8 September Çatalca storm (which ERA5 missed) but moves the 9 September convective core away from Ayamama, as earlier NWP studies of this event also found. The rainfall intensity is far better than ERA5; the location is not reliable for a single run. Re-initialisation at 8 Sep 12 UTC and a 7-member physics/stochastic ensemble (`06_run_ensemble.sh`, summary by `07_ensemble_summary.py`) all miss the Ayamama core (Olimpiyat within 10 km 18–31 mm vs 175 mm observed; basin mean 3–11 mm vs about 150 mm), so the error is systematic. Next: NCEP FNL initial conditions and WRFDA radar/gauge assimilation.

## Second result: October 2026

![WRF 2026](../outputs/wrf/ist2026/wrf_2026_rain_vs_stations.png)

Event totals 13–15 October at the 10 IBB/AKOM stations: median WRF/observed 1.01 (0.58–1.75); Beykoz 277 mm observed vs 227 mm WRF, Sarıyer 212 vs 265 mm. ERA5 was 1.4–3.3 times too low. Peaks 305 mm/day, 108 mm/h, 35 mm/10 min (the largest totals, up to 580 mm, are over the Sea of Marmara).

## Experiment: CERRA instead of ERA5 above the surface (v0.8, in progress)

CERRA (Copernicus European Regional ReAnalysis) is a 5.5 km reanalysis with its own data assimilation, driven by ERA5 at
its boundaries. Starting WRF from it gives the 9 km domain a sharper initial state than ERA5's ~30 km grid. ERA5 still
supplies the surface and soil fields (CERRA's 14 soil layers do not map onto the Vtable directly).

```bash
python 01c_download_cerra_for_wrf.py ist2009r     # CERRA 1000-50 hPa; each day (~2 GB, all Europe) is cut to WRF d01 with cdo
BC=cerra bash 02_run_case.sh ist2009r             # two ungrib passes (ERA5SFC, CERRA), metgrid merges them
tail -f cases/ist2009r_cerra/run.log
```

Before the full run, check that ungrib found all five fields: `grep -c "CERRA:" cases/ist2009r_cerra/wps/ungrib_cerra.log`
and look for TT, UU, VV, RH, GEOPT in that log. Then copy `rain10min_d03_*` back to `wrf/cases/ist2009r_cerra/wrf/` and run
`python wrf/03_wrf_rain_check.py ist2009r_cerra` to compare with the ERA5-driven run.

### Result: CERRA-driven 2009 run

| Member | Olimpiyat, best within 10 km | Ayamama basin mean | European-side median ratio | Wettest point |
|---|---|---|---|---|
| ERA5, 7 members | 17.9–31.1 mm | 3.0–11.3 mm | 0.25–0.55 | mostly Asian coast (29.8 E) |
| CERRA | 34.6 mm | 8.5 mm | 0.37 | Sea of Marmara, 40.57 N 28.38 E (237 mm) |
| Observed | 175.2 mm | about 150 mm | 1.00 | Ayamama / Küçükçekmece |

![2009 ensemble with CERRA member](../outputs/wrf/ensemble/ens_2009_members.png)

The finer driving state gives the wettest member but not the right place: the stationary core is still missed.

## Queue for the remaining cases

```bash
nohup bash 05_run_queue.sh ist2009r ist2017 ist2011 ist2015 ist2016 > queue.log 2>&1 &
```
