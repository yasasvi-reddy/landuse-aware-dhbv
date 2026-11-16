"""EXPLORATORY diagnostics on saved simulations (no training), docs/phase4/followup_plan.md. Not confirmatory.

    python experiments/diagnose_v2.py [--out docs/phase4/comparison_v2]

For A (dataset-v1 runs, valid for v2 per dataset-v2/model_A_v2_check.md), B, B-shuffled and B-time on dataset-v2,
5 seeds each:
  1. Flow-regime signatures on the test period (measured days only), per catchment, 5-seed mean of each metric:
     - FHV: % bias of the high-flow segment of the flow-duration curve (exceedance < 0.02), Yilmaz et al. (2008).
     - FLV: % bias of the low-flow segment (exceedance 0.7-1.0, log space), Yilmaz et al. (2008); flows floored at
       0.001 mm/d before the log.
     - Richards-Baker flashiness index of observed and simulated flow, on day pairs where both days are measured.
  2. Per-water-year volume ratio (simulated / observed mean over measured days, 5-seed mean simulation) for WY1986-2023,
     against observed urban fraction (unlagged Annual NLCD of the water year's calendar year, from /annual), plotted
     per catchment.
  3. B on dataset-v1 vs B on dataset-v2: per-catchment 5-seed mean test NSE (descriptive).
"""
import argparse
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "preprocessing"))
from blocks import annual, load_blocks  # noqa: E402
from data import main_comparison_staids  # noqa: E402

SEEDS = [111111, 222222, 333333, 444444, 555555]
RUNS = ROOT / "experiments" / "runs"
MODELS = {"A": "model_A_seed", "B": "model_B_v2_seed", "Bs": "model_Bs_v2_seed", "Bt": "model_Bt_v2_seed"}
LABEL = {"A": "A", "B": "B", "Bs": "B-shuffled", "Bt": "B-time"}
COLOR = {"A": "black", "B": "tab:red", "Bs": "tab:blue", "Bt": "tab:green"}
TEST = ("2004-10-01", "2023-09-30")
EPS = 0.001


def fhv(sim, obs):
    s, o = np.sort(sim)[::-1], np.sort(obs)[::-1]
    n = max(1, int(np.round(0.02 * len(o))))
    return 100 * (s[:n] - o[:n]).sum() / o[:n].sum()


def flv(sim, obs):
    s, o = np.log(np.maximum(np.sort(sim), EPS)), np.log(np.maximum(np.sort(obs), EPS))
    n = max(2, int(np.round(0.3 * len(o))))
    s, o = s[:n], o[:n]                       # lowest 30% (exceedance 0.7-1.0)
    qs, qo = (s - s.min()).sum(), (o - o.min()).sum()
    return -100 * (qs - qo) / qo if qo > 0 else np.nan


def rb(q, pair_ok):
    d = np.abs(np.diff(q))[pair_ok]
    return d.sum() / q[1:][pair_ok].sum()


def load_sims(m):
    return [pd.read_csv(RUNS / f"{MODELS[m]}{s}" / "simulated_q_mm.csv", index_col=0, parse_dates=True)
            for s in SEEDS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "phase4" / "comparison_v2"))
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    st = main_comparison_staids()
    sims = {m: load_sims(m) for m in MODELS}
    obs = {s: load_blocks(s, ("target",))["target"].q_mm_measured for s in st}

    # 1. signatures (test period)
    rows = []
    for s in st:
        o = obs[s].loc[TEST[0]:TEST[1]]
        ok = o.notna().to_numpy()
        pair_ok = ok[1:] & ok[:-1]
        ov = o.to_numpy()
        r = {"STAID": s, "rb_obs": rb(np.nan_to_num(ov), pair_ok)}
        for m in MODELS:
            vals = []
            for d in sims[m]:
                sv = d[s].loc[TEST[0]:TEST[1]].to_numpy()
                vals.append((fhv(sv[ok], ov[ok]), flv(sv[ok], ov[ok]), rb(sv, pair_ok)))
            v = np.mean(vals, axis=0)
            r[f"fhv_{m}"], r[f"flv_{m}"], r[f"rb_{m}"] = v
            r[f"rb_ratio_{m}"] = v[2] / r["rb_obs"]
        rows.append(r)
    sig = pd.DataFrame(rows).set_index("STAID")
    sig.to_csv(out / "exploratory_signatures_test.csv", float_format="%.4f")

    # 2. per-water-year volume ratio vs observed urban fraction
    yr = []
    for s in st:
        an = annual(s)
        for wy in range(1986, 2024):
            o = obs[s].loc[f"{wy - 1}-10-01":f"{wy}-09-30"]
            ok = o.notna()
            if ok.sum() < 200:
                continue
            r = {"STAID": s, "water_year": wy, "period": "test" if wy >= 2005 else "train",
                 "urban_pct_nlcd_of_wy": float(an.at[wy, "pct_urban"]), "measured_days": int(ok.sum())}
            for m in MODELS:
                sm = np.mean([d[s].loc[o.index][ok].mean() for d in sims[m]])
                r[f"volume_ratio_{m}"] = sm / o[ok].mean()
            yr.append(r)
    yr = pd.DataFrame(yr)
    yr.to_csv(out / "exploratory_volume_ratio_by_year.csv", index=False, float_format="%.4f")
    from scipy.stats import spearmanr
    trend = []
    for s, g in yr.groupby("STAID"):
        r = {"STAID": s}
        for m in MODELS:
            r[f"spearman_vr_vs_urban_{m}"] = spearmanr(g.urban_pct_nlcd_of_wy, g[f"volume_ratio_{m}"]).statistic
        trend.append(r)
    trend = pd.DataFrame(trend).set_index("STAID")
    trend.to_csv(out / "exploratory_volume_ratio_vs_urban_spearman.csv", float_format="%.3f")

    fig, axes = plt.subplots(5, 4, figsize=(16, 18))
    for ax, (s, g) in zip(axes.flat, yr.groupby("STAID")):
        for m in MODELS:
            for per, mk in (("train", "o"), ("test", "^")):
                h = g[g.period == per]
                ax.scatter(h.urban_pct_nlcd_of_wy, h[f"volume_ratio_{m}"], s=14, marker=mk, color=COLOR[m],
                           alpha=0.75, label=f"{LABEL[m]} ({per})")
        ax.axhline(1, color="grey", lw=0.6)
        ax.set_title(s, fontsize=9)
        ax.set_xlabel("urban % (NLCD of WY)", fontsize=8)
        ax.set_ylabel("sim / obs volume", fontsize=8)
        ax.tick_params(labelsize=7)
    for ax in axes.flat[len(st):]:
        ax.axis("off")
    h, lab = axes.flat[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower right", ncol=2, fontsize=9)
    fig.suptitle("EXPLORATORY: per-water-year volume ratio vs observed urban fraction "
                 "(circles train WY1986-2004, triangles test WY2005-2023; 5-seed mean simulation)", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(out / "exploratory_volume_ratio_vs_urban.png", dpi=110)

    # 3. B v1 vs B v2 (descriptive)
    def test_nse(prefix):
        return pd.concat([pd.read_csv(RUNS / f"{prefix}{sd}" / "metrics.csv", dtype={"STAID": str})
                          .query("period == 'test'").set_index("STAID").nse for sd in SEEDS], axis=1)
    b1, b2 = test_nse("model_B_seed"), test_nse("model_B_v2_seed")
    v = pd.DataFrame({"nse_B_v1_mean": b1.mean(axis=1), "nse_B_v1_std": b1.std(axis=1),
                      "nse_B_v2_mean": b2.mean(axis=1), "nse_B_v2_std": b2.std(axis=1)}).loc[st]
    v["v2_minus_v1"] = v.nse_B_v2_mean - v.nse_B_v1_mean
    v.to_csv(out / "B_v1_vs_v2_test_nse.csv", float_format="%.4f")

    pd.set_option("display.width", 250)
    print(sig.round(2).to_string())
    print("\nmedians:", sig.median().round(3).to_dict())
    print(trend.round(2).to_string())
    print("\nmedian Spearman(volume ratio, urban) per model:", trend.median().round(3).to_dict())
    print(v.round(3).to_string())
    print("\nmedian B v1 / v2:", round(v.nse_B_v1_mean.median(), 4), round(v.nse_B_v2_mean.median(), 4))


if __name__ == "__main__":
    main()
