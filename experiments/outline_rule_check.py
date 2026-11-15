"""Regenerate docs/phase3/outline_rule_application.csv from the final data and assert the outline-consistency rule.

    python experiments/outline_rule_check.py      # exits non-zero if any main-set catchment violates the rule

Rule (docs/phase3/pre_training_checks.md): every main-comparison catchment must be in one of three states:
  (a) its outline agrees (within 5%) with at least two of GAGES-II, USGS total and NHDPlus HR;
  (b) it was rebuilt on its NHDPlus HR outline, the HR outline is within ~6% of the GAGES-II/USGS pair, and the
      residual is disclosed on its summary page;
  (c) both.
"""
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "preprocessing" / "acquisition"))
from common import RAW, load_gagesii  # noqa: E402

AGREE = 0.05
RESIDUAL_TOL = 0.06


def main():
    g = load_gagesii()
    sel = pd.read_csv(ROOT / "docs" / "phase1" / "selected_catchments.csv", dtype={"STAID": str}).set_index("STAID")
    topo = pd.read_csv(ROOT / "docs" / "phase1" / "topology_hr_pool.csv", dtype={"STAID": str}).set_index("STAID")
    usgs = pd.read_csv(ROOT / "docs" / "phase3" / "usgs_drainage_areas.csv", dtype={"site_no": str}).set_index("site_no")
    rows = []
    for s in sel.index[sel.main_comparison.astype(bool)]:
        final = gpd.read_file(RAW / s / "basin.geojson").to_crs("EPSG:5070").area.iloc[0] / 1e6
        rebuilt = (RAW / s / "basin_nldi.geojson").exists()
        orig = gpd.read_file(RAW / s / ("basin_nldi.geojson" if rebuilt else "basin.geojson")) \
            .to_crs("EPSG:5070").area.iloc[0] / 1e6
        src = {"GAGES-II": float(g.at[s, "DRAIN_SQKM"]), "USGS": float(usgs.at[s, "total_km2"]),
               "HR": float(topo.at[s, "hr_totda_km2"])}
        agree = [k for k, v in src.items() if abs(final / v - 1) <= AGREE]
        pair = (src["GAGES-II"] + src["USGS"]) / 2
        residual = final / pair - 1
        summary = (ROOT / "docs" / "phase1" / "catchments" / f"{s}.md").read_text()
        disclosed = rebuilt and ("residual" in summary.lower() or abs(residual) <= AGREE)
        state_a = len(agree) >= 2
        state_b = rebuilt and abs(residual) <= RESIDUAL_TOL and disclosed
        state = "a+b" if state_a and state_b else ("a" if state_a else ("b" if state_b else "VIOLATION"))
        rows.append(dict(STAID=s, cluster=sel.at[s, "cluster"], original_outline_km2=round(orig, 1),
                         final_outline_km2=round(final, 1), gagesii_km2=round(src["GAGES-II"], 1),
                         usgs_km2=round(src["USGS"], 1), hr_km2=round(src["HR"], 1),
                         sources_agreeing_with_final_outline=", ".join(agree) or "none",
                         outcome="rebuilt on NHDPlus HR" if rebuilt else "kept",
                         residual_vs_gagesii_usgs_pair_pct=round(100 * residual, 1), state=state))
    t = pd.DataFrame(rows).set_index("STAID")
    t.to_csv(ROOT / "docs" / "phase3" / "outline_rule_application.csv")
    pd.set_option("display.width", 240)
    print(t.to_string())
    bad = t.index[t.state == "VIOLATION"].tolist()
    assert not bad, f"outline rule violated for: {bad}"
    print(f"ASSERTION PASSED: all {len(t)} catchments in state a, b or a+b")


if __name__ == "__main__":
    main()
