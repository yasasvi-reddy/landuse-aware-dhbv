"""Model S zero-scaling equivalence test (docs/phase4/preregistration/item9_structured_fc_k0_scaling.md).

    python tests/test_model_s_equivalence.py        # or: pytest tests/test_model_s_equivalence.py

With its four land-use scaling terms frozen at 0, Model S must reproduce Model A exactly. No training is run. The test
uses the trained weights of experiments/runs/model_A_seed111111 and dataset-v2, on the training water years only
(WY1986-2004); the test period is not computed.

Checks (all exact, bitwise):
 1. A's data path is unchanged: CatchmentData("A") rebuilds the saved normalization statistics of the A run, and its
    inputs are the first 28 columns of S's inputs.
 2. Same seed -> identical LSTM initialization in A and S; beta starts at exactly 0.
 3. Forward: with A's trained weights in both, S (beta = 0) gives identical daily FC and K0 and identical simulated
    streamflow for every training water year and catchment.
 4. Backward: one training-style minibatch (same seed, same windows, dropout active) gives identical loss and identical
    gradients for every LSTM weight; the frozen beta gets no gradient.
 5. With beta != 0 only the FC and K0 output channels change (all other parameters identical).
 6. S-shuffled: per catchment, its covariate values are the same 44 yearly values as S's, permuted across years, with
    the B-shuffled seeds (compared within 1e-7: covariates are stored as float32 relative to different references).
 7. S-time (reporting control): its first 28 inputs equal A's; both covariates are the same calendar-year ramp,
    max(c - 1, 1985), centred and scaled so that over the reference period its mean is 0 and its SD equals the pooled
    SD of S's urban covariate (checked against S's covariate computed independently); identical across catchments
    and columns; with beta frozen
    at 0 it reproduces Model A exactly (same initialization, bit-identical FC, K0 and streamflow on every training
    water year, identical loss and gradients on the same dropout minibatch).
Together, 2-4 (and 7 for S-time) imply that training S or S-time with beta frozen at 0 follows Model A step for step (same initialization, same
minibatches, same losses and gradients, same Adadelta updates, since a frozen parameter has no gradient or state).
"""
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "experiments"))
import dhbv  # noqa: E402
from data import CatchmentData, main_comparison_staids, verify_frozen_dataset  # noqa: E402
from dmg.models.criterion.rmse_comb_loss import RmseCombLoss  # noqa: E402
from train import window  # noqa: E402

RUN = ROOT / "experiments" / "runs" / "model_A_seed111111"


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def load_a_into_s(s_model, a_state):
    mapped = {(k.replace("nn_model.", "nn_model.lstm.", 1) if k.startswith("nn_model.") else k): v
              for k, v in a_state.items()}
    missing, unexpected = s_model.load_state_dict(mapped, strict=False)
    assert set(missing) == {"nn_model.beta", "nn_model.fc_mask", "nn_model.k0_mask"} and not unexpected, \
        (missing, unexpected)


def test_model_s_equivalence():
    verify_frozen_dataset()
    st = main_comparison_staids()
    cfg = json.loads((RUN / "config.json").read_text())
    stats_a = json.loads((RUN / "norm_stats.json").read_text())

    # 1. data paths
    da = CatchmentData(st, "A")
    assert json.loads(json.dumps(da.stats)) == stats_a, "A normalization stats changed"
    ds = CatchmentData(st, "S", stats=json.loads(json.dumps(stats_a)))
    assert ds.n_scaling_covariates == 2 and ds.n_inputs == da.n_inputs + 2
    assert np.array_equal(ds.xc_nn[..., :da.n_inputs], da.xc_nn), "S's LSTM inputs differ from A's"
    assert np.array_equal(ds.x_phy, da.x_phy) and np.array_equal(ds.y, da.y, equal_nan=True)

    # 2. initialization
    seed_all(111111)
    ma = dhbv.build(da.n_inputs, cfg)
    seed_all(111111)
    ms = dhbv.build(ds.n_inputs, cfg, n_scaling_covariates=2)
    sa = ma.state_dict()
    for k, v in ms.state_dict().items():
        if k.startswith("nn_model.lstm."):
            assert torch.equal(v, sa[k.replace("nn_model.lstm.", "nn_model.", 1)]), k
    assert torch.equal(ms.nn_model.beta, torch.zeros(2, 2))
    n_s_params = sum(p.numel() for p in ms.parameters())
    assert n_s_params == sum(p.numel() for p in ma.parameters()) + 4

    # 3. forward with trained A weights, beta frozen at 0, training water years only
    a_state = torch.load(RUN / "model.pt", map_location="cpu")
    ma.load_state_dict(a_state)
    load_a_into_s(ms, a_state)
    ms.nn_model.beta.requires_grad_(False)
    ma.eval()
    ms.eval()
    w = cfg["warmup"]
    with torch.no_grad():
        for wy in range(1986, 2005):
            s, e = da.idx(f"{wy - 1}-10-01"), da.idx(f"{wy}-09-30")
            idx = np.arange(s - w, e + 1)
            xp = torch.from_numpy(da.x_phy[idx])
            qa = ma({"x_phy": xp, "xc_nn_norm": torch.from_numpy(da.xc_nn[idx])})["streamflow"]
            qs = ms({"x_phy": xp, "xc_nn_norm": torch.from_numpy(ds.xc_nn[idx])})["streamflow"]
            assert torch.equal(qa, qs), f"streamflow differs in WY{wy}"
            pa = dhbv.descaled_parameters(ma, torch.from_numpy(da.xc_nn[idx]))
            ps = dhbv.descaled_parameters(ms, torch.from_numpy(ds.xc_nn[idx]))
            for k in pa:
                assert np.array_equal(pa[k], ps[k]), f"{k} differs in WY{wy}"

    # 4. backward on one training-style minibatch, dropout active
    ma.train()
    ms.train()
    loss_fn = RmseCombLoss({}, device="cpu", alpha=cfg["loss_alpha"])
    t0, t1 = da.idx(cfg["periods"]["train"][0]), da.idx(cfg["periods"]["train"][1])
    np.random.seed(7)
    basins = np.random.randint(0, len(st), cfg["batch_size"])
    starts = np.random.randint(t0, t1 - cfg["rho"] + 2, cfg["batch_size"])
    grads = []
    for model, data in ((ma, da), (ms, ds)):
        model.zero_grad()
        xp, xc, y = window(data, starts, basins, cfg)
        torch.manual_seed(99)                                   # identical dropout masks
        pred = model({"x_phy": xp, "xc_nn_norm": xc})["streamflow"][..., 0]
        loss = loss_fn(pred, y)
        loss.backward()
        rename = (lambda n: n.replace("nn_model.lstm.", "nn_model.", 1)) if model is ms else (lambda n: n)
        grads.append((loss.detach(), {rename(n): p.grad.clone()
                                      for n, p in model.named_parameters() if p.grad is not None}))
    (la, ga), (ls, gs) = grads
    assert torch.equal(la, ls), (la, ls)
    assert ga.keys() == gs.keys(), set(ga) ^ set(gs)
    for k in ga:
        assert torch.equal(ga[k], gs[k]), f"gradient differs: {k}"
    assert ms.nn_model.beta.grad is None

    # 5. non-zero beta moves only FC and K0 (both models in eval mode: no dropout)
    ma.eval()
    ms.eval()
    with torch.no_grad():
        ms.nn_model.beta.copy_(torch.tensor([[-2.0, -1.0], [3.0, 1.0]]))
        idx = np.arange(da.idx("2001-10-01") - w, da.idx("2002-09-30") + 1)
        pa = dhbv.descaled_parameters(ma, torch.from_numpy(da.xc_nn[idx]))
        ps = dhbv.descaled_parameters(ms, torch.from_numpy(ds.xc_nn[idx]))
        for k in pa:
            same = np.array_equal(pa[k], ps[k])
            assert same == (k not in ("parFC", "parK0")), f"{k}: changed={not same}"
        ms.nn_model.beta.zero_()

    # 6. S-shuffled covariates are a per-catchment permutation of S's yearly values
    dss = CatchmentData(st, "Ss")
    years = ds.dates.year.to_numpy()
    first_day = np.r_[True, years[1:] != years[:-1]]
    for j, s in enumerate(st):
        def yearly(d):   # sorted calendar-year urban fractions recovered from the covariate (float32 storage)
            return np.sort(d.xc_nn[first_day, j, -2].astype(np.float64) + d.stats["landuse_reference"][s]["pct_urban"])
        assert np.allclose(yearly(ds), yearly(dss), rtol=0, atol=1e-7), s
        assert dss.permutations[s]["seed"] == 20261115 + st.index(s)

    # 7. S-time
    dst = CatchmentData(st, "St", stats=json.loads(json.dumps(stats_a)))
    assert dst.n_scaling_covariates == 2 and np.array_equal(dst.xc_nn[..., :da.n_inputs], da.xc_nn)
    cov = dst.xc_nn[..., da.n_inputs:]
    assert np.array_equal(cov[..., 0], cov[..., 1]) and np.array_equal(cov, np.broadcast_to(cov[:, :1, :], cov.shape))
    r = dst.stats["time_ramp_reference"]
    ref = (dst.dates >= r["period"][0]) & (dst.dates <= r["period"][1])
    assert abs(float(cov[ref, 0, 0].astype(np.float64).mean())) < 1e-6
    s_urban = ds.xc_nn[ref, :, -2].astype(np.float64)                 # S's urban covariate over the same period
    assert ds.stats["landuse_reference_period"] == r["period"]
    target = float(s_urban.std())
    assert np.isclose(r["target_sd_s_urban_covariate"], target, rtol=1e-6, atol=0), (r, target)
    assert np.isclose(float(cov[ref, 0, 0].astype(np.float64).std()), target, rtol=1e-5, atol=0)
    yrs = dst.dates.year.to_numpy()
    for y in (1980, 1985, 1986, 1987, 2004):
        want = (max(y - 1, 1985) - r["mean"]) / r["sd"] * r["target_sd_s_urban_covariate"]
        assert np.allclose(cov[yrs == y, 0, 0], want, rtol=1e-6, atol=1e-9), y
    seed_all(111111)
    ma0 = dhbv.build(da.n_inputs, cfg)
    seed_all(111111)
    mt = dhbv.build(dst.n_inputs, cfg, n_scaling_covariates=2)
    sa0 = ma0.state_dict()
    for k, v in mt.state_dict().items():
        if k.startswith("nn_model.lstm."):
            assert torch.equal(v, sa0[k.replace("nn_model.lstm.", "nn_model.", 1)]), k
    load_a_into_s(mt, a_state)
    mt.nn_model.beta.requires_grad_(False)
    ma.eval()
    mt.eval()
    with torch.no_grad():
        for wy in range(1986, 2005):
            s0, e0 = da.idx(f"{wy - 1}-10-01"), da.idx(f"{wy}-09-30")
            idx = np.arange(s0 - w, e0 + 1)
            xp = torch.from_numpy(da.x_phy[idx])
            qa = ma({"x_phy": xp, "xc_nn_norm": torch.from_numpy(da.xc_nn[idx])})["streamflow"]
            qt = mt({"x_phy": xp, "xc_nn_norm": torch.from_numpy(dst.xc_nn[idx])})["streamflow"]
            assert torch.equal(qa, qt), f"S-time streamflow differs in WY{wy}"
            pa = dhbv.descaled_parameters(ma, torch.from_numpy(da.xc_nn[idx]))
            pt = dhbv.descaled_parameters(mt, torch.from_numpy(dst.xc_nn[idx]))
            for k in pa:
                assert np.array_equal(pa[k], pt[k]), f"S-time {k} differs in WY{wy}"
    ma.train()
    mt.train()
    tgrads = []
    for model, data, rename in ((ma, da, lambda n: n), (mt, dst, lambda n: n.replace("nn_model.lstm.", "nn_model.", 1))):
        model.zero_grad()
        xp, xc, y = window(data, starts, basins, cfg)
        torch.manual_seed(99)
        loss = loss_fn(model({"x_phy": xp, "xc_nn_norm": xc})["streamflow"][..., 0], y)
        loss.backward()
        tgrads.append((loss.detach(), {rename(n): p.grad.clone() for n, p in model.named_parameters()
                                       if p.grad is not None}))
    (la2, ga2), (lt, gt) = tgrads
    assert torch.equal(la2, lt) and ga2.keys() == gt.keys()
    for k in ga2:
        assert torch.equal(ga2[k], gt[k]), f"S-time gradient differs: {k}"
    assert mt.nn_model.beta.grad is None
    return {"n_params_A": sum(p.numel() for p in ma.parameters()), "n_params_S": n_s_params,
            "loss_A": float(la), "loss_S": float(ls), "loss_S_time": float(lt), "n_gradient_tensors_compared": len(ga),
            "S_time_ramp_reference": r}


if __name__ == "__main__":
    import resource
    import time
    t = time.time()
    info = test_model_s_equivalence()
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 30   # bytes on macOS
    print(json.dumps(info))
    print(f"PASSED: Model S and S-time with beta frozen at 0 reproduce Model A exactly "
          f"(runtime {time.time() - t:.1f} s, peak memory {rss:.2f} GB)")
