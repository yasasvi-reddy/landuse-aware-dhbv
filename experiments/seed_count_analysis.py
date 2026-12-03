"""Seed-count analysis from EXISTING run outputs only (no training). docs/phase4/seed_count/.

    python experiments/seed_count_analysis.py

Inputs: test NSE per seed and catchment (experiments/runs/<run>/metrics.csv) for A (model_A_seed*, valid for v2),
B, B-shuffled and B-time on dataset-v2; training logs and file times for cost.

1. Seed-to-seed SD of per-catchment test NSE, per model, and of the per-catchment paired B - A difference.
2. How the seed component of uncertainty in the median paired difference shrinks with n = 5, 10, 20 seeds:
   (a) resampling the existing 5 seeds with replacement (bootstrap; underestimates spread for n > 5 because only 5
       distinct values exist per catchment), and (b) a parametric simulation drawing seeds from N(mean, SD) per
       catchment and model.
3. Power of the pre-registered B-over-A decision (criteria 1-3 of analysis_plan.md: diff of medians >= 0.021,
   Wilcoxon p < 0.05 positive, bootstrap 95% CI of the median paired difference excluding 0) when the true median
   difference is 0.021 or larger, for n = 5, 10, 15, 20 seeds, under two scenarios: (i) observed heterogeneity -
   true per-catchment differences keep the observed between-catchment spread of the 5-seed mean B - A differences,
   shifted so their median equals the true effect; (ii) uniform effect - every catchment improves by the same amount
   (best case). Seed noise per catchment and model is drawn from N(0, observed SD).
4. B-time seed 333333: per-catchment SDs and the B vs B-time comparison with and without it.
5. Cost: per-run training and wall-clock time from the logs (CPU, M1).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
from data import main_comparison_staids  # noqa: E402

RUNS = ROOT / "experiments" / "runs"
OUT = ROOT / "docs" / "phase4" / "seed_count"
SEEDS = [111111, 222222, 333333, 444444, 555555]
PREFIX = {"A": "model_A_seed", "B": "model_B_v2_seed", "Bs": "model_Bs_v2_seed", "Bt": "model_Bt_v2_seed"}
MARGIN = 0.021
RNG = np.random.default_rng(20261202)


def test_nse(m, seeds=SEEDS):
    st = main_comparison_staids()
    return pd.concat([pd.read_csv(RUNS / f"{PREFIX[m]}{s}" / "metrics.csv", dtype={"STAID": str})
                      .query("period == 'test'").set_index("STAID").nse.rename(s) for s in seeds], axis=1).loc[st]


def boot_ci_median(d, n_boot=2000, rng=RNG):
    idx = rng.integers(0, len(d), (n_boot, len(d)))
    return np.percentile(np.median(d[idx], axis=1), [2.5, 97.5])


def decision(a_means, b_means, rng):
    d = b_means - a_means
    c1 = np.median(b_means) - np.median(a_means) >= MARGIN
    p = wilcoxon(d).pvalue if np.any(d != 0) else 1.0
    c2 = p < 0.05 and np.median(d) > 0
    lo, hi = boot_ci_median(d, 1000, rng)
    c3 = lo > 0
    return c1, c2, c3


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    nse = {m: test_nse(m) for m in PREFIX}
    res = {}

    # 1. seed-to-seed SDs
    sd = pd.DataFrame({m: nse[m].std(axis=1, ddof=1) for m in PREFIX})
    diff_seed = nse["B"].values - nse["A"].values            # pairing by seed index (seeds are independent draws)
    sd["B_minus_A_per_seed_pairing"] = diff_seed.std(axis=1, ddof=1)
    sd["B_minus_A_of_5seed_means_SE"] = np.sqrt(sd.A ** 2 / 5 + sd.B ** 2 / 5)
    sd.to_csv(OUT / "seed_sd_per_catchment.csv", float_format="%.4f")
    res["seed_sd_per_catchment_median"] = sd.median().round(4).to_dict()
    res["seed_sd_per_catchment_max"] = sd.max().round(4).to_dict()
    agg = {m: nse[m].median(axis=0) for m in PREFIX}       # per-seed median over catchments
    res["per_seed_median_over_catchments"] = {m: [round(v, 4) for v in agg[m].values] for m in PREFIX}
    res["between_seed_sd_of_aggregate_median"] = {m: round(float(agg[m].std(ddof=1)), 4) for m in PREFIX}

    # observed primary quantities (5 seeds)
    mA, mB = nse["A"].mean(axis=1).values, nse["B"].mean(axis=1).values
    d_obs = mB - mA
    res["observed_median_paired_B_minus_A"] = round(float(np.median(d_obs)), 4)

    # 2. seed-component uncertainty of the median paired difference vs n seeds
    shrink = []
    muA, muB = nse["A"].mean(axis=1).values, nse["B"].mean(axis=1).values
    sA, sB = nse["A"].std(axis=1, ddof=1).values, nse["B"].std(axis=1, ddof=1).values
    for n in (5, 10, 20):
        boot, para = [], []
        for _ in range(4000):
            ia = RNG.integers(0, 5, (len(muA), n))
            ib = RNG.integers(0, 5, (len(muA), n))
            a = np.take_along_axis(nse["A"].values, ia, axis=1).mean(axis=1)
            b = np.take_along_axis(nse["B"].values, ib, axis=1).mean(axis=1)
            boot.append(np.median(b - a))
            a2 = (muA[:, None] + sA[:, None] * RNG.standard_normal((len(muA), n))).mean(axis=1)
            b2 = (muB[:, None] + sB[:, None] * RNG.standard_normal((len(muA), n))).mean(axis=1)
            para.append(np.median(b2 - a2))
        shrink.append({"n_seeds": n, "seed_sd_of_median_paired_diff_bootstrap": float(np.std(boot)),
                       "seed_sd_of_median_paired_diff_parametric": float(np.std(para))})
    # catchment-sampling component (does not shrink with seeds): bootstrap over catchments of the 5-seed means
    lo, hi = boot_ci_median(d_obs, 10000, np.random.default_rng(20261115))
    res["catchment_bootstrap_ci_median_paired_5seeds"] = [round(lo, 4), round(hi, 4)]
    res["catchment_bootstrap_sd_median_paired_5seeds"] = round(float(np.std(np.median(
        d_obs[np.random.default_rng(1).integers(0, 18, (10000, 18))], axis=1))), 4)
    pd.DataFrame(shrink).to_csv(OUT / "median_paired_diff_seed_sd_vs_n.csv", index=False, float_format="%.4f")
    res["seed_component_vs_n"] = [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
                                  for r in shrink]

    # 3. power of the pre-registered decision for true effects
    power = []
    scenarios = {"observed_heterogeneity": lambda delta: d_obs - np.median(d_obs) + delta,
                 "uniform_effect": lambda delta: np.full_like(d_obs, delta)}
    for (scen, make), delta in [(sc, dl) for sc in scenarios.items() for dl in (0.021, 0.03, 0.04)]:
        true_B = muA + make(delta)
        for n in (5, 10, 15, 20):
            hits = np.zeros(4)
            nsim = 400
            for _ in range(nsim):
                a = (muA[:, None] + sA[:, None] * RNG.standard_normal((18, n))).mean(axis=1)
                b = (true_B[:, None] + sB[:, None] * RNG.standard_normal((18, n))).mean(axis=1)
                c1, c2, c3 = decision(a, b, RNG)
                hits += [c1, c2, c3, c1 and c2 and c3]
            p = hits / nsim
            power.append({"scenario": scen, "true_median_diff": delta, "n_seeds": n, "P(crit1 margin)": p[0],
                          "P(crit2 Wilcoxon)": p[1], "P(crit3 CI)": p[2], "P(all three)": p[3]})
    pw = pd.DataFrame(power)
    pw.to_csv(OUT / "power_B_over_A.csv", index=False, float_format="%.3f")
    res["power"] = pw.round(3).to_dict(orient="records")

    # 4. B-time seed 333333
    bt_all, bt4 = nse["Bt"], nse["Bt"].drop(columns=333333)
    b5 = nse["B"].mean(axis=1)
    out4 = {}
    for name, bt in (("with_333333", bt_all), ("without_333333", bt4)):
        m = bt.mean(axis=1)
        d = (b5 - m).values
        out4[name] = {"Bt_primary_median_nse": round(float(m.median()), 4),
                      "Bt_seed_sd_per_catchment_median": round(float(bt.std(axis=1, ddof=1).median()), 4),
                      "Bt_between_seed_sd_aggregate_median": round(float(bt.median(axis=0).std(ddof=1)), 4),
                      "B_minus_Bt_diff_of_medians": round(float(b5.median() - m.median()), 4),
                      "B_minus_Bt_median_paired": round(float(np.median(d)), 4),
                      "B_minus_Bt_wilcoxon_p": round(float(wilcoxon(d).pvalue), 4),
                      "B_minus_Bt_ci95_median_paired": [round(v, 4) for v in boot_ci_median(
                          d, 10000, np.random.default_rng(20261115))],
                      "Bt_minus_A_median_paired": round(float(np.median(m.values - mA)), 4)}
    res["Bt_seed_333333"] = out4

    # 5. cost from logs
    cost = []
    for m, pre in PREFIX.items():
        for s in SEEDS:
            run = RUNS / f"{pre}{s}"
            tl = pd.read_csv(run / "train_log.csv")
            wall = (run / "metrics.csv").stat().st_mtime - (run / "config.json").stat().st_mtime
            cost.append({"model": m, "seed": s, "train_seconds": tl.seconds.sum(),
                         "median_epoch_s": tl.seconds.median(), "wall_min": wall / 60})
    cost = pd.DataFrame(cost)
    cost.to_csv(OUT / "run_cost_from_logs.csv", index=False, float_format="%.1f")
    res["cost"] = {"median_epoch_seconds": round(float(cost.median_epoch_s.median()), 1),
                   "median_wall_minutes_per_run": round(float(cost.wall_min.median()), 1),
                   "min_max_wall_minutes": [round(float(cost.wall_min.min()), 1),
                                            round(float(cost.wall_min.max()), 1)],
                   "note": "runs were executed two at a time on an 8-core M1 CPU (no GPU); per-epoch times "
                           "include memory-pressure slowdowns on some runs"}
    (OUT / "seed_count_analysis.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
