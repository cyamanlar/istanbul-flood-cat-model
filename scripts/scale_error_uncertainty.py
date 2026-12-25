"""Joint uncertainty of the scale/error split of the daily gauge/ERA5 gap (v0.10.1, review of 25 Dec 2026).

R = gauge/ERA5 ratio of mean annual-maximum daily rainfall per side (European, Asian), from
outputs/tables/bias_matched_period.csv (matched dam-years, 2011-2023, UTC-day ERA5 as in the model).
R is split as R = (1/ARF) x E. Earlier versions gave an interval for E from the year bootstrap of R
only, with ARF fixed. Here each resample draws
  * whole years (all dams of a year together) for R,
  * ERA5 cells for the WRF 24 h ARF (outputs/tables/arf_multistorm.csv, cell rows), and
  * the ARF source: WRF (cell bootstrap) or the UK Flood Studies Report formula (0.908), with equal
    probability, as a crude allowance for structural uncertainty.
Outputs: 90 % intervals for E = R x ARF and for the share of the log gap explained by scale,
log(1/ARF)/log(R) (computed only where R > 1.05).
Output: outputs/tables/scale_error_uncertainty.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"
FSR_24H = 0.908
EUROPE = {"Alibey", "B.çekmece", "Sazlidere", "Terkos"}
B = 10000


def main():
    d = pd.read_csv(TAB / "bias_matched_period.csv")
    d["side"] = np.where(d.dam.isin(EUROPE), "European", "Asian")
    M = pd.read_csv(TAB / "arf_multistorm.csv")
    cells = M[(M.D_h == 24) & M.area.str.startswith("c")].arf.values
    rng = np.random.default_rng(2026)
    out = {"method": "joint bootstrap: years for R, ERA5 cells for the WRF ARF, ARF source WRF/FSR 50:50",
           "resamples": B, "arf_wrf_24h_mean": round(float(cells.mean()), 3), "arf_fsr_24h": FSR_24H, "sides": {}}
    for side, g in d.groupby("side"):
        years = g.year.unique()
        by_year = {y: g[g.year == y] for y in years}
        R0 = g.gauge_amax.mean() / g.era5_amax.mean()
        arf0 = 0.5 * (cells.mean() + FSR_24H)
        Rs, As = np.empty(B), np.empty(B)
        for b in range(B):
            s = pd.concat([by_year[y] for y in rng.choice(years, len(years))])
            Rs[b] = s.gauge_amax.mean() / s.era5_amax.mean()
            As[b] = rng.choice(cells, len(cells)).mean() if rng.random() < 0.5 else FSR_24H
        Es = Rs * As
        ok = Rs > 1.05
        share = np.log(1 / As[ok]) / np.log(Rs[ok])
        q = lambda a: [round(float(v), 3) for v in np.percentile(a, [5, 95])]
        out["sides"][side] = {"dam_years": int(len(g)), "R": round(float(R0), 3), "R_ci90": q(Rs),
                              "scale_factor": round(float(1 / arf0), 3), "scale_factor_ci90": q(1 / As),
                              "E": round(float(R0 * arf0), 3), "E_ci90": q(Es),
                              "scale_share_of_log_gap": round(float(np.log(1 / arf0) / np.log(R0)), 3),
                              "scale_share_ci90": q(share), "resamples_with_R_le_1.05": int((~ok).sum())}
    (TAB / "scale_error_uncertainty.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
