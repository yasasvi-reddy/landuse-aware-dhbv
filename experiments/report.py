"""Results report for one trained run: per-catchment metrics, aggregates, train/test gap, plausibility flags.

    python experiments/report.py experiments/runs/model_A_run1

Writes results.md, results_table.csv, loss_curve.png, hydrographs.png and parameter_check.csv into the run folder.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
import dhbv  # noqa: E402
from data import PERIODS, CatchmentData  # noqa: E402

# Plausibility flags (fixed before looking at results)
FLAG_TEST_NSE = 0.0         # test NSE below this: worse than the mean
FLAG_BETA = 0.20            # |beta - 1| above this: >20% volume bias
FLAG_GAP = 0.20             # train NSE - test NSE above this: likely overfitting / nonstationarity
BOUND_FRAC = 0.02           # parameter within 2% of its range edge for >50% of days: pinned at a bound


def parameter_check(run, cfg, data):
    model = dhbv.build(data.n_inputs, cfg, n_scaling_covariates=data.n_scaling_covariates)
    model.load_state_dict(torch.load(run / "model.pt", map_location="cpu"))
    model.eval()
    a, b = data.idx(PERIODS["train"][0]), data.idx(PERIODS["test"][1])
    xc = torch.from_numpy(data.xc_nn[a:b + 1])
    params = dhbv.descaled_parameters(model, xc)
    bounds = model.phy_model.parameter_bounds
    rows = []
    for name, v in params.items():  # v: [T, B, nmul]
        lo, hi = bounds[name]
        frac = (v.mean(axis=-1) - lo) / (hi - lo)  # component-mean, scaled 0..1
        for j, s in enumerate(data.staids):
            f = frac[:, j]
            rows.append({"STAID": s, "param": name, "mean": float(v[:, j].mean()), "lo": lo, "hi": hi,
                         "time_std": float(v[:, j].mean(axis=-1).std()),
                         "pinned_low": bool((f < BOUND_FRAC).mean() > 0.5),
                         "pinned_high": bool((f > 1 - BOUND_FRAC).mean() > 0.5)})
    return pd.DataFrame(rows)


def main(run):
    run = Path(run)
    cfg = json.loads((run / "config.json").read_text())
    m = pd.read_csv(run / "metrics.csv", dtype={"STAID": str})
    sel = pd.read_csv(ROOT / "docs" / "phase1" / "selected_catchments.csv", dtype={"STAID": str}).set_index("STAID")
    tr = m[m.period == "train"].set_index("STAID")
    te = m[m.period == "test"].set_index("STAID")
    t = pd.DataFrame({
        "cluster": sel.cluster.reindex(te.index), "name": sel.STANAME.reindex(te.index).str.title().str[:30],
        "nse_train": tr.nse, "nse_test": te.nse, "nse_gap": tr.nse - te.nse,
        "kge_test": te.kge, "r_test": te.kge_r, "alpha_test": te.kge_alpha, "beta_test": te.kge_beta,
        "rmse_test": te.rmse, "kge_train": tr.kge, "rmse_train": tr.rmse,
        "n_days_test": te.n_days, "n_days_train": tr.n_days})
    flags = []
    for s, r in t.iterrows():
        f = []
        if r.nse_test < FLAG_TEST_NSE:
            f.append("test NSE < 0")
        if abs(r.beta_test - 1) > FLAG_BETA:
            f.append(f"volume bias {100 * (r.beta_test - 1):+.0f}%")
        if r.nse_gap > FLAG_GAP:
            f.append(f"train-test NSE gap {r.nse_gap:.2f}")
        flags.append("; ".join(f))
    t["flags"] = flags

    data = CatchmentData(cfg["staids"], cfg["model"], stats=json.loads((run / "norm_stats.json").read_text()))
    pc = parameter_check(run, cfg, data)
    pc.to_csv(run / "parameter_check.csv", index=False, float_format="%.4f")
    pinned = pc[pc.pinned_low | pc.pinned_high]
    for s in t.index:
        p = pinned[pinned.STAID == s]
        if len(p):
            extra = "pinned: " + ", ".join(f"{q.param}({'low' if q.pinned_low else 'high'})" for q in p.itertuples())
            t.at[s, "flags"] = "; ".join(x for x in [t.at[s, "flags"], extra] if x)
    t.to_csv(run / "results_table.csv", float_format="%.3f")

    agg_cols = ["nse_train", "nse_test", "nse_gap", "kge_test", "r_test", "alpha_test", "beta_test", "rmse_test"]
    agg = pd.DataFrame({"median": t[agg_cols].median(), "mean": t[agg_cols].mean(),
                        "p25": t[agg_cols].quantile(0.25), "p75": t[agg_cols].quantile(0.75),
                        "min": t[agg_cols].min(), "max": t[agg_cols].max()}).T

    log = pd.read_csv(run / "train_log.csv")
    fig, ax = plt.subplots(figsize=(6, 3.5), constrained_layout=True)
    ax.plot(log.epoch, log.loss, marker="o", ms=3)
    ax.set_xlabel("epoch")
    ax.set_ylabel("training loss (RMSE comb.)")
    ax.set_title(f"Model {cfg['model']}: training loss")
    fig.savefig(run / "loss_curve.png", dpi=100)
    plt.close(fig)

    sim = pd.read_csv(run / "simulated_q_mm.csv", index_col=0, parse_dates=True)
    obs = pd.DataFrame(data.y, index=data.dates, columns=data.staids)
    show = list(t.sort_values("nse_test").index[[0, len(t) // 2, -1]])
    fig, axs = plt.subplots(len(show), 1, figsize=(11, 2.6 * len(show)), constrained_layout=True)
    for ax, s in zip(axs, show):
        sl = slice("2014-10-01", "2016-09-30")
        ax.plot(obs.loc[sl, s], color="k", lw=0.8, label="observed (measured days)")
        ax.plot(sim.loc[sl, s], color="tab:red", lw=0.8, label=f"Model {cfg['model']}")
        ax.set_title(f"{s} {t.at[s, 'name']}: test NSE {t.at[s, 'nse_test']:.2f}, KGE {t.at[s, 'kge_test']:.2f}")
        ax.set_ylabel("Q (mm/d)")
        ax.legend(fontsize=8)
    fig.savefig(run / "hydrographs.png", dpi=90)
    plt.close(fig)

    fmt = lambda x: f"{x:.2f}" if isinstance(x, (float, np.floating)) and np.isfinite(x) else str(x)  # noqa: E731
    lines = [f"# Model {cfg['model']} results ({run.name})", "",
             f"{len(t)} catchments; train {PERIODS['train'][0]}..{PERIODS['train'][1]}, test "
             f"{PERIODS['test'][0]}..{PERIODS['test'][1]}; metrics on measured days only.", "",
             "## Aggregate (across catchments)", "", "| stat | " + " | ".join(agg_cols) + " |",
             "|" + "---|" * (len(agg_cols) + 1)]
    lines += [f"| {i} | " + " | ".join(fmt(v) for v in row) + " |" for i, row in agg.iterrows()]
    cols = ["cluster", "nse_train", "nse_test", "nse_gap", "kge_test", "r_test", "alpha_test", "beta_test",
            "rmse_test", "flags"]
    lines += ["", "## Per catchment (sorted by test NSE)", "", "| STAID | " + " | ".join(cols) + " |",
              "|" + "---|" * (len(cols) + 1)]
    for s, r in t.sort_values("nse_test", ascending=False).iterrows():
        lines.append(f"| {s} | " + " | ".join(fmt(r[c]) for c in cols) + " |")
    lines += ["", f"Training: {len(log)} epochs, final loss {log.loss.iloc[-1]:.3f} (min {log.loss.min():.3f}); "
                  f"NaN batches: {int(log.nan_batches.sum())}. See loss_curve.png, hydrographs.png, "
                  "parameter_check.csv."]
    (run / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
