"""Post-hoc diagnostics for the A / B / B-shuffled comparison (explanatory only; the pre-registered result is
experiments/compare_models.py). Writes docs/phase4/comparison/diagnostics_*.csv.

1. Sensitivity: primary metric for B without its flagged seed (222222).
2. Volume bias: per-catchment test-period beta (sim/obs mean), 5-seed mean, A vs B vs Bs.
3. Land-use extrapolation: how far each catchment's test-period land use lies outside the TRAINING range seen by the
   LSTM (in units of the training normalization std), vs the paired NSE difference B - A.
4. Bias drift: per test water year, median across catchments of (B - A) volume bias, to see whether B's error grows
   as land use moves further from the training years.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "preprocessing"))
from blocks import annual, load_blocks  # noqa: E402
from data import NN_DYNAMIC, main_comparison_staids  # noqa: E402

SEEDS = [111111, 222222, 333333, 444444, 555555]
OUT = ROOT / "docs" / "phase4" / "comparison"
RUNS = ROOT / "experiments" / "runs"


def metrics(m):
    return pd.concat([pd.read_csv(RUNS / f"model_{m}_seed{s}" / "metrics.csv", dtype={"STAID": str}).assign(seed=s)
                      for s in SEEDS])


def main():
    st = main_comparison_staids()
    met = {m: metrics(m) for m in ("A", "B", "Bs")}
    test = {m: d[d.period == "test"] for m, d in met.items()}

    # 1. sensitivity without the flagged seed
    b4 = test["B"][test["B"].seed != 222222].groupby("STAID").nse.mean().loc[st]
    a5 = test["A"].groupby("STAID").nse.mean().loc[st]
    sens = {"B_5seed_primary": float(test["B"].groupby("STAID").nse.mean().loc[st].median()),
            "B_without_222222_primary": float(b4.median()), "A_primary": float(a5.median()),
            "B4_minus_A_median_paired": float((b4 - a5).median()), "B4_n_improved": int((b4 > a5).sum())}

    # 2. + 3. per catchment
    rows = []
    for s in st:
        a = annual(s)
        lu = load_blocks(s, ("landuse",))["landuse"]
        yr = lu.groupby(lu.index.year).first()
        tr, te = yr.loc[1986:2004], yr.loc[2005:2023]
        # normalization std per variable, from B's saved stats (training period, all catchments)
        import json
        stats = json.loads((RUNS / "model_B_seed111111" / "norm_stats.json").read_text())["dynamic"]
        exc = max(max(0, (te[v].max() - tr[v].max()), (tr[v].min() - te[v].min())) / stats[v][1]
                  for v in NN_DYNAMIC["landuse"])
        r = {"STAID": s, "urban_change_2004_2023_pp": round(a.pct_urban[2023] - a.pct_urban[2004], 2),
             "urban_2023_above_train_max_pp": round(te.pct_urban.max() - tr.pct_urban.max(), 2),
             "max_landuse_excursion_beyond_train_range_std": round(exc, 3)}
        for m in ("A", "B", "Bs"):
            g = test[m][test[m].STAID == s]
            r[f"nse_{m}"], r[f"beta_{m}"] = g.nse.mean(), g.kge_beta.mean()
        r["nse_B_minus_A"], r["nse_Bs_minus_A"] = r["nse_B"] - r["nse_A"], r["nse_Bs"] - r["nse_A"]
        rows.append(r)
    per = pd.DataFrame(rows).set_index("STAID")
    per.to_csv(OUT / "diagnostics_per_catchment.csv", float_format="%.4f")
    from scipy.stats import spearmanr
    corr = {c: spearmanr(per[c], per.nse_B_minus_A) for c in
            ("urban_change_2004_2023_pp", "max_landuse_excursion_beyond_train_range_std")}
    corr_beta = spearmanr(per.beta_B - per.beta_A, per.nse_B_minus_A)

    # 4. bias drift by test water year
    obs = {s: load_blocks(s, ("target",))["target"].q_mm_measured for s in st}
    drift = []
    sims = {m: [pd.read_csv(RUNS / f"model_{m}_seed{sd}" / "simulated_q_mm.csv", index_col=0, parse_dates=True)
                for sd in SEEDS] for m in ("A", "B", "Bs")}
    for wy in range(2005, 2024):
        rec = {"water_year": wy}
        for m in ("A", "B", "Bs"):
            vals = []
            for s in st:
                o = obs[s].loc[f"{wy-1}-10-01":f"{wy}-09-30"]
                ok = o.notna()
                sm = np.mean([d[s].loc[o.index][ok].mean() for d in sims[m]])
                vals.append(sm / o[ok].mean())
            rec[f"median_volume_ratio_{m}"] = float(np.median(vals))
        drift.append(rec)
    drift = pd.DataFrame(drift).set_index("water_year")
    drift.to_csv(OUT / "diagnostics_volume_ratio_by_test_year.csv", float_format="%.4f")
    from scipy.stats import kendalltau
    trend = {m: kendalltau(drift.index, drift[f"median_volume_ratio_{m}"]) for m in ("A", "B", "Bs")}

    pd.set_option("display.width", 250)
    print("SENSITIVITY", {k: round(v, 4) if isinstance(v, float) else v for k, v in sens.items()})
    print(per.round(3).sort_values("nse_B_minus_A").to_string())
    print("median beta A/B/Bs:", per[["beta_A", "beta_B", "beta_Bs"]].median().round(3).to_dict())
    for c, r in corr.items():
        print(f"spearman(B-A NSE, {c}) = {r.statistic:.2f}, p={r.pvalue:.3f}")
    print(f"spearman(B-A NSE, B-A beta) = {corr_beta.statistic:.2f}, p={corr_beta.pvalue:.3g}")
    print(drift.round(3).to_string())
    for m, t in trend.items():
        print(f"Kendall tau volume ratio vs year, {m}: {t.statistic:.2f}, p={t.pvalue:.3f}")
    (OUT / "diagnostics_summary.txt").write_text(
        f"sensitivity: {sens}\nmedian beta: {per[['beta_A','beta_B','beta_Bs']].median().to_dict()}\n"
        + "".join(f"spearman(B-A NSE, {c}) = {r.statistic:.3f}, p={r.pvalue:.4f}\n" for c, r in corr.items())
        + f"spearman(B-A NSE, B-A beta) = {corr_beta.statistic:.3f}, p={corr_beta.pvalue:.4g}\n"
        + "".join(f"kendall tau volume ratio vs test year {m}: {t.statistic:.3f}, p={t.pvalue:.4f}\n"
                  for m, t in trend.items()))


if __name__ == "__main__":
    main()
