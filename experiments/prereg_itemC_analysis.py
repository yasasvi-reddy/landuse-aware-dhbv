"""Pre-registered analysis for Model C (docs/phase4/preregistration/itemC_change_features.md, tag prereg-itemC-v1).

    python experiments/prereg_itemC_analysis.py --stage1     # C vs A (gate) and C vs B (reported); 10 seeds each
    python experiments/prereg_itemC_analysis.py --stage2     # only if stage 1 says C beats A: C vs Cs, C vs Ct

Validation-period NSE (period "val"), per catchment 10-seed means, runs experiments/runs/model_<X>_fit_seed<seed>.
Margin = max(0.021, validation noise floor) from docs/phase4/item9/noise_floor.json (committed in 295f3be; 0.021).
Criteria (a)-(c) = prereg_item9_analysis.compare (Δ median >= margin; two-sided Wilcoxon p < 0.05 with a positive
median difference; bootstrap 95% CI of the median paired difference excludes 0). Bootstrap: percentile, 10,000
resamples; stage 1 default_rng(20261115) in the order C vs A, C vs B; stage 2 a fresh default_rng(20261115) in the
order C vs Cs, C vs Ct. "Matches" = |Δ median| < margin and the CI of the median paired difference within ±margin.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from prereg_item9_analysis import BOOT_SEED, compare, val_nse  # noqa: E402

OUT = ROOT / "docs" / "phase4" / "itemC"
NOTE = "Every comparison is reported as an effect size with its bootstrap 95% CI; failing to pass is not evidence of no effect."


def margin():
    return json.loads((ROOT / "docs" / "phase4" / "item9" / "noise_floor.json").read_text())["margin"]


def stage1(means, m):
    rng = np.random.default_rng(BOOT_SEED)
    c_vs_a = compare(means["A"], means["C"], m, rng)
    c_vs_b = compare(means["B"], means["C"], m, rng)
    beats_a = c_vs_a["passes_1_3"]
    return {"margin": m, "C_vs_A": c_vs_a, "C_vs_B": c_vs_b, "C_beats_A": bool(beats_a),
            "C_beats_B": bool(c_vs_b["passes_1_3"]),
            "outcome": None if beats_a else "Not selected (no gain over A)",
            "next": "stage 2: run C-shuffled and C-time (after their tests pass)" if beats_a else
                    "stop: no controls, no test-period evaluation",
            "primary_metric": {k: float(np.median(v)) for k, v in means.items()}, "reporting_note": NOTE}


def stage2(means, m):
    rng = np.random.default_rng(BOOT_SEED)
    c_vs_cs = compare(means["Cs"], means["C"], m, rng)
    c_vs_ct = compare(means["Ct"], means["C"], m, rng)
    lo, hi = c_vs_ct["ci95_median_paired_diff"]
    ct_matches = abs(c_vs_ct["diff_of_medians"]) < m and lo > -m and hi < m
    if not c_vs_cs["passes_1_3"]:
        outcome = "Not selected (flexibility)"
    elif ct_matches:
        outcome = "Selected: time-trend-like"
    else:
        outcome = "Selected: change information"
    return {"margin": m, "C_vs_Cs": c_vs_cs, "C_vs_Ct": c_vs_ct, "Ct_matches_C": bool(ct_matches),
            "selected": outcome.startswith("Selected"), "outcome": outcome,
            "primary_metric": {k: float(np.median(v)) for k, v in means.items()}, "reporting_note": NOTE}


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--stage1", action="store_true")
    g.add_argument("--stage2", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    m = margin()
    if a.stage1:
        res = stage1({k: val_nse(k).mean(axis=1).values for k in ("A", "B", "C")}, m)
        path = OUT / "stage1_result.json"
    else:
        s1 = json.loads((OUT / "stage1_result.json").read_text())
        if not s1["C_beats_A"]:
            sys.exit("stage 2 is only run if stage 1 found that C beats A (prereg-itemC-v1 §6)")
        res = stage2({k: val_nse(k).mean(axis=1).values for k in ("C", "Cs", "Ct")}, m)
        path = OUT / "stage2_result.json"
    path.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
