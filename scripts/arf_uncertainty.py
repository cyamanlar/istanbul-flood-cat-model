"""Uncertainty of the WRF-based areal reduction factor for an ERA5 cell (v0.10, review item 8).

The daily scale factor 1/ARF = 1.10 used to split the gauge/ERA5 gap into scale and error comes
from the mean ARF of 32 ERA5 cells over six 1 km WRF storms (scripts/areal_reduction.py). Here a
bootstrap over the 32 cells gives a 90 % interval for the mean ARF and for 1/ARF, for 24 h and 1 h.
Cells are spatially correlated and only six storms enter, so this interval is a lower bound on
the true uncertainty; the full range across cells is reported as well.

Input:  outputs/tables/arf_multistorm.csv
Output: outputs/tables/arf_uncertainty.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"


def main():
    M = pd.read_csv(TAB / "arf_multistorm.csv")
    rng = np.random.default_rng(2026)
    out = {"method": "bootstrap over ERA5 cells (5000 resamples); lower bound on uncertainty", "durations": {}}
    for D in [1, 3, 6, 12, 24]:
        c = M[(M.D_h == D) & M.area.str.startswith("c")].arf.values
        if len(c) == 0:
            continue
        b = np.array([rng.choice(c, len(c)).mean() for _ in range(5000)])
        lo, hi = np.percentile(b, [5, 95])
        out["durations"][f"{D}h"] = {"cells": int(len(c)), "arf_mean": round(float(c.mean()), 3),
                                     "arf_ci90": [round(float(lo), 3), round(float(hi), 3)],
                                     "scale_factor": round(float(1 / c.mean()), 3),
                                     "scale_factor_ci90": [round(float(1 / hi), 3), round(float(1 / lo), 3)],
                                     "cell_range": [round(float(c.min()), 3), round(float(c.max()), 3)]}
    (TAB / "arf_uncertainty.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
