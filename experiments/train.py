"""Train and evaluate one δHBV model variant (A, B, Bs = B-shuffled control, Bt = B-time control, C, S = land-use-scaled FC/K0, Ss = S-shuffled, St = S-time) on the main-comparison catchments.

    python experiments/train.py --model A [--tag run1] [--epochs N] [--device cpu]

Protocol (docs/phase3/README.md):
  - Catchments: the 18 with main_comparison = True (docs/phase1/selected_catchments.csv).
  - Split: warm-up 1980-01-01..1985-09-30, train WY1986-2004, test WY2005-2023 (preprocessing/definitions.py).
  - Target: measured streamflow only; USGS-estimated days are NaN and are skipped by the loss and the metrics.
  - Training: hydroDL/dPLHBV minibatching. Each sample is a random catchment and a random 365-day window inside the
    training period, preceded by 365 warm-up days (no gradient). Iterations per epoch follow hydroDL's formula. Fixed
    epochs, no early stopping (there is no validation split, and the test period is never looked at during training).
  - Evaluation: one water year at a time, each with its own 365-day warm-up, the same conditions as training.
Outputs go to experiments/runs/model_<X>_<tag>/.
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from dmg.models.criterion.rmse_comb_loss import RmseCombLoss

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
import dhbv  # noqa: E402
from data import PERIODS, PERIODS_VALIDATION, CatchmentData, main_comparison_staids, verify_frozen_dataset  # noqa: E402
from metrics import all_metrics  # noqa: E402


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def window(data, starts, basins, cfg):
    """Tensors for samples starting at index `starts` (first predicted day), with cfg['warmup'] days before."""
    w, rho = cfg["warmup"], cfg["rho"]
    idx = np.stack([np.arange(s - w, s + rho) for s in starts], axis=1)  # [W, batch]
    xp = torch.from_numpy(data.x_phy[idx, basins[None, :]])
    xc = torch.from_numpy(data.xc_nn[idx, basins[None, :]])
    y = torch.from_numpy(data.y[idx[w:], basins[None, :]])
    return xp, xc, y


def train(data, cfg, out, device, periods=PERIODS):
    model = dhbv.build(data.n_inputs, cfg, device, n_scaling_covariates=data.n_scaling_covariates)
    opt = torch.optim.Adadelta(model.parameters())
    loss_fn = RmseCombLoss({}, device=device, alpha=cfg["loss_alpha"])
    t0, t1 = data.idx(periods["train"][0]), data.idx(periods["train"][1])
    nb, n_train_days = len(data.staids), t1 - t0 + 1
    n_iter = int(np.ceil(np.log(0.01) / np.log(1 - cfg["batch_size"] * cfg["rho"] / nb / n_train_days)))
    log = []
    print(f"training: {nb} catchments, {n_train_days} train days, {n_iter} iterations/epoch, {cfg['epochs']} epochs")
    for ep in range(1, cfg["epochs"] + 1):
        model.train()
        losses, nan_batches, tic = [], 0, time.time()
        for _ in range(n_iter):
            basins = np.random.randint(0, nb, cfg["batch_size"])
            starts = np.random.randint(t0, t1 - cfg["rho"] + 2, cfg["batch_size"])
            xp, xc, y = window(data, starts, basins, cfg)
            if torch.isnan(y).all():
                continue
            pred = model({"x_phy": xp.to(device), "xc_nn_norm": xc.to(device)})["streamflow"][..., 0]
            loss = loss_fn(pred, y.to(device))
            if not torch.isfinite(loss):
                nan_batches += 1
                continue
            opt.zero_grad()
            loss.backward()
            opt.step()
            losses.append(loss.item())
        rec = {"epoch": ep, "loss": float(np.mean(losses)) if losses else np.nan, "nan_batches": nan_batches,
               "seconds": round(time.time() - tic, 1)}
        log.append(rec)
        print(rec, flush=True)
        pd.DataFrame(log).to_csv(out / "train_log.csv", index=False)
    torch.save(model.state_dict(), out / "model.pt")
    if hasattr(model.nn_model, "beta"):  # Model S: learned global land-use shifts (rows FC, K0; columns covariates)
        (out / "beta.json").write_text(json.dumps({"rows": ["parFC", "parK0"], "columns": data.scaling_names,
                                                   "beta": model.nn_model.beta.detach().cpu().tolist()}, indent=1))
    return model, pd.DataFrame(log)


def simulate(model, data, cfg, device, periods=PERIODS):
    """Daily simulated streamflow [T, B] (NaN outside simulated water years), one water year at a time."""
    model.eval()
    sim = np.full(data.y.shape, np.nan, dtype=np.float32)
    basins = np.arange(len(data.staids))
    first_wy = pd.Timestamp(periods["train"][0]).year + 1
    last_wy = pd.Timestamp(periods[eval_periods(periods)[-1]][1]).year    # never beyond the last evaluated period
    w = cfg["warmup"]
    with torch.no_grad():
        for wy in range(first_wy, last_wy + 1):
            s, e = data.idx(f"{wy - 1}-10-01"), data.idx(f"{wy}-09-30")
            idx = np.arange(s - w, e + 1)
            xp = torch.from_numpy(data.x_phy[idx][:, basins])
            xc = torch.from_numpy(data.xc_nn[idx][:, basins])
            pred = model({"x_phy": xp.to(device), "xc_nn_norm": xc.to(device)})["streamflow"][..., 0]
            sim[s:e + 1] = pred.cpu().numpy()
    return sim


def eval_periods(periods):
    return [p for p in ("train", "val", "test") if p in periods]


def evaluate(data, sim, periods=PERIODS):
    rows = []
    for period in eval_periods(periods):
        a, b = data.idx(periods[period][0]), data.idx(periods[period][1])
        for j, s in enumerate(data.staids):
            rows.append({"STAID": s, "period": period, **all_metrics(sim[a:b + 1, j], data.y[a:b + 1, j]),
                         "obs_mean_mm_d": float(np.nanmean(data.y[a:b + 1, j])),
                         "sim_mean_mm_d": float(np.nanmean(np.where(np.isfinite(data.y[a:b + 1, j]),
                                                                    sim[a:b + 1, j], np.nan)))})
    return pd.DataFrame(rows)


def make_config(cfg, model, protocol, device, staids, periods, data, dataset_tag):
    """Run configuration written to config.json. "protocol" and "landuse_scaling" were added 2026-12-03; every other
    field is as before (tests/test_default_path_unchanged.py)."""
    scaling = None
    if data.n_scaling_covariates:
        ref = data.stats.get("time_ramp_reference", {}).get("period") or data.stats.get("landuse_reference_period")
        scaling = {"covariates": data.scaling_names, "reference_period": ref, "beta_init": 0.0}
    return {**cfg, "model": model, "staids": staids, "periods": periods, "protocol": protocol,
            "dynamic_params": dhbv.DYNAMIC_PARAMS, "nn_dynamic_inputs": data.dyn_names,
            "nn_static_inputs": data.static_names, "n_inputs": data.n_inputs,
            "target": "q_mm_measured (USGS-estimated days masked)", "device": device, "dataset": dataset_tag,
            "landuse_shuffle_permutations": data.permutations or None, "landuse_scaling": scaling,
            "torch": torch.__version__}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=["A", "B", "Bs", "Bt", "C", "Cs", "Ct", "S", "Ss", "St"])
    ap.add_argument("--protocol", choices=["full", "validation"], default="full",
                    help="full: train WY1986-2004, evaluate train+test; validation: fit WY1986-1998, evaluate "
                         "fit+validation WY1999-2004 only (docs/phase4/followup_plan.md); the test period is never "
                         "simulated")
    ap.add_argument("--tag", default="run1")
    ap.add_argument("--epochs", type=int)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--seed", type=int, help="override the default seed (multi-seed runs)")
    a = ap.parse_args()
    cfg = dict(dhbv.DEFAULTS)
    if a.epochs:
        cfg["epochs"] = a.epochs
    if a.seed is not None:
        cfg["seed"] = a.seed
    seed_all(cfg["seed"])
    out = ROOT / "experiments" / "runs" / f"model_{a.model}_{a.tag}"
    out.mkdir(parents=True, exist_ok=True)

    dataset_tag = verify_frozen_dataset()
    staids = main_comparison_staids()
    periods = PERIODS_VALIDATION if a.protocol == "validation" else PERIODS
    data = CatchmentData(staids, a.model, train_period=periods["train"])
    data.save_stats(out / "norm_stats.json")
    (out / "config.json").write_text(json.dumps(make_config(cfg, a.model, a.protocol, a.device, staids, periods,
                                                            data, dataset_tag), indent=1))

    model, log = train(data, cfg, out, a.device, periods)
    sim = simulate(model, data, cfg, a.device, periods)
    pd.DataFrame(sim, index=data.dates, columns=data.staids).loc[periods["train"][0]:periods[eval_periods(periods)[-1]][1]] \
        .to_csv(out / "simulated_q_mm.csv", float_format="%.4f")
    res = evaluate(data, sim, periods)
    res.to_csv(out / "metrics.csv", index=False, float_format="%.4f")
    print(res.groupby("period")[["nse", "kge", "rmse"]].median())


if __name__ == "__main__":
    main()
