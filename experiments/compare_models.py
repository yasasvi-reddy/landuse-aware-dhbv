"""Compare multi-seed models per docs/phase4/analysis_plan.md (pre-registered).

    python experiments/compare_models.py --models A B Bs [--out docs/phase4/comparison]
    python experiments/compare_models.py --models A B Bs Bt --runs B=model_B_v2_seed Bs=model_Bs_v2_seed \
        Bt=model_Bt_v2_seed --out docs/phase4/comparison_v2          # dataset-v2 (followup_plan.md)

Run folders: experiments/runs/model_<X>_seed<seed>/ (5 seeds each). Computes, for each model, per-catchment 5-seed
mean ± std of test metrics; the primary metric (median over catchments of 5-seed mean test NSE); paired differences
vs A (and B vs Bs); Wilcoxon signed-rank (two-sided); bootstrap 95% CIs over catchments; the urban-change subset; the
post-change-years secondary analysis; the noise-floor comparison; and abnormal-seed flags.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "preprocessing"))
from blocks import annual  # noqa: E402
from data import PERIODS, main_comparison_staids  # noqa: E402
from metrics import nse  # noqa: E402

SEEDS = [111111, 222222, 333333, 444444, 555555]
NOISE_FLOOR = 0.021        # 2 * 0.016 * sqrt(2) / sqrt(5), from Model A multi-seed (analysis_plan.md)
SUBSET_PP = 5.0            # urban change 2004 -> 2023 threshold (pp)
POST_CHANGE_PP = 3.0       # post-change years: pct_urban exceeds its 2004 value by >= 3 pp
BOOT_N, BOOT_SEED = 10000, 20261115
COLS = ["nse", "kge", "kge_r", "kge_alpha", "kge_beta", "rmse"]


RUN_PREFIX = {}  # model -> run-folder prefix (default model_<X>_seed); set from --runs


def run_dir(m, s):
    return ROOT / "experiments" / "runs" / f"{RUN_PREFIX.get(m, f'model_{m}_seed')}{s}"


def load_model(m):
    frames = []
    for s in SEEDS:
        run = run_dir(m, s)
        d = pd.read_csv(run / "metrics.csv", dtype={"STAID": str})
        w = d.pivot(index="STAID", columns="period", values=COLS)
        w.columns = [f"{c}_{p}" for c, p in w.columns]
        w["nse_gap"] = w.nse_train - w.nse_test
        w["seed"] = s
        frames.append(w.reset_index())
    return pd.concat(frames)


def subset_and_years(staids):
    sub, years = [], {}
    for s in staids:
        a = annual(s)
        if a.pct_urban[2023] - a.pct_urban[2004] >= SUBSET_PP:
            sub.append(s)
            post = [y for y in range(2005, 2024) if a.pct_urban[y] - a.pct_urban[2004] >= POST_CHANGE_PP]
            years[s] = post
    return sub, years


def post_change_nse(m, staid, wys):
    """5-seed mean NSE over the given test water years for one catchment."""
    vals = []
    for s in SEEDS:
        run = run_dir(m, s)
        sim = pd.read_csv(run / "simulated_q_mm.csv", index_col=0, parse_dates=True)[staid]
        obs = _obs(staid)
        wy = sim.index.year + (sim.index.month >= 10)
        mask = wy.isin(wys)
        vals.append(nse(sim[mask].values, obs.reindex(sim.index)[mask].values))
    return float(np.mean(vals))


_OBS = {}


def _obs(staid):
    if staid not in _OBS:
        from blocks import load_blocks
        _OBS[staid] = load_blocks(staid, ("target",))["target"].q_mm_measured
    return _OBS[staid]


def boot_ci(x, y, rng):
    """95% CIs of (median(y) - median(x)) and of median(y - x), resampling catchments."""
    n = len(x)
    idx = rng.integers(0, n, (BOOT_N, n))
    dmed = np.median(y[idx], axis=1) - np.median(x[idx], axis=1)
    mdiff = np.median((y - x)[idx], axis=1)
    return np.percentile(dmed, [2.5, 97.5]), np.percentile(mdiff, [2.5, 97.5])


def compare(base, other, means, staids, rng):
    x, y = means[base].loc[staids, "nse_test"].values, means[other].loc[staids, "nse_test"].values
    d = y - x
    stat = wilcoxon(d) if np.any(d != 0) else None
    ci_dmed, ci_mdiff = boot_ci(x, y, rng)
    return {"n": len(staids), "median_nse_base": float(np.median(x)), "median_nse_other": float(np.median(y)),
            "diff_of_medians": float(np.median(y) - np.median(x)), "median_paired_diff": float(np.median(d)),
            "n_improved": int((d > 0).sum()), "wilcoxon_p": float(stat.pvalue) if stat else 1.0,
            "ci95_diff_of_medians": [float(v) for v in ci_dmed], "ci95_median_paired_diff": [float(v) for v in ci_mdiff],
            "exceeds_noise_floor": bool(np.median(y) - np.median(x) >= NOISE_FLOOR),
            # equivalence (followup_plan.md): |diff of medians| < floor and the CI of the median paired difference
            # lies within +/- floor
            "equivalent_within_noise_floor": bool(abs(np.median(y) - np.median(x)) < NOISE_FLOOR
                                                  and ci_mdiff[0] > -NOISE_FLOOR and ci_mdiff[1] < NOISE_FLOOR)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["A", "B", "Bs"])
    ap.add_argument("--out", default=str(ROOT / "docs" / "phase4" / "comparison"))
    ap.add_argument("--runs", nargs="*", default=[], help="MODEL=run-folder-prefix, e.g. B=model_B_v2_seed")
    a = ap.parse_args()
    RUN_PREFIX.update(dict(r.split("=", 1) for r in a.runs))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    staids = main_comparison_staids()
    raw = {m: load_model(m) for m in a.models}
    keep = ["nse_train", "nse_test", "nse_gap", "kge_test", "kge_r_test", "kge_alpha_test", "kge_beta_test",
            "rmse_test"]
    means = {m: raw[m].groupby("STAID")[keep].mean() for m in a.models}
    stds = {m: raw[m].groupby("STAID")[keep].std() for m in a.models}

    # aggregate table: per seed median/mean across catchments, then mean ± std over seeds
    agg_rows = []
    for m in a.models:
        by_seed = raw[m][raw[m].STAID.isin(staids)].groupby("seed")[keep].median()
        for c in keep:
            agg_rows.append({"model": m, "metric": c, "median_mean_over_seeds": by_seed[c].mean(),
                             "median_std_over_seeds": by_seed[c].std(),
                             "primary_median_of_5seed_means": float(means[m].loc[staids, c].median())})
    agg = pd.DataFrame(agg_rows)
    agg.to_csv(out / "aggregate.csv", index=False, float_format="%.4f")

    # abnormal-seed flags
    flags = []
    for m in a.models:
        by_seed = raw[m].groupby("seed").nse_test.median()
        for s in by_seed.index:
            others = by_seed.drop(s)
            if others.std() > 0 and abs(by_seed[s] - others.mean()) > 3 * others.std():
                flags.append(f"model {m} seed {s}: aggregate median test NSE {by_seed[s]:.3f} vs others "
                             f"{others.mean():.3f} ± {others.std():.3f}")

    per = []
    for m in a.models:
        t = means[m].add_suffix("_mean").join(stds[m].add_suffix("_std"))
        t.insert(0, "model", m)
        per.append(t.reset_index())
    pd.concat(per).to_csv(out / "per_catchment.csv", index=False, float_format="%.4f")

    sub, post_years = subset_and_years(staids)
    rng = np.random.default_rng(BOOT_SEED)
    pairs = [("A", m) for m in a.models if m != "A"]
    if "B" in a.models and "Bs" in a.models:
        pairs.append(("Bs", "B"))
    if "B" in a.models and "Bt" in a.models:
        pairs.append(("Bt", "B"))
    tests = {}
    for base, other in pairs:
        tests[f"{other}_vs_{base}"] = {"all18": compare(base, other, means, staids, rng),
                                       "subset": compare(base, other, means, sub, rng)}
    paired = pd.DataFrame({f"{o}-{b}": means[o].loc[staids, "nse_test"] - means[b].loc[staids, "nse_test"]
                           for b, o in pairs})
    paired["in_subset"] = paired.index.isin(sub)
    paired.to_csv(out / "paired_differences_test_nse.csv", float_format="%.4f")

    post = {m: {s: post_change_nse(m, s, post_years[s]) for s in sub if post_years[s]} for m in a.models}
    post_summary = {m: float(np.median(list(v.values()))) for m, v in post.items()}
    pd.DataFrame(post).to_csv(out / "post_change_years_nse.csv", float_format="%.4f")

    result = {"runs": {m: str(run_dir(m, "<seed>").relative_to(ROOT)) for m in a.models}, "subset": sub, "post_change_years": post_years, "noise_floor": NOISE_FLOOR, "tests": tests,
              "post_change_median_nse": post_summary, "abnormal_seed_flags": flags,
              "primary_metric": {m: float(means[m].loc[staids, "nse_test"].median()) for m in a.models}}
    (out / "comparison.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k != "post_change_years"}, indent=1))


if __name__ == "__main__":
    main()
