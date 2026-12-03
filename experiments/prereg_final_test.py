"""Pre-registered final stage: one test-period evaluation (WY2005-2023) of a selected candidate.

    python experiments/prereg_final_test.py --item 9    # S vs A          (prereg-item9-v1; only if S was Selected)
    python experiments/prereg_final_test.py --item C    # C vs A, C vs B  (prereg-itemC-v1; only if C was selected)

Candidate runs were retrained on WY1986-2004 with the same 10 seeds (train.py --protocol full; for S the land-use
reference is recomputed on WY1986-2004 by construction). Per catchment, the 10-seed mean test NSE (period "test" in
metrics.csv); criteria (a)-(c) with the fixed test-period margin delta = 0.021; percentile bootstrap, 10,000
resamples, default_rng(20261115) in the listed comparison order. Refuses to run unless the selection result says
the candidate was selected.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT / "models"))
from data import main_comparison_staids  # noqa: E402
from prereg_item9_analysis import BOOT_SEED, SEEDS, compare  # noqa: E402

RUNS = ROOT / "experiments" / "runs"
DELTA = 0.021
ITEMS = {
    "9": {"gate": ("docs/phase4/item9/selection_result.json", lambda r: r["outcome"] == "Selected"),
          "candidate": ("S", "model_S_final_seed"), "refs": [("A", "model_A_seed")],
          "out": "docs/phase4/item9/final_result.json"},
    "C": {"gate": ("docs/phase4/itemC/stage2_result.json", lambda r: r["selected"]),
          "candidate": ("C", "model_C_final_seed"), "refs": [("A", "model_A_seed"), ("B", "model_B_v2_seed")],
          "out": "docs/phase4/itemC/final_result.json"},
}


def test_nse(prefix, seeds=SEEDS, staids=None):
    st = staids or main_comparison_staids()
    cols = {s: pd.read_csv(RUNS / f"{prefix}{s}" / "metrics.csv", dtype={"STAID": str})
            .query("period == 'test'").set_index("STAID").nse.loc[st] for s in seeds}
    return pd.DataFrame(cols)


def final(cand_means, refs_means, margin=DELTA):
    rng = np.random.default_rng(BOOT_SEED)
    out = {"margin": margin, "comparisons": {}}
    for name, ref in refs_means.items():
        out["comparisons"][f"candidate_vs_{name}"] = compare(ref, cand_means, margin, rng)
    out["final_win"] = {k: v["passes_1_3"] for k, v in out["comparisons"].items()}
    out["reporting_note"] = ("Every comparison is reported as an effect size with its bootstrap 95% CI; failing to "
                             "pass is not evidence of no effect.")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--item", required=True, choices=list(ITEMS))
    a = ap.parse_args()
    cfg = ITEMS[a.item]
    gate_path, ok = cfg["gate"]
    if not (ROOT / gate_path).exists() or not ok(json.loads((ROOT / gate_path).read_text())):
        sys.exit(f"final stage not allowed: {gate_path} does not say the candidate was selected")
    cname, cprefix = cfg["candidate"]
    res = final(test_nse(cprefix).mean(axis=1).values,
                {n: test_nse(p).mean(axis=1).values for n, p in cfg["refs"]})
    res.update({"item": a.item, "candidate": cname, "primary_metric_test": {
        cname: float(np.median(test_nse(cprefix).mean(axis=1))),
        **{n: float(np.median(test_nse(p).mean(axis=1))) for n, p in cfg["refs"]}}})
    (ROOT / cfg["out"]).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
