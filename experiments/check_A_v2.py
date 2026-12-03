"""Step 2 of dataset-v2: does Model A rerun on v2 reproduce the v1 run exactly?

    python experiments/check_A_v2.py [--v1 model_A_seed111111] [--v2 model_A_v2check_seed111111]

Exact comparison (no tolerance) of: train_log losses and NaN counts, every tensor in model.pt, norm_stats.json, the
daily simulation (simulated_q_mm.csv) and metrics.csv. config.json may differ only in ALLOWED_CONFIG_DIFFS (dataset,
protocol, landuse_scaling). Writes docs/phase4/dataset-v2/model_A_v2_check.md and exits non-zero on any mismatch.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "experiments" / "runs"
# Config fields allowed to differ between a reference run and a rerun: the dataset tag (v1 -> v2), and the two fields
# train.py has written since 2026-12-03 ("protocol"; "landuse_scaling", None for A, B, Bs, Bt, C).
ALLOWED_CONFIG_DIFFS = {"dataset", "protocol", "landuse_scaling"}


def config_diff(c1, c2):
    """(allowed, disallowed) sorted lists of keys whose values differ between two config dicts."""
    diff = sorted(k for k in set(c1) | set(c2) if c1.get(k) != c2.get(k))
    return [k for k in diff if k in ALLOWED_CONFIG_DIFFS], [k for k in diff if k not in ALLOWED_CONFIG_DIFFS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1", default="model_A_seed111111")
    ap.add_argument("--v2", default="model_A_v2check_seed111111")
    a = ap.parse_args()
    r1, r2 = RUNS / a.v1, RUNS / a.v2
    res = {}
    t1, t2 = pd.read_csv(r1 / "train_log.csv"), pd.read_csv(r2 / "train_log.csv")
    res["train_log loss and nan_batches, 50 epochs"] = t1[["epoch", "loss", "nan_batches"]].equals(
        t2[["epoch", "loss", "nan_batches"]])
    m1, m2 = torch.load(r1 / "model.pt", map_location="cpu"), torch.load(r2 / "model.pt", map_location="cpu")
    res[f"model.pt: all {len(m1)} tensors bit-identical"] = m1.keys() == m2.keys() and all(
        torch.equal(m1[k], m2[k]) for k in m1)
    res["norm_stats.json"] = json.loads((r1 / "norm_stats.json").read_text()) == json.loads(
        (r2 / "norm_stats.json").read_text())
    res["simulated_q_mm.csv (file bytes)"] = (r1 / "simulated_q_mm.csv").read_bytes() == (
        r2 / "simulated_q_mm.csv").read_bytes()
    res["metrics.csv (file bytes)"] = (r1 / "metrics.csv").read_bytes() == (r2 / "metrics.csv").read_bytes()
    c1, c2 = json.loads((r1 / "config.json").read_text()), json.loads((r2 / "config.json").read_text())
    allowed, other = config_diff(c1, c2)
    res[f"config.json differs only in allowed fields {sorted(ALLOWED_CONFIG_DIFFS)} (allowed: {allowed}; "
        f"other: {other})"] = not other
    ok = all(res.values())
    lines = ["# Model A on dataset-v2: reproduction check (Step 2)", "",
             f"Seed 111111 rerun on `dataset-v2` (`experiments/runs/{a.v2}`) vs the v1 run (`experiments/runs/{a.v1}`),",
             "same settings, OMP_NUM_THREADS=4. Exact comparison, no tolerance (`experiments/check_A_v2.py`).", "",
             "| Output | Identical |", "|---|---|"] + [f"| {k} | {'yes' if v else '**NO**'} |" for k, v in res.items()]
    lines += ["", "Inputs: `/static`, `/weather` and `/target` are array-identical between v1 and v2 in all 21 files",
              "(`experiments/check_v1_v2.py`, [v1_v2_block_equality.csv](v1_v2_block_equality.csv)).", ""]
    if ok:
        lines += ["**Result: MATCH.** The Model A 5-seed results (`experiments/runs/model_A_seed*`,",
                  "`docs/phase3/multiseed/`) are valid for `dataset-v2`.",
                  "- Model A consumes no land-use-timing block, and this rerun reproduces the v1 run bit for bit.",
                  "- The v1 runs' `config.json` still says `dataset-v1`. That records where they ran, and is",
                  "  correct.",
                  "- They are used as the A baseline on v2 without retraining."]
    else:
        lines += ["**Result: MISMATCH.** Stop: the v1 Model A results are NOT carried over to v2."]
    (ROOT / "docs" / "phase4" / "dataset-v2" / "model_A_v2_check.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
