#!/bin/bash
# Run WPS + WRF for one case from events.csv.
#   bash 02_run_case.sh ist2009            # 3 domains (9, 3, 1 km)
#   MAX_DOM=4 NP=32 bash 02_run_case.sh ist2009   # add 333 m over Ayamama
#   BC=cerra bash 02_run_case.sh ist2009          # CERRA 5.5 km above the surface, ERA5 surface/soil
#                                                 #   (01c_download_cerra_for_wrf.py first); output in cases/<case>_cerra
# Uses your own WPS/WRF builds; set paths if they differ:
#   WPS_DIR (default ~/WPS-4.6.0.11), WRF_DIR (default ~/WRF-4.6.0-ARW), GEOG (default /home/havakalite/WPS_GEOG)
# Runs in the background with nohup; progress: tail -f cases/<case>/run.log
set -euo pipefail
CASE=$1
HERE=$(cd "$(dirname "$0")" && pwd)
MAX_DOM=${MAX_DOM:-3}; NP=${NP:-24}
WPS_DIR=${WPS_DIR:-$HOME/WPS-4.6.0.11}
WRF_DIR=${WRF_DIR:-$HOME/WRF-4.6.0-ARW}
GEOG=${GEOG:-/home/havakalite/WPS_GEOG}
for f in "$WPS_DIR/geogrid.exe" "$WPS_DIR/ungrib.exe" "$WPS_DIR/metgrid.exe" "$WRF_DIR/run/real.exe" "$WRF_DIR/run/wrf.exe"; do
  [ -x "$f" ] || { echo "missing: $f  (set WPS_DIR / WRF_DIR)"; exit 1; }; done
[ -d "$GEOG" ] || { echo "missing static data: $GEOG  (set GEOG=...)"; exit 1; }
LINE=$(grep "^$CASE," "$HERE/events.csv") || { echo "unknown case $CASE"; exit 1; }
START=$(echo "$LINE" | cut -d, -f2); END=$(echo "$LINE" | cut -d, -f3)
BC=${BC:-era5}
case "$BC" in era5) D=$HERE/cases/$CASE ;; cerra) D=$HERE/cases/${CASE}_cerra ;; *) echo "BC must be era5 or cerra"; exit 1 ;; esac
mkdir -p "$D/wps" "$D/wrf"
ERA=$HERE/era5/$CASE; ls "$ERA"/*.grib >/dev/null 2>&1 || { echo "no ERA5 GRIB in $ERA: run python 01_download_era5_for_wrf.py $CASE"; exit 1; }
CER=$HERE/cerra/$CASE
if [ "$BC" = cerra ]; then ls "$CER"/*.grib >/dev/null 2>&1 || { echo "no CERRA GRIB in $CER: run python 01c_download_cerra_for_wrf.py $CASE"; exit 1; }; fi

run() {
set -euxo pipefail
# ---------- WPS ----------
cd "$D/wps"
if ls met_em.d0${MAX_DOM}.* >/dev/null 2>&1 && grep -q "Successful completion" metgrid.log 2>/dev/null; then
  echo "WPS already done for $CASE, skipping"; else
sed -e "s|@MAX_DOM@|$MAX_DOM|" -e "s|@START@|$START|g" -e "s|@END@|$END|g" -e "s|@GEOG@|$GEOG|" \
    "$HERE/namelist.wps.template" > namelist.wps
ln -sf "$WPS_DIR"/geogrid.exe "$WPS_DIR"/ungrib.exe "$WPS_DIR"/metgrid.exe .
ln -sfn "$WPS_DIR/geogrid" geogrid; ln -sfn "$WPS_DIR/metgrid" metgrid
./geogrid.exe > geogrid.out 2>&1; grep -q "Successful completion" geogrid.log
if [ "$BC" = era5 ]; then
  rm -f Vtable; cp "$HERE/Vtable.ECMWF.ERA5" Vtable   # own copy: the shared WPS Vtable.ECMWF on this server holds GFS codes
  "$WPS_DIR/link_grib.csh" "$ERA"/*.grib
  ./ungrib.exe > ungrib.out 2>&1; grep -q "Successful completion" ungrib.log
else
  # pass 1: ERA5 surface and soil fields only
  rm -f Vtable GRIBFILE.*; cp "$HERE/Vtable.ERA5.SFC" Vtable
  sed -i "s|prefix = .*|prefix = 'ERA5SFC',|" namelist.wps
  "$WPS_DIR/link_grib.csh" "$ERA"/era5_sl_*.grib
  ./ungrib.exe > ungrib_era5sfc.out 2>&1; grep -q "Successful completion" ungrib.log; cp ungrib.log ungrib_era5sfc.log
  # pass 2: CERRA pressure levels (5.5 km Lambert grid; ungrib reads the grid-relative wind flag)
  rm -f Vtable GRIBFILE.*; cp "$HERE/Vtable.CERRA" Vtable
  sed -i "s|prefix = .*|prefix = 'CERRA',|" namelist.wps
  # ungrib reads only the first time of a multi-time CERRA GRIB2 file: split into one file per time
  mkdir -p cerra_split; rm -f cerra_split/*.grib
  for f in "$CER"/*.grib; do for t in 0 300 600 900 1200 1500 1800 2100; do
    grib_copy -w dataTime=$t "$f" "cerra_split/$(basename "$f" .grib)_$(printf %04d $t).grib"; done; done
  "$WPS_DIR/link_grib.csh" cerra_split/*.grib
  ./ungrib.exe > ungrib_cerra.out 2>&1; grep -q "Successful completion" ungrib.log; cp ungrib.log ungrib_cerra.log
  echo "intermediate files: $(ls -d CERRA:* ERA5SFC:* | wc -l)"
  sed -i "s|fg_name = .*|fg_name = 'ERA5SFC','CERRA',|" namelist.wps
fi
./metgrid.exe > metgrid.out 2>&1; grep -q "Successful completion" metgrid.log
fi
# ---------- WRF ----------
cd "$D/wrf"
# link only the model's tables and executables, never other users' inputs or outputs
find . -maxdepth 1 -type l -delete
for f in "$WRF_DIR"/run/*; do
  case "$(basename "$f")" in wrfout*|wrfinput*|wrfbdy*|wrfrst*|wrflow*|namelist*|rsl.*|met_em*|*.log|*.nc|*.out|nohup*) ;; *) ln -sf "$f" . ;; esac
done
rm -f namelist.input; ln -sf "$D"/wps/met_em.d0* .
cp "$HERE/rain_fields.txt" .
SY=${START:0:4}; SM=${START:5:2}; SD=${START:8:2}; SH=${START:11:2}
EY=${END:0:4};   EM=${END:5:2};   ED=${END:8:2};   EH=${END:11:2}
H=$(( ( $(date -ud "${END:0:10} ${END:11:8}" +%s) - $(date -ud "${START:0:10} ${START:11:8}" +%s) ) / 3600 ))
sed -e "s|@MAX_DOM@|$MAX_DOM|" -e "s|@RUN_HOURS@|$H|" \
    -e "s|@SY@|$SY|g" -e "s|@SM@|$SM|g" -e "s|@SD@|$SD|g" -e "s|@SH@|$SH|g" \
    -e "s|@EY@|$EY|g" -e "s|@EM@|$EM|g" -e "s|@ED@|$ED|g" -e "s|@EH@|$EH|g" \
    "$HERE/namelist.input.template" > namelist.input
if [ "$BC" = cerra ]; then   # CERRA has 29 pressure levels (+ surface), not ERA5's 37
  MET=(met_em.d01.*)   # no pipes into head/exit here: with pipefail, SIGPIPE would stop the script
  NLEV=$(ncdump -h "${MET[0]}" | awk '/num_metgrid_levels =/{n=$3} END{print n}')
  sed -i "s|num_metgrid_levels *= *[0-9]*|num_metgrid_levels       = $NLEV|" namelist.input
  grep num_metgrid_levels namelist.input
fi
mpirun -np "$NP" ./real.exe; grep -q "SUCCESS COMPLETE REAL" rsl.error.0000
mpirun -np "$NP" ./wrf.exe;  grep -q "SUCCESS COMPLETE WRF"  rsl.error.0000
du -sh "$D/wrf"/wrfout_* "$D/wrf"/rain10min_* 2>/dev/null | tail -3 || true
echo "DONE $CASE BC=$BC $(date)"
}
export -f run; export CASE HERE D ERA CER BC START END MAX_DOM NP WPS_DIR WRF_DIR GEOG
if [ "${FOREGROUND:-0}" = "1" ]; then bash -c run > "$D/run.log" 2>&1; echo "finished $CASE: $(tail -n 1 "$D/run.log")"; exit 0; fi
nohup bash -c run > "$D/run.log" 2>&1 &
echo "started $CASE (BC=$BC) in background (pid $!). Follow: tail -f $D/run.log"
