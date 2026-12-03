"""Tests for the Model C controls (docs/phase4/preregistration/itemC_change_features.md, tag prereg-itemC-v1, §7).

    python tests/test_c_controls.py      # or: pytest tests/test_c_controls.py

Must pass before any C-shuffled or C-time run (the pipeline runs it, together with test_default_path_unchanged.py and
test_model_s_equivalence.py, and refuses to start the control runs otherwise). No training; no result is read.
 1. C, Cs and Ct have width 43; their weather, land-use level and static inputs are identical.
 2. Cs: per catchment, the 9 change features are C's yearly rows permuted across calendar years with seed
    20261115 + catchment index (recovered exactly from Cs's own normalization); the land-use levels are unchanged.
 3. Ct: the 9 change features are all the B-time ramp max(c - 1, 1985), z-scored with the run's training-period
    statistics (fit period under the validation protocol).
 4. Untrained forward pass of C, Cs and Ct on the training water years gives finite streamflow and parameters.
"""
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "preprocessing"))
import dhbv  # noqa: E402
from blocks import load_blocks  # noqa: E402
from data import (NN_DYNAMIC, PERIODS_VALIDATION, CatchmentData, _shuffle_years,  # noqa: E402
                  main_comparison_staids, verify_frozen_dataset)

LAG = list(NN_DYNAMIC["landuse_lag"])


def test_c_controls():
    verify_frozen_dataset()
    st = main_comparison_staids()
    fit = PERIODS_VALIDATION["train"]
    dc, ds, dt = (CatchmentData(st, m, train_period=fit) for m in ("C", "Cs", "Ct"))
    assert dc.n_inputs == ds.n_inputs == dt.n_inputs == 43
    lag_idx = [dc.dyn_names.index(v) for v in LAG]
    other = [i for i in range(dc.n_inputs) if i not in lag_idx]
    assert ds.dyn_names == dc.dyn_names
    assert dt.dyn_names == [f"year_ramp_for_{v}" if v in LAG else v for v in dc.dyn_names]
    assert np.array_equal(ds.xc_nn[..., other], dc.xc_nn[..., other]), "Cs changed a non-lag input"
    assert np.array_equal(dt.xc_nn[..., other], dc.xc_nn[..., other]), "Ct changed a non-lag input"

    years = dc.dates.year.to_numpy()
    for j, s in enumerate(st):
        lag = load_blocks(s, ("landuse_lag",))["landuse_lag"]
        seed = 20261115 + st.index(s)
        assert ds.permutations[s]["seed"] == seed and ds.permutations[s]["block"] == "landuse_lag"
        want, _ = _shuffle_years(lag, seed)
        for k, v in zip(lag_idx, LAG):
            mu, sd = ds.stats["dynamic"][v]
            got = ds.xc_nn[:, j, k].astype(np.float64) * (sd if sd > 1e-12 else 1.0) + mu
            assert np.allclose(got, want[v].to_numpy(float), atol=1e-4), (s, v)
            assert np.allclose(np.sort(want[v].groupby(want.index.year).first().to_numpy(float)),
                               np.sort(lag[v].groupby(lag.index.year).first().to_numpy(float))), (s, v)

    ramp = np.maximum(years - 1, 1985).astype(float)
    ref = (dt.dates >= fit[0]) & (dt.dates <= fit[1])
    mu, sd = float(ramp[ref].mean()), float(ramp[ref].std())
    for k, v in zip(lag_idx, LAG):
        assert np.allclose(dt.stats["dynamic"][f"year_ramp_for_{v}"], [mu, sd], rtol=1e-6), v
        assert np.allclose(dt.xc_nn[:, :, k], ((ramp - mu) / sd)[:, None], atol=1e-5), v

    cfg = dict(dhbv.DEFAULTS)
    out = {}
    for name, d in (("C", dc), ("Cs", ds), ("Ct", dt)):
        random.seed(1)
        np.random.seed(1)
        torch.manual_seed(1)
        model = dhbv.build(d.n_inputs, cfg)
        model.eval()
        w = cfg["warmup"]
        with torch.no_grad():
            for wy in (1986, 1995, 2004):
                s0, e0 = d.idx(f"{wy - 1}-10-01"), d.idx(f"{wy}-09-30")
                idx = np.arange(s0 - w, e0 + 1)
                q = model({"x_phy": torch.from_numpy(d.x_phy[idx]),
                           "xc_nn_norm": torch.from_numpy(d.xc_nn[idx])})["streamflow"]
                assert torch.isfinite(q).all(), (name, wy)
                p = dhbv.descaled_parameters(model, torch.from_numpy(d.xc_nn[idx]))
                assert all(np.isfinite(v).all() for v in p.values()), (name, wy)
        out[name] = {"n_inputs": d.n_inputs}
    return {"widths": out, "ct_ramp_fit_mean_sd": [mu, sd]}


if __name__ == "__main__":
    import time
    t = time.time()
    print(json.dumps(test_c_controls()))
    print(f"PASSED: C-shuffled and C-time controls ({time.time() - t:.1f} s)")
