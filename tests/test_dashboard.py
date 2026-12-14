"""
Dashboard consistency checks (docs/simulator/index.html).

    python tests/test_dashboard.py            # data checks only
    python tests/test_dashboard.py --browser  # also opens every tab in headless Chromium (needs playwright)

The page embeds two data blocks. Each check states what it assumes and fails loudly if the page
no longer matches the repository's outputs.
"""
import json, os, re, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
PAGE = "docs/simulator/index.html"
html = open(PAGE, encoding="utf-8").read()


def embedded(name, pattern):
    m = re.search(pattern, html, re.S)
    assert m, f"{name} block not found in {PAGE}"
    return json.loads(m.group(1))


def check_model_data():
    meta = embedded("MODEL_DATA", r"const MODEL_DATA = (\{.*?\});\n")["meta"]["bias_zonal"]
    cfg = json.load(open("config.json", encoding="utf-8"))["hazard"]["bias_correction"]
    for k in ("europe", "asia", "p05_multiplier", "p95_multiplier"):
        assert abs(meta[k] - cfg[k]) < 1e-9, f"simulator {k} = {meta[k]}, config.json = {cfg[k]}: rebuild with scripts/build_simulator_data.py"
    print(f"model data: factors {meta['europe']} / {meta['asia']}, band x{meta['p05_multiplier']}-{meta['p95_multiplier']} match config.json")


def check_validation_data():
    V = embedded("VAL_DATA", r"/\*VAL_DATA\*/(\{.*?\})/\*VAL_DATA\*/")
    saved = json.load(open("docs/simulator/validation_data.json", encoding="utf-8"))
    assert V == saved, "embedded VAL_DATA differs from validation_data.json: run scripts/build_validation_data.py"
    s = json.load(open("outputs/tables/groundsource_summary.json", encoding="utf-8"))
    i = V["gs"]["thresholds"].index(40)
    assert abs(V["gs"]["auc_gauge"] - s["auc_3plus_reports_Dam gauges"]) < 0.002, "gauge AUC differs from the Groundsource analysis output"
    assert abs(V["gs"]["auc_era5"] - s["auc_3plus_reports_ERA5 (gauge years)"]) < 0.002, "ERA5 AUC differs from the Groundsource analysis output"
    d = pd.read_csv("outputs/tables/groundsource_districts.csv")
    assert len(V["districts"]) == len(d) == 39, "39 districts expected"
    a = json.load(open("outputs/tables/arf_summary.json", encoding="utf-8"))
    assert abs(V["arf"]["era5_cell_km2"] - a["era5_cell_area_km2_median"]) < 1, "ERA5 cell area differs"
    z = pd.read_csv("outputs/tables/bias_zonal_factors.csv").set_index("zone")
    for side in ("europe", "asia"):
        assert abs(V["arf"]["decomposition"][side]["factor"] - z.loc[side, "factor"]) < 0.005, f"{side} factor differs from bias_zonal_factors.csv"
    e = pd.read_csv("outputs/tables/epistemic_uncertainty_summary.csv", index_col=0)
    assert abs(V["ens"]["L200_m"][1] - e.loc["L200_m", "P50"]) < 1e-6, "ensemble band differs from epistemic_uncertainty_summary.csv"
    b = json.load(open("outputs/building_level/summary.json", encoding="utf-8"))
    assert V["bl"]["n"] == b["n_buildings"] and abs(V["bl"]["aal_m"] - b["AAL_EUR"] / 1e6) < 0.06, "building data differs from outputs/building_level/summary.json"
    c = json.load(open("outputs/tables/cerra_land_summary.json"))
    assert V["cerra"]["eu"][1] == c["factor_Europe_CERRA"] and V["cerra"]["as_"][1] == c["factor_Asia_CERRA"], "CERRA factors differ from cerra_land_summary.json"
    s = {r["k"]: r for r in V["sst"]}
    tab = {r["hazard"]: r for r in json.load(open("outputs/tables/sst_losses.json"))["table"] if r["basis"] != "AEP"}
    assert abs(s["hyb_f"]["l200"] - tab["SST hybrid, gauge correction: fixed"]["L200"] / 1e6) < 0.06, "SST 1-in-200 differs from sst_losses.json"
    print(f"validation data: {V['gs']['flood_days']} flood days, 40 mm shares gauge {V['gs']['hit_gauge'][i]:.3f} / ERA5 {V['gs']['hit_era5'][i]:.3f}, 39 districts, ARF and factors match the outputs")


def check_browser():
    from playwright.sync_api import sync_playwright
    url = "file://" + os.path.abspath(PAGE)
    errors = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for lang in ("tr", "en"):
            for tab in ("sim", "wrf", "val", "arf", "bl"):
                pg = b.new_page()
                pg.on("pageerror", lambda e: errors.append(f"{lang}#{tab}: {e}"))
                pg.goto(f"{url}?lang={lang}#{tab}")
                pg.wait_for_timeout(2500)
                shown = [k for k in ("wrf", "val", "arf", "bl") if pg.is_visible(f"#{k}-tab")]
                assert shown == ([] if tab == "sim" else [tab]), f"{lang}#{tab}: visible panels {shown}"
                assert pg.is_visible(".kpis") == (tab == "sim"), f"{lang}#{tab}: simulator panels shown wrongly"
                if tab == "arf":
                    feh = float(pg.inner_text("#a-feh").replace(",", "."))
                    assert abs(feh - 0.908) < 0.002, f"ARF tool shows {feh} for the ERA5 cell, expected 0.908"
                pg.close()
        b.close()
    assert not errors, "script errors: " + "; ".join(errors[:3])
    print("browser: all five tabs open in Turkish and English without script errors")


if __name__ == "__main__":
    check_model_data(); check_validation_data()
    if "--browser" in sys.argv: check_browser()
    print("all dashboard checks passed")
