"""The default path for existing models is unchanged, apart from the two new config fields.

    python tests/test_default_path_unchanged.py      # or: pytest tests/test_default_path_unchanged.py

Since 2026-12-03, train.py writes "protocol" and "landuse_scaling" into config.json, and the code gained Model S,
S-shuffled, S-time and the validation protocol. This test proves that for the existing models (A, B, B-shuffled,
B-time), on the default (full) protocol, nothing else changed. It uses the saved seed-111111 runs on dataset-v2 and
trains nothing.

 1. CatchmentData(model) with defaults rebuilds each saved norm_stats.json exactly.
 2. train.make_config(...) rebuilds each saved config.json; check_A_v2.config_diff reports only the allowed fields,
    and those are exactly protocol = "full" and landuse_scaling = None.
 3. dhbv.build(...) has exactly the saved model.pt's tensor names and shapes (strict load).
 4. For Model A: train.simulate + train.evaluate with the default periods reproduce the saved simulated_q_mm.csv and
    metrics.csv byte for byte. This recomputes predictions of an existing run, including its already-reported test
    period; no new model is evaluated.
 5. check_A_v2.config_diff accepts the allowed fields and flags any other difference.
"""
import json
import sys
from pathlib import Path

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "experiments"))
import dhbv  # noqa: E402
from check_A_v2 import ALLOWED_CONFIG_DIFFS, config_diff  # noqa: E402
from data import PERIODS, CatchmentData, main_comparison_staids, verify_frozen_dataset  # noqa: E402
from train import evaluate, make_config, simulate  # noqa: E402

RUNS = ROOT / "experiments" / "runs"
EXISTING = {"A": "model_A_v2check_seed111111", "B": "model_B_v2_seed111111", "Bs": "model_Bs_v2_seed111111",
            "Bt": "model_Bt_v2_seed111111"}


def test_default_path_unchanged():
    tag = verify_frozen_dataset()
    st = main_comparison_staids()
    report = {}
    for m, run_name in EXISTING.items():
        run = RUNS / run_name
        saved_cfg = json.loads((run / "config.json").read_text())
        saved_stats = json.loads((run / "norm_stats.json").read_text())
        data = CatchmentData(st, m)
        assert json.loads(json.dumps(data.stats)) == saved_stats, f"{m}: normalization stats changed"
        assert data.n_scaling_covariates == 0
        cfg = {k: saved_cfg[k] for k in dhbv.DEFAULTS}
        new_cfg = json.loads(json.dumps(make_config(cfg, m, "full", saved_cfg["device"], st, PERIODS, data, tag)))
        allowed, other = config_diff(saved_cfg, new_cfg)
        assert not other, f"{m}: config differs outside the allowed fields: {other}"
        assert set(allowed) <= {"protocol", "landuse_scaling"}, (m, allowed)
        assert new_cfg["protocol"] == "full" and new_cfg["landuse_scaling"] is None, m
        model = dhbv.build(data.n_inputs, cfg, n_scaling_covariates=data.n_scaling_covariates)
        model.load_state_dict(torch.load(run / "model.pt", map_location="cpu"), strict=True)
        report[m] = {"config_fields_added": allowed, "n_inputs": data.n_inputs}
        if m == "A":
            model.eval()
            sim = simulate(model, data, cfg, "cpu")
            csv = pd.DataFrame(sim, index=data.dates, columns=data.staids).loc[PERIODS["train"][0]:PERIODS["test"][1]]
            assert csv.to_csv(float_format="%.4f").encode() == (run / "simulated_q_mm.csv").read_bytes(), \
                "A: simulated_q_mm.csv not reproduced"
            assert evaluate(data, sim).to_csv(index=False, float_format="%.4f").encode() == \
                (run / "metrics.csv").read_bytes(), "A: metrics.csv not reproduced"
            report[m]["simulation_and_metrics_reproduced"] = True

    base = {"dataset": "dataset-v2", "epochs": 50, "seed": 1}
    # a field absent from an old config and None in a new one is not a difference (dict.get returns None for both)
    assert config_diff(base, {**base, "protocol": "full", "landuse_scaling": None}) == (["protocol"], [])
    assert config_diff(base, {**base, "protocol": "validation", "landuse_scaling": {"covariates": ["x"]}}) == (
        ["landuse_scaling", "protocol"], [])
    assert config_diff(base, {**base, "dataset": "dataset-v1"}) == (["dataset"], [])
    assert config_diff(base, {**base, "epochs": 49}) == ([], ["epochs"])
    assert config_diff(base, {**base, "new_field": 1}) == ([], ["new_field"])
    assert ALLOWED_CONFIG_DIFFS == {"dataset", "protocol", "landuse_scaling"}
    return report


if __name__ == "__main__":
    import time
    t = time.time()
    print(json.dumps(test_default_path_unchanged()))
    print(f"PASSED: default path unchanged for A, B, B-shuffled, B-time apart from the new config fields "
          f"({time.time() - t:.1f} s)")
