"""Pre-registered analysis for item 7 (docs/phase4/preregistration/item7_fc_k0_vs_urban.md, tag prereg-item7-v1).

    python experiments/prereg_item7_analysis.py [--out docs/phase4/item7]

Inputs: validation-protocol runs experiments/runs/model_<A|B|Bs|Bt>_fit_seed<seed> (10 seeds each), fitted on
WY1986-1998. Nothing in the test period (WY2005-2023) is read or computed.

Primary (H1, within catchment): per catchment and model m in {B, Bs, Bt}, OLS slope of water-year mean FC (and K0;
10-seed means) on water-year mean urban % (as fed to B) over WY1986-2004. Paired d = slope_B - slope_control; for each
parameter and control: one-sided Wilcoxon (FC: less, K0: greater) p < 0.05 and a percentile bootstrap 95% CI of the
median d entirely on the expected side of 0 (10,000 resamples; one default_rng(20261202) used in the registered
order). Outcome: Support / Partial / Not land-use specific / No support.
Secondary: H1-cross (Spearman of fit->validation parameter change vs urban change, B one-sided, bootstrap CI of
rho_B - rho_control) and H2 (validation volume-bias change of B vs A against extrapolation).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr, wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "preprocessing"))
import dhbv  # noqa: E402
from blocks import load_blocks  # noqa: E402
from data import CatchmentData, main_comparison_staids  # noqa: E402

SEEDS = [111111, 222222, 333333, 444444, 555555, 666666, 777777, 888888, 999999, 101010]
RUNS = ROOT / "experiments" / "runs"
WYS = list(range(1986, 2005))
FIT_WYS, VAL_WYS = list(range(1986, 1999)), list(range(1999, 2005))
EXPECT = {"FC": "less", "K0": "greater"}        # expected sign of B - control slope, and of B's own slope
CONTROLS = ("Bs", "Bt")
N_BOOT, BOOT_SEED, ALPHA = 10000, 20261202, 0.05


# ---------------------------------------------------------------- extraction (reads trained runs; no training)
def run_dir(m, seed, prefix="model_{m}_fit_seed"):
    return RUNS / (prefix.format(m=m) + str(seed))


def wy_parameters(m, seeds=SEEDS, prefix="model_{m}_fit_seed", staids=None):
    """Seed-mean water-year means of FC and K0, arrays [n_wy, n_catchments] for WY1986-2004."""
    st = staids or main_comparison_staids()
    acc = {"FC": [], "K0": []}
    for seed in seeds:
        run = run_dir(m, seed, prefix)
        cfg = json.loads((run / "config.json").read_text())
        stats = json.loads((run / "norm_stats.json").read_text())
        data = CatchmentData(st, m, stats=stats, train_period=tuple(stats["train_period"]))
        model = dhbv.build(data.n_inputs, cfg, n_scaling_covariates=data.n_scaling_covariates)
        model.load_state_dict(torch.load(run / "model.pt", map_location="cpu"))
        model.eval()
        w = cfg["warmup"]
        out = {"FC": np.zeros((len(WYS), len(st))), "K0": np.zeros((len(WYS), len(st)))}
        for i, wy in enumerate(WYS):
            s, e = data.idx(f"{wy - 1}-10-01"), data.idx(f"{wy}-09-30")
            p = dhbv.descaled_parameters(model, torch.from_numpy(data.xc_nn[s - w:e + 1]))
            out["FC"][i] = p["parFC"][w:].mean(axis=-1).mean(axis=0)
            out["K0"][i] = p["parK0"][w:].mean(axis=-1).mean(axis=0)
        for k in acc:
            acc[k].append(out[k])
    return {k: np.mean(v, axis=0) for k, v in acc.items()}


def urban_inputs(staids=None):
    """Water-year mean urban % as fed (NLCD(c-1)), [n_wy, C]; and X_c = max urban in validation - max in fit (pp)."""
    st = staids or main_comparison_staids()
    lu = {s: load_blocks(s, ("landuse",))["landuse"].pct_urban for s in st}
    u = np.array([[lu[s].loc[f"{wy - 1}-10-01":f"{wy}-09-30"].mean() for s in st] for wy in WYS])
    x = np.array([lu[s].loc["1998-10-01":"2004-09-30"].max() - lu[s].loc["1985-10-01":"1998-09-30"].max() for s in st])
    return u, x


def validation_volume_ratio(m, seeds=SEEDS, prefix="model_{m}_fit_seed", staids=None):
    """Per catchment: 10-seed mean simulated / observed mean flow over measured validation days (WY1999-2004)."""
    st = staids or main_comparison_staids()
    obs = {s: load_blocks(s, ("target",))["target"].q_mm_measured.loc["1998-10-01":"2004-09-30"] for s in st}
    sims = [pd.read_csv(run_dir(m, sd, prefix) / "simulated_q_mm.csv", index_col=0, parse_dates=True)
            .loc["1998-10-01":"2004-09-30"] for sd in seeds]
    out = []
    for s in st:
        ok = obs[s].notna()
        sim = np.mean([d[s].loc[obs[s].index][ok].mean() for d in sims])
        out.append(sim / obs[s][ok].mean())
    return np.array(out)


# ---------------------------------------------------------------- pure analysis (tested on synthetic data)
def ols_slopes(y, x):
    """OLS slope of y on x for each column (catchment). y, x: [n_wy, C]."""
    xc = x - x.mean(axis=0)
    return (xc * (y - y.mean(axis=0))).sum(axis=0) / (xc ** 2).sum(axis=0)


def wilcoxon_p(d, alternative):
    d = np.asarray(d, float)
    if np.all(d == 0):
        return 1.0
    return float(wilcoxon(d, alternative=alternative).pvalue)


def boot_median_ci(d, rng):
    idx = rng.integers(0, len(d), (N_BOOT, len(d)))
    return [float(v) for v in np.percentile(np.median(np.asarray(d)[idx], axis=1), [2.5, 97.5])]


def on_expected_side(ci, alternative):
    return ci[1] < 0 if alternative == "less" else ci[0] > 0


def one_test(d, alternative, rng):
    p = wilcoxon_p(d, alternative)
    ci = boot_median_ci(d, rng)
    return {"median": float(np.median(d)), "wilcoxon_p_one_sided": p, "ci95_median": ci,
            "passes": bool(p < ALPHA and on_expected_side(ci, alternative))}


def analyze(traj, urban, x=None, dbeta=None):
    """traj: {"B"|"Bs"|"Bt": {"FC": [n_wy, C], "K0": [n_wy, C]}}; urban: [n_wy, C] over WY1986-2004."""
    rng = np.random.default_rng(BOOT_SEED)
    slopes = {m: {p: ols_slopes(traj[m][p], urban) for p in ("FC", "K0")} for m in ("B",) + CONTROLS}
    primary = {}
    for p in ("FC", "K0"):                                       # registered RNG order: FC-Bs, FC-Bt, K0-Bs, K0-Bt
        for k in CONTROLS:
            primary[f"{p}_vs_{k}"] = one_test(slopes["B"][p] - slopes[k][p], EXPECT[p], rng)
    own = {p: one_test(slopes["B"][p], EXPECT[p], rng) for p in ("FC", "K0")}
    passes_both = {p: all(primary[f"{p}_vs_{k}"]["passes"] for k in CONTROLS) for p in ("FC", "K0")}
    n_pass = sum(passes_both.values())
    if n_pass == 2:
        outcome = "Support"
    elif n_pass == 1:
        outcome = "Partial"
    elif any(own[p]["passes"] for p in ("FC", "K0")):
        outcome = "Not land-use specific"
    else:
        outcome = "No support"

    fit = [WYS.index(y) for y in FIT_WYS]
    val = [WYS.index(y) for y in VAL_WYS]
    du = urban[val].mean(axis=0) - urban[fit].mean(axis=0)
    dpar = {m: {p: traj[m][p][val].mean(axis=0) - traj[m][p][fit].mean(axis=0) for p in ("FC", "K0")}
            for m in ("B",) + CONTROLS}
    cross = {}
    for p in ("FC", "K0"):
        alt = EXPECT[p]
        rho_b = spearmanr(du, dpar["B"][p])
        p_one = rho_b.pvalue / 2 if (rho_b.statistic < 0) == (alt == "less") else 1 - rho_b.pvalue / 2
        entry = {"rho_B": float(rho_b.statistic), "p_one_sided_B": float(p_one)}
        for k in CONTROLS:                                       # registered order: Bs then Bt, FC then K0
            idx = rng.integers(0, len(du), (N_BOOT, len(du)))
            diffs = [spearmanr(du[i], dpar["B"][p][i]).statistic - spearmanr(du[i], dpar[k][p][i]).statistic
                     for i in idx]
            entry[f"rho_{k}"] = float(spearmanr(du, dpar[k][p]).statistic)
            entry[f"ci95_rho_B_minus_{k}"] = [float(v) for v in np.nanpercentile(diffs, [2.5, 97.5])]
        cross[p] = entry
    h2 = None
    if x is not None and dbeta is not None:
        def one_sided(a, b, greater=True):
            r = spearmanr(a, b)
            return float(r.statistic), float(r.pvalue / 2 if (r.statistic > 0) == greater else 1 - r.pvalue / 2)
        rx = one_sided(x, dbeta, True)
        rk = one_sided(dpar["B"]["K0"], dbeta, True)
        rf = one_sided(dpar["B"]["FC"], dbeta, False)
        h2 = {"rho_X_dbeta": rx, "rho_dK0_dbeta": rk, "rho_dFC_dbeta": rf,
              "supported": bool(rx[1] < ALPHA and (rk[1] < ALPHA or rf[1] < ALPHA))}
    return {"outcome": outcome, "partial_union_note": "Partial is a union over FC and K0; nominal false-positive "
            "rate up to about 0.10", "primary": primary, "b_own_direction": own,
            "slopes_median": {m: {p: float(np.median(v)) for p, v in d.items()} for m, d in slopes.items()},
            "h1_cross": cross, "h2": h2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "phase4" / "item7"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    traj = {m: wy_parameters(m) for m in ("B",) + CONTROLS}
    urban, x = urban_inputs()
    dbeta = validation_volume_ratio("B") - validation_volume_ratio("A")
    res = analyze(traj, urban, x, dbeta)
    (out / "item7_result.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
