"""Pre-registered selection-stage analysis for item 9 (docs/phase4/preregistration/item9_structured_fc_k0_scaling.md,
tag prereg-item9-v1).

    python experiments/prereg_item9_analysis.py --noise-floor     # step 1: reads ONLY the A runs; commit the output
    python experiments/prereg_item9_analysis.py --selection       # step 2: only after the noise floor is committed

Runs: experiments/runs/model_<A|S|Ss|St>_fit_seed<seed> (--protocol validation; 10 seeds). Metric: validation-period
NSE (period "val" in metrics.csv), per catchment, 10-seed mean. Nothing in the test period is read.

Step 1: sigma_A,val = between-seed SD of A's validation median (median over catchments, per seed); floor =
2 * sigma * sqrt(2) / sqrt(10); margin = max(0.021, floor). Written to docs/phase4/item9/noise_floor.json.
Step 2 refuses to run unless that file exists and is committed in git. Criteria 1-4 (analysis_plan.md, two-sided
Wilcoxon, percentile bootstrap of catchments, 10,000 resamples, default_rng(20261115)); S vs S-time interpretation
rule (equivalence within +/- margin); secondary results.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
from data import main_comparison_staids  # noqa: E402

SEEDS = [111111, 222222, 333333, 444444, 555555, 666666, 777777, 888888, 999999, 101010]
RUNS = ROOT / "experiments" / "runs"
OUT = ROOT / "docs" / "phase4" / "item9"
DELTA = 0.021
N_BOOT, BOOT_SEED = 10000, 20261115


def val_nse(m, runs=RUNS, seeds=SEEDS, staids=None):
    """DataFrame [catchment x seed] of validation-period NSE."""
    st = staids or main_comparison_staids()
    cols = {}
    for s in seeds:
        d = pd.read_csv(runs / f"model_{m}_fit_seed{s}" / "metrics.csv", dtype={"STAID": str})
        d = d[d.period == "val"].set_index("STAID").nse
        cols[s] = d.loc[st]
    return pd.DataFrame(cols)


def noise_floor(a_nse):
    """a_nse: [catchment x seed] validation NSE of A."""
    per_seed_median = a_nse.median(axis=0)
    sigma = float(per_seed_median.std(ddof=1))
    floor = 2 * sigma * np.sqrt(2) / np.sqrt(a_nse.shape[1])
    return {"sigma_A_val": sigma, "floor": float(floor), "margin": float(max(DELTA, floor)),
            "per_seed_median_A_val": [float(v) for v in per_seed_median], "n_seeds": int(a_nse.shape[1])}


def compare(base, other, margin, rng):
    """Criteria 1-3 of analysis_plan.md for `other` over `base` (per-catchment seed means)."""
    x, y = np.asarray(base, float), np.asarray(other, float)
    d = y - x
    p = float(wilcoxon(d).pvalue) if np.any(d != 0) else 1.0
    idx = rng.integers(0, len(d), (N_BOOT, len(d)))
    ci_dmed = np.percentile(np.median(y[idx], axis=1) - np.median(x[idx], axis=1), [2.5, 97.5])
    ci = np.percentile(np.median(d[idx], axis=1), [2.5, 97.5])
    dmed = float(np.median(y) - np.median(x))
    c1, c2, c3 = dmed >= margin, (p < 0.05 and np.median(d) > 0), ci[0] > 0
    return {"diff_of_medians": dmed, "median_paired_diff": float(np.median(d)), "n_improved": int((d > 0).sum()),
            "wilcoxon_p_two_sided": p, "ci95_median_paired_diff": [float(v) for v in ci],
            "ci95_diff_of_medians": [float(v) for v in ci_dmed],
            "crit1_margin": bool(c1), "crit2_wilcoxon": bool(c2), "crit3_ci": bool(c3),
            "passes_1_3": bool(c1 and c2 and c3)}


def selection(means, margin):
    """means: {"A"|"S"|"Ss"|"St": per-catchment seed-mean validation NSE (aligned arrays)}."""
    rng = np.random.default_rng(BOOT_SEED)
    s_vs_a = compare(means["A"], means["S"], margin, rng)
    s_vs_ss = compare(means["Ss"], means["S"], margin, rng)
    selected = s_vs_a["passes_1_3"] and s_vs_ss["passes_1_3"]                  # criterion 4
    s_vs_st = compare(means["St"], means["S"], margin, rng)
    dmed = s_vs_st["diff_of_medians"]
    lo, hi = s_vs_st["ci95_median_paired_diff"]
    if abs(dmed) < margin and lo > -margin and hi < margin:
        attribution = "S-time matches S: any gain of S is attributed to a time trend, not to land use"
    elif s_vs_st["passes_1_3"]:
        attribution = "S beats S-time: gain attributed to land use beyond a time trend"
    else:
        attribution = "inconclusive"
    return {"margin": margin, "S_vs_A": s_vs_a, "S_vs_Ss": s_vs_ss,
            "outcome": "Selected" if selected else "Not selected",
            "S_vs_St": s_vs_st, "S_vs_St_attribution": attribution,
            "primary_metric": {m: float(np.median(v)) for m, v in means.items()},
            "reporting_note": "Every comparison is reported as an effect size with its bootstrap 95% CI; failing to "
                              "pass is not evidence of no effect."}


def _committed(path):
    r = subprocess.run(["git", "ls-files", "--error-unmatch", str(path.relative_to(ROOT))], cwd=ROOT,
                       capture_output=True)
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(path.relative_to(ROOT))], cwd=ROOT)
    return r.returncode == 0 and clean.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--noise-floor", action="store_true")
    g.add_argument("--selection", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    nf_path = OUT / "noise_floor.json"
    if a.noise_floor:
        nf = noise_floor(val_nse("A"))
        nf_path.write_text(json.dumps(nf, indent=1))
        print(json.dumps(nf, indent=1))
        print("Commit this file before running --selection.")
        return
    if not nf_path.exists() or not _committed(nf_path):
        sys.exit("noise_floor.json must exist and be committed before any S, S-shuffled or S-time result is opened")
    margin = json.loads(nf_path.read_text())["margin"]
    means = {m: val_nse(m).mean(axis=1).values for m in ("A", "S", "Ss", "St")}
    res = selection(means, margin)
    (OUT / "selection_result.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
