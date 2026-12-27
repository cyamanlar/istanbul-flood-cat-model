"""
How much of the "2009-style" portfolio loss comes from the hand-set rainfall field?

The portfolio scenario (`hazard.scenario_2009_footprint`) is stylised: 230 mm in the Ayamama column, 180 mm to the
west, 120 mm on the rest of the European side and 40 mm on the Asian side. This script runs the same portfolio with
the 8-9 September 2009 station totals instead and places every loss on the reference EP curve. It also compares the
building-level depth error of the 2009 replay with a constant depth, the simplest possible baseline.

    python scripts/scenario_2009_check.py      # ~1 min, writes outputs/tables/scenario_2009_check.json

Rainfall fields
  stylised       the hand-set field used by run_model.py
  wettest_gauge  the largest station total inside each ERA5 cell; inverse-distance value where a cell has no station
  idw_location   inverse-distance interpolation of the stations to every insured location (smooths the core)
  idw_cell       inverse-distance interpolation to the cell centres (smooths the core most)
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
from src import building_level as bl, exposure, financial, hazard  # noqa: E402
from src.vulnerability import mean_damage_ratio, rain_to_depth  # noqa: E402

FIELDS = ["stylised", "wettest_gauge", "idw_cell"]
OTHER_PORTFOLIOS = range(5001, 5011)
OTHER_YEARS = 20_000

cfg = json.load(open("config.json", encoding="utf-8"))
no_noise = {**cfg, "vulnerability": {**cfg["vulnerability"], "secondary_uncertainty_cv": 0}}
seed = cfg["random_seed"]
hz = cfg["hazard"]

# Same hazard, portfolio and losses as run_model.py
cells = hazard.grid_cells()
annual_max, synthetic = hazard.load_annual_max(cfg, cells, None)
assert not synthetic, "needs the ERA5 annual maxima"
gev = hazard.fit_cells(annual_max)
events = hazard.simulate_event_set(gev, cfg["n_sim_years"], hz["corr_length_km"],
                                   np.random.default_rng(seed), hz["max_daily_rain_mm"])
portfolio = exposure.build_portfolio(cfg, cells, np.random.default_rng(seed + 100))
reference = financial.run_losses(events, gev, portfolio, cfg, np.random.default_rng(seed + 1))["gross"]


def return_period(loss, annual_losses):
    return float(1 / max((annual_losses >= loss).mean(), 1 / len(annual_losses)))


def scenario_loss(field, locations):
    return float(financial.run_losses(field[None, :], gev, locations, no_noise, np.random.default_rng(1))["gross"][0])


# Rainfall fields: a station's event value is the larger of its two daily totals, as in the building-level replay
st = pd.read_csv("data/hazard/stations_2009_sep.csv")
st["p_event_mm"] = st[["obs_8sep_mm", "obs_9sep_mm"]].max(axis=1)
idw_cell = bl.idw_rainfall(st, gev["lon"].to_numpy(), gev["lat"].to_numpy())
half = 0.125
in_grid = (st["lon"].between(gev["lon"].min() - half, gev["lon"].max() + half)
           & st["lat"].between(gev["lat"].min() - half, gev["lat"].max() + half))
inside = st[in_grid].copy()
inside["cell"] = exposure.nearest_cell(inside["lat"], inside["lon"], cells)
wettest = inside.groupby("cell")["p_event_mm"].max()
fields = {
    "stylised": hazard.scenario_2009_footprint(gev)[0],
    "wettest_gauge": np.array([wettest.get(c, v) for c, v in zip(gev["cell_id"], idw_cell)]),
    "idw_cell": idw_cell,
}

out = {}
for name in FIELDS:
    loss = scenario_loss(fields[name], portfolio)
    out[name] = {"loss_EUR_m": round(loss / 1e6, 1), "return_period_yrs": round(return_period(loss, reference), 1),
                 "max_rain_mm": round(float(fields[name].max()), 1)}

# Interpolation to the insured locations (outside the cell-based loss engine; same vulnerability and deductible)
rain = bl.idw_rainfall(st, portfolio["Longitude"].to_numpy(), portfolio["Latitude"].to_numpy())
depth = rain_to_depth(rain[None, :], portfolio["flood_prone"].to_numpy(), portfolio["local_amp"].to_numpy(),
                      cfg["vulnerability"])
damage = mean_damage_ratio(depth, portfolio["occupancy"].to_numpy())[0]
deductible = cfg["financial"]["deductible_pct_tiv"]
loss = float((np.maximum(damage - deductible, 0) * portfolio["TIV"]).sum())
out["idw_location"] = {"loss_EUR_m": round(loss / 1e6, 1), "return_period_yrs": round(return_period(loss, reference), 1),
                       "max_rain_mm": round(float(rain.max()), 1)}

# The same comparison on ten other random portfolios
rps = {name: [] for name in FIELDS}
for s in OTHER_PORTFOLIOS:
    other = exposure.build_portfolio(cfg, cells, np.random.default_rng(s))
    annual = financial.run_losses(events[:OTHER_YEARS], gev, other, no_noise, np.random.default_rng(3))["gross"]
    for name in FIELDS:
        rps[name].append(return_period(scenario_loss(fields[name], other), annual))
for name in FIELDS:
    out[name]["return_period_range_10_portfolios"] = [round(min(rps[name]), 1), round(max(rps[name]), 1)]

# Building level: is the 2009 depth error better than a constant?
pts = pd.read_csv("outputs/building_level/validation_2009_pointwise.csv")
river = pts[pts["location"] != "Cobancesme"]                 # culvert backwater, outside the model's physics
obs, mod = river["observed_depth_m"].to_numpy(), river["model_median_m"].to_numpy()
leave_one_out = np.array([np.delete(obs, i).mean() for i in range(len(obs))])
depth_check = {
    "n_points": len(obs),
    "mae_model_m": round(float(np.abs(mod - obs).mean()), 2),
    "bias_model_m": round(float((mod - obs).mean()), 2),
    "mae_constant_mean_m": round(float(np.abs(obs.mean() - obs).mean()), 2),
    "mae_leave_one_out_mean_m": round(float(np.abs(leave_one_out - obs).mean()), 2),
    "mae_model_with_cobancesme_m": round(float((pts["model_median_m"] - pts["observed_depth_m"]).abs().mean()), 2),
}

result = {"portfolio": out, "building_level_depths": depth_check}
json.dump(result, open("outputs/tables/scenario_2009_check.json", "w", encoding="utf-8"), indent=2)
print(json.dumps(result, indent=2))
