"""Aggregate a multi-seed run: per-catchment and aggregate mean ± std across seeds, and the seed noise floor.

    python experiments/multi_seed_report.py --model A --runs experiments/runs/model_A_seed* [--out docs/phase3/...]

Per catchment: mean and std over seeds of NSE (train, test), the train-test NSE gap, KGE and its components
(r, alpha, beta), and RMSE (test). Aggregate: for each seed, the median (and mean) across catchments; then the
mean and std of those across seeds. The between-seed std of the aggregate median test NSE is the noise floor that
differences between models must clear.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

COLS = ["nse", "kge", "kge_r", "kge_alpha", "kge_beta", "rmse"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    frames = []
    for r in a.runs:
        r = Path(r)
        seed = json.loads((r / "config.json").read_text())["seed"]
        m = pd.read_csv(r / "metrics.csv", dtype={"STAID": str})
        w = m.pivot(index="STAID", columns="period", values=COLS)
        w.columns = [f"{c}_{p}" for c, p in w.columns]
        w["nse_gap"] = w.nse_train - w.nse_test
        w["seed"] = seed
        frames.append(w.reset_index())
    d = pd.concat(frames)
    keep = ["nse_train", "nse_test", "nse_gap", "kge_test", "kge_r_test", "kge_alpha_test", "kge_beta_test",
            "rmse_test"]
    per = d.groupby("STAID")[keep].agg(["mean", "std"])
    per.columns = [f"{c}_{s}" for c, s in per.columns]
    per.to_csv(out / f"model_{a.model}_multiseed_per_catchment.csv", float_format="%.4f")
    by_seed = d.groupby("seed")[keep].agg(["median", "mean"])
    by_seed.columns = [f"{c}_{s}" for c, s in by_seed.columns]
    by_seed.to_csv(out / f"model_{a.model}_multiseed_aggregate_by_seed.csv", float_format="%.4f")
    agg = by_seed.agg(["mean", "std"]).T
    agg.to_csv(out / f"model_{a.model}_multiseed_aggregate.csv", float_format="%.4f")
    floor = {"n_seeds": int(d.seed.nunique()), "n_catchments": int(d.STAID.nunique()),
             "aggregate_median_test_nse_mean": float(by_seed.nse_test_median.mean()),
             "aggregate_median_test_nse_between_seed_std": float(by_seed.nse_test_median.std()),
             "per_catchment_test_nse_std_median": float(per.nse_test_std.median()),
             "per_catchment_test_nse_std_max": float(per.nse_test_std.max())}
    (out / f"model_{a.model}_noise_floor.json").write_text(json.dumps(floor, indent=1))
    pd.set_option("display.width", 250)
    print(per.round(3).to_string())
    print(agg.round(4).to_string())
    print(json.dumps(floor, indent=1))


if __name__ == "__main__":
    main()
