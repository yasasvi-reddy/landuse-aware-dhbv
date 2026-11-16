"""Evaluate trained main-set models on the separately reported catchments (docs/phase4/analysis_plan.md).

    python experiments/eval_separate.py --models A B

These catchments were never in training: they are run with each seed's saved model and its saved normalization
statistics, as out-of-training catchments. Results are never pooled with the main set. B-shuffled is not evaluated
here: its permutation seeds are defined only for the main set.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "experiments"))
import dhbv  # noqa: E402
from data import CatchmentData  # noqa: E402
from train import evaluate, simulate  # noqa: E402

SEPARATE = {"08061540": "Rowlett Cr (imported water)", "02146750": "McAlpine Cr below McMullen (gauge step change)",
            "05427948": "Pheasant Branch (water balance cannot close)"}
SEEDS = [111111, 222222, 333333, 444444, 555555]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["A", "B"])
    a = ap.parse_args()
    rows = []
    for m in a.models:
        for s in SEEDS:
            run = ROOT / "experiments" / "runs" / f"model_{m}_seed{s}"
            cfg = json.loads((run / "config.json").read_text())
            data = CatchmentData(list(SEPARATE), m, stats=json.loads((run / "norm_stats.json").read_text()))
            model = dhbv.build(data.n_inputs, cfg)
            model.load_state_dict(torch.load(run / "model.pt", map_location="cpu"))
            rows.append(evaluate(data, simulate(model, data, cfg, "cpu")).assign(model=m, seed=s))
    d = pd.concat(rows)
    out = ROOT / "docs" / "phase4" / "comparison"
    d.to_csv(out / "separate_cases_by_seed.csv", index=False, float_format="%.4f")
    t = d[d.period == "test"].groupby(["STAID", "model"])[["nse", "kge", "kge_beta", "rmse"]].agg(["mean", "std"])
    t.to_csv(out / "separate_cases_test.csv", float_format="%.4f")
    print(t.round(3).to_string())


if __name__ == "__main__":
    main()
