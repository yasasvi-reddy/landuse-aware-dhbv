"""EXPLORATORY, IN-SAMPLE: FC and K0 trajectories of the existing dataset-v2 models vs urban fraction.

    python experiments/exploratory_fc_k0_vs_urban.py

Approved 2026-12-02 as the exploratory pre-step of item 7 (docs/phase4/preregistration/item7_fc_k0_vs_urban.md). NOT
confirmatory: the models were trained on these same years, the test period is not used, and nothing here may be used as
confirmation of H1/H2.

- Models: existing runs A (model_A_seed*, valid for v2), B, B-shuffled, B-time (model_*_v2_seed*), 5 seeds each.
  No training; each saved model is run forward only.
- Period: WY1986-2004 (the training years; in-sample). Each water year is computed like evaluation: a 365-day warm-up
  window, then the year. FC and K0 are averaged over the 16 HBV components, then per water year, then over seeds.
- Urban fraction: pct_urban as fed to B (/landuse, NLCD(c-1)), mean per water year.
- Per catchment and model: Spearman rho and Theil-Sen slope of the water-year parameter vs urban % (19 years); seed
  agreement of the slope sign; and the cross-catchment version of the planned confirmatory metric computed in-sample:
  change from WY1986-1998 to WY1999-2004 in parameter vs in urban %.
Outputs: docs/phase4/exploratory/*exploratory_in-sample*.
"""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr, theilslopes

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "preprocessing"))
import dhbv  # noqa: E402
from blocks import load_blocks  # noqa: E402
from data import CatchmentData, main_comparison_staids, verify_frozen_dataset  # noqa: E402

RUNS = ROOT / "experiments" / "runs"
OUT = ROOT / "docs" / "phase4" / "exploratory"
TAG = "exploratory_in-sample"
SEEDS = [111111, 222222, 333333, 444444, 555555]
PREFIX = {"A": "model_A_seed", "B": "model_B_v2_seed", "Bs": "model_Bs_v2_seed", "Bt": "model_Bt_v2_seed"}
LABEL = {"A": "A", "B": "B", "Bs": "B-shuffled", "Bt": "B-time"}
COLOR = {"A": "black", "B": "tab:red", "Bs": "tab:blue", "Bt": "tab:green"}
WYS = list(range(1986, 2005))          # training water years only
EARLY, LATE = range(1986, 1999), range(1999, 2005)


def wy_params(m, seed, st):
    run = RUNS / f"{PREFIX[m]}{seed}"
    cfg = json.loads((run / "config.json").read_text())
    data = CatchmentData(st, m, stats=json.loads((run / "norm_stats.json").read_text()))
    model = dhbv.build(data.n_inputs, cfg, n_scaling_covariates=data.n_scaling_covariates)
    model.load_state_dict(torch.load(run / "model.pt", map_location="cpu"))
    model.eval()
    w = cfg["warmup"]
    out = {"parFC": np.zeros((len(WYS), len(st))), "parK0": np.zeros((len(WYS), len(st)))}
    for i, wy in enumerate(WYS):
        s, e = data.idx(f"{wy - 1}-10-01"), data.idx(f"{wy}-09-30")
        xc = torch.from_numpy(data.xc_nn[s - w:e + 1])
        p = dhbv.descaled_parameters(model, xc)
        for k in out:
            out[k][i] = p[k][w:].mean(axis=-1).mean(axis=0)   # component mean, then water-year mean
    return out


def main():
    verify_frozen_dataset()
    OUT.mkdir(parents=True, exist_ok=True)
    st = main_comparison_staids()
    lu = {s: load_blocks(s, ("landuse",))["landuse"].pct_urban for s in st}
    urban = np.array([[lu[s].loc[f"{wy - 1}-10-01":f"{wy}-09-30"].mean() for s in st] for wy in WYS])

    traj, seedtraj = {}, {}
    for m in PREFIX:
        per_seed = [wy_params(m, sd, st) for sd in SEEDS]
        seedtraj[m] = per_seed
        traj[m] = {k: np.mean([ps[k] for ps in per_seed], axis=0) for k in ("parFC", "parK0")}

    rows, long = [], []
    for j, s in enumerate(st):
        u = urban[:, j]
        for m in PREFIX:
            for k in ("parFC", "parK0"):
                y = traj[m][k][:, j]
                rho = spearmanr(u, y).statistic
                slope = theilslopes(y, u).slope * 10                       # per 10 pp urban
                seed_signs = [np.sign(theilslopes(ps[k][:, j], u).slope) for ps in seedtraj[m]]
                rows.append({"STAID": s, "model": m, "param": k, "urban_change_pp": u[-1] - u[0],
                             "spearman_param_vs_urban": rho, "theilsen_slope_per_10pp": slope,
                             "seeds_with_same_sign_as_mean": int(sum(sg == np.sign(slope) for sg in seed_signs)),
                             "delta_param_late_minus_early": y[-len(LATE):].mean() - y[:len(EARLY)].mean(),
                             "delta_urban_late_minus_early": u[-len(LATE):].mean() - u[:len(EARLY)].mean()})
            for i, wy in enumerate(WYS):
                long.append({"STAID": s, "model": m, "water_year": wy, "urban_pct": u[i],
                             "FC": traj[m]["parFC"][i, j], "K0": traj[m]["parK0"][i, j]})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / f"{TAG}_fc_k0_vs_urban_per_catchment.csv", index=False, float_format="%.4f")
    pd.DataFrame(long).to_csv(OUT / f"{TAG}_fc_k0_water_year_means.csv", index=False, float_format="%.4f")

    summ = []
    for m in PREFIX:
        for k in ("parFC", "parK0"):
            g = t[(t.model == m) & (t.param == k)]
            xs = spearmanr(g.delta_urban_late_minus_early, g.delta_param_late_minus_early)
            summ.append({"model": m, "param": k,
                         "median_within_catchment_spearman": g.spearman_param_vs_urban.median(),
                         "n_catchments_positive_slope": int((g.theilsen_slope_per_10pp > 0).sum()),
                         "median_slope_per_10pp": g.theilsen_slope_per_10pp.median(),
                         "median_seeds_agreeing_on_sign": g.seeds_with_same_sign_as_mean.median(),
                         "cross_catchment_spearman_delta_param_vs_delta_urban": xs.statistic,
                         "cross_catchment_p_two_sided": xs.pvalue})
    summ = pd.DataFrame(summ)
    summ.to_csv(OUT / f"{TAG}_summary.csv", index=False, float_format="%.4f")

    for k, lab in (("parK0", "K0 (upper-zone recession, 1/d)"), ("parFC", "FC (soil storage, mm)")):
        fig, axes = plt.subplots(5, 4, figsize=(16, 18))
        for ax, (j, s) in zip(axes.flat, enumerate(st)):
            for m in PREFIX:
                ax.plot(urban[:, j], traj[m][k][:, j], "-o", ms=3, lw=1.2, color=COLOR[m], label=LABEL[m])
            ax.set_title(s, fontsize=10)
            ax.set_xlabel("urban % (as fed, WY mean)", fontsize=8)
            ax.set_ylabel(lab.split(" ")[0], fontsize=8)
            ax.tick_params(labelsize=7)
        for ax in axes.flat[len(st):]:
            ax.axis("off")
        h, lb = axes.flat[0].get_legend_handles_labels()
        fig.legend(h, lb, loc="lower right", fontsize=11)
        fig.suptitle(f"EXPLORATORY, IN-SAMPLE (training years WY1986-2004; not confirmation): {lab} vs urban %, "
                     "5-seed mean of water-year means", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, 0.97))
        fig.savefig(OUT / f"{TAG}_{k[3:]}_vs_urban.png", dpi=110)
        plt.close(fig)
    pd.set_option("display.width", 220)
    print(summ.round(3).to_string(index=False))
    print(t[t.model == "B"].pivot(index="STAID", columns="param",
                                  values=["spearman_param_vs_urban", "theilsen_slope_per_10pp",
                                          "seeds_with_same_sign_as_mean"]).round(3).to_string())


if __name__ == "__main__":
    main()
