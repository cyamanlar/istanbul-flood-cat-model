"""
Reproducibility and consistency checks (added after the independent audit of 5 December 2026).

    python tests/test_reproducibility.py          # fast checks on inputs and saved outputs
    python tests/test_reproducibility.py --rerun  # also re-runs run_model.py and compares the headline numbers

Each check states what it assumes and fails loudly if the assumption breaks.
"""
import json, os, subprocess, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT); sys.path.insert(0, ROOT)
from src.building_level import feh_arf  # noqa: E402

def check_inputs():
    import xarray as xr
    ds = xr.open_dataset("data/hazard/era5_raw/tp_levels_2009.nc")
    assert ds.tp.attrs.get("units") == "m", "ERA5 precipitation must be in metres"
    assert ds.sizes["latitude"] * ds.sizes["longitude"] == 32, "the model grid has 32 ERA5 cells"
    step = np.diff(ds.valid_time.values[:2]).astype("timedelta64[m]").astype(int)[0]
    assert step == 60, "ERA5 files must be hourly"
    g = pd.read_excel("data/ibb/ibb_dam_rainfall_daily.xlsx")
    for dam in ["Ömerli", "Darlik", "Elmali", "Terkos", "B.çekmece", "Sazlidere", "Alibey"]:
        v = g[dam].dropna()
        assert (v >= 0).mean() > 0.99 and v.max() < 400, f"implausible daily rainfall at {dam}"
    print("inputs: units, grid, time step and gauge ranges OK")

def check_factors():
    cfg = json.load(open("config.json", encoding="utf-8"))["hazard"]["bias_correction"]
    z = pd.read_csv("outputs/tables/bias_zonal_factors.csv").set_index("zone")
    assert abs(z.loc["europe", "factor"] - cfg["europe"]) < 0.005, "config europe factor differs from the gauge table"
    assert abs(z.loc["asia", "factor"] - cfg["asia"]) < 0.005, "config asia factor differs from the gauge table"
    lo = z.loc[["europe", "asia"], "yearblock_rel_p05"].mean(); hi = z.loc[["europe", "asia"], "yearblock_rel_p95"].mean()
    assert abs(lo - cfg["p05_multiplier"]) < 0.01 and abs(hi - cfg["p95_multiplier"]) < 0.01, "ensemble band differs from the year-block intervals"
    print(f"factors: config {cfg['europe']} / {cfg['asia']}, band x{cfg['p05_multiplier']}-{cfg['p95_multiplier']} match the gauge table")

def check_arf():
    assert abs(float(feh_arf(588, 24)) - 0.9077) < 0.0005, "FEH ARF, 588 km2, 24 h"
    assert abs(float(feh_arf(588, 1)) - 0.6833) < 0.0005, "FEH ARF, 588 km2, 1 h"
    A = np.logspace(0, 3.5, 200)
    assert np.all(np.diff(feh_arf(A, 24)) <= 1e-9), "ARF must fall with area"
    s = json.load(open("outputs/tables/arf_summary.json"))
    assert 0.88 < s["wrf_multistorm_cells"]["24h"]["arf_mean"] < 0.94, "WRF pooled daily ARF out of the validated range"
    print("areal reduction: FEH implementation and WRF pooled value OK")

def check_outputs():
    c = pd.read_csv("outputs/tables/climate_stress_test.csv")
    assert list(c.warming_degC) == [0.0, 1.5, 2.5], "climate scenarios must be 0, 1.5 and 2.5 degC"
    p = pd.read_csv("outputs/tables/pml_by_return_period.csv").set_index("return_period_yrs")
    assert p.gross_loss_EUR.is_monotonic_increasing, "PML must rise with return period"
    e = pd.read_csv("outputs/tables/epistemic_uncertainty_summary.csv", index_col=0)
    assert (e.P5 <= e.P50).all() and (e.P50 <= e.P95).all(), "ensemble percentiles out of order"
    print("outputs: climate labels, PML order and ensemble percentiles OK")

def rerun():
    ref = pd.read_csv("outputs/tables/pml_by_return_period.csv").set_index("return_period_yrs").gross_loss_EUR
    subprocess.run([sys.executable, "run_model.py"], check=True, stdout=subprocess.DEVNULL)
    new = pd.read_csv("outputs/tables/pml_by_return_period.csv").set_index("return_period_yrs").gross_loss_EUR
    assert np.allclose(ref, new, rtol=1e-6), "run_model.py no longer reproduces the saved EP curve"
    print("rerun: run_model.py reproduces the saved EP curve exactly")

if __name__ == "__main__":
    check_inputs(); check_factors(); check_arf(); check_outputs()
    if "--rerun" in sys.argv: rerun()
    print("all checks passed")
