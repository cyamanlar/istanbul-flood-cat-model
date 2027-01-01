"""
Losses of the illustrative portfolio by rainfall input, side by side (after Sampson et al., 2014).

Collects results that other scripts already wrote; runs nothing new.

    python scripts/loss_by_rainfall_input.py   # writes outputs/tables/loss_by_rainfall_input.csv

Inputs: outputs/tables/bias_sensitivity.csv (ERA5 with a single factor), outputs/results_summary.json
(ERA5 x zonal factors, reference run), outputs/tables/sst_losses.json (storm transposition of the
CERRA-Land catalogue, annual exceedance basis).
"""
import json
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
m = 1e6

rows = []
b = pd.read_csv("outputs/tables/bias_sensitivity.csv")
raw = b[b["bias_factor"] == 1.0].iloc[0]
rows.append(("ERA5, uncorrected", raw["AAL_EUR"] / m, raw["loss_1in200_EUR"] / m))
r = json.load(open("outputs/results_summary.json", encoding="utf-8"))
rows.append(("ERA5 x zonal gauge factors (reference)", r["AAL_gross_EUR"] / m, r["VaR_99_5_1in200_EUR"] / m))
sst = {t["hazard"]: t for t in json.load(open("outputs/tables/sst_losses.json"))["table"] if t["basis"] == "AEP"}
for key, label in [("SST CERRA, gauge correction: none", "CERRA-Land storm transposition, uncorrected"),
                   ("SST CERRA, gauge correction: fixed", "CERRA-Land storm transposition x fixed gauge factor"),
                   ("SST CERRA, gauge correction: magnitude", "CERRA-Land storm transposition x magnitude-dependent gauge factor")]:
    rows.append((label, sst[key]["AAL"] / m, sst[key]["L200"] / m))

out = pd.DataFrame(rows, columns=["rainfall_input", "AAL_EUR_m", "loss_1in200_EUR_m"]).round(2)
out.to_csv("outputs/tables/loss_by_rainfall_input.csv", index=False)
print(out.to_string(index=False))
