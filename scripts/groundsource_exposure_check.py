"""Check whether the mismatch between news flood reports and model loss survives
once exposure is accounted for (internal review, item R3).

News reports are more frequent where more people and more news outlets are, so
raw report counts partly measure exposure. Here exposure is proxied by the
model's insured value (TIV) per district. Three tests:
  1. reports vs TIV (is there a reporting/exposure link?),
  2. reports per EUR bn of TIV vs model AAL per mille,
  3. partial Spearman of reports vs AAL, controlling for TIV.

Input:  outputs/tables/groundsource_districts.csv
Output: outputs/tables/groundsource_exposure_check.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"


def partial_spearman(x, y, z):
    """Spearman correlation of x and y after removing a linear rank effect of z."""
    rx, ry, rz = (rankdata(v) for v in (x, y, z))

    def resid(a):
        return a - np.polyval(np.polyfit(rz, a, 1), rz)

    return float(np.corrcoef(resid(rx), resid(ry))[0, 1])


def main():
    gd = pd.read_csv(TAB / "groundsource_districts.csv")
    gd["flood_days_per_bn_TIV"] = gd.flood_days / (gd.model_TIV_EUR_m / 1000.0)

    raw = spearmanr(gd.flood_days, gd.model_AAL_per_mille)
    expo = spearmanr(gd.flood_days, gd.model_TIV_EUR_m)
    norm = spearmanr(gd.flood_days_per_bn_TIV, gd.model_AAL_per_mille)
    part = partial_spearman(gd.flood_days, gd.model_AAL_per_mille, gd.model_TIV_EUR_m)

    out = {
        "districts": int(len(gd)),
        "exposure_proxy": "model TIV per district (EUR m)",
        "spearman_flood_days_vs_AAL": {"rho": round(float(raw.statistic), 2), "p": round(float(raw.pvalue), 3)},
        "spearman_flood_days_vs_TIV": {"rho": round(float(expo.statistic), 2), "p": round(float(expo.pvalue), 3)},
        "spearman_flood_days_per_bn_TIV_vs_AAL": {"rho": round(float(norm.statistic), 2), "p": round(float(norm.pvalue), 3)},
        "partial_spearman_flood_days_vs_AAL_given_TIV": round(part, 2),
        "top8_by_flood_days_per_bn_TIV": gd.sort_values("flood_days_per_bn_TIV", ascending=False)
        .head(8)["district"].tolist(),
        "note": "TIV is a model-built exposure proxy, not population; reports may still carry media bias.",
    }
    (TAB / "groundsource_exposure_check.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
