"""Test experiments/write_final_report.py on a synthetic project tree (never reads real results)."""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import prereg_item9_analysis as i9  # noqa: E402
import prereg_itemC_analysis as ic  # noqa: E402
import write_final_report as w  # noqa: E402


def test_final_report():
    rng = np.random.default_rng(9)
    a = rng.uniform(0.5, 0.8, 18)
    j = lambda: rng.normal(0, 0.002, 18)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for d in ("docs/phase4/item9", "docs/phase4/item7", "docs/phase4/itemC", "experiments/pipeline",
                  "experiments/runs/model_S_fit_seed111111"):
            (t / d).mkdir(parents=True)
        (t / "docs/phase4/item9/noise_floor.json").write_text(json.dumps(
            {"sigma_A_val": 0.02, "floor": 0.019, "margin": 0.021}))
        (t / "docs/phase4/item9/selection_result.json").write_text(json.dumps(
            i9.selection({"A": a, "S": a + j(), "Ss": a + j(), "St": a + j()}, 0.021)))
        (t / "docs/phase4/itemC/stage1_result.json").write_text(json.dumps(
            ic.stage1({"A": a, "B": a + j(), "C": a + j()}, 0.021)))
        prim = {k: {"median": -1.0, "wilcoxon_p_one_sided": 0.01, "ci95_median": [-2, -0.5], "passes": True}
                for k in ("FC_vs_Bs", "FC_vs_Bt", "K0_vs_Bs", "K0_vs_Bt")}
        (t / "docs/phase4/item7/item7_result.json").write_text(json.dumps(
            {"outcome": "Partial", "partial_union_note": "union", "primary": prim,
             "b_own_direction": {"FC": prim["FC_vs_Bs"], "K0": prim["K0_vs_Bs"]},
             "h1_cross": {"FC": {"rho_B": -0.3, "ci95_rho_B_minus_Bs": [-0.5, 0.1]}}, "h2": None}))
        (t / "experiments/runs/model_S_fit_seed111111/beta.json").write_text(json.dumps(
            {"rows": ["parFC", "parK0"], "columns": ["u", "o"], "beta": [[-0.5, 0.1], [0.3, 0.0]]}))
        (t / "experiments/pipeline/state.json").write_text(json.dumps(
            {"cutoff": "2026-12-04T21:43:00-05:00", "stage_order": ["a", "b", "c", "d", "e"],
             "stages": {"a": {"status": "done"}, "b": {"status": "done"}, "c": {"status": "done"},
                        "d": {"status": "skipped: S Not selected"}, "e": {"status": "not completed: cutoff"}}}))
        w.ROOT = t
        out = t / "docs/final"
        info = w.build(out)
        txt = (out / "RESULTS_SUMMARY.md").read_text()
        assert info["comparisons"] == 5 and info["betas"] == 4, info
        assert "## Completed" in txt and "## Not completed" in txt and "## Exploratory" in txt
        assert "Not selected" in txt and "e: not completed: cutoff" in txt and "not evidence of no effect" in txt
        for f in ("comparisons.csv", "item7_primary.csv", "item7_secondary.csv", "beta.csv", "noise_floor.csv",
                  "primary_metrics.csv"):
            assert (out / f).exists(), f
    return info


if __name__ == "__main__":
    print(test_final_report(), "PASSED: final report writer (synthetic tree)")
