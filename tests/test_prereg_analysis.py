"""Tests for the pre-registered analysis scripts (items 7 and 9). Synthetic data only for all decision logic.

    python tests/test_prereg_analysis.py      # or: pytest tests/test_prereg_analysis.py

The one test that touches real files checks item 7's extraction plumbing only: run on the existing v2 B runs
(5 seeds, full protocol), it must reproduce the published exploratory water-year means
(docs/phase4/exploratory/exploratory_in-sample_fc_k0_water_year_means.csv). No slope, test statistic or outcome is
computed on real data, and no S, S-shuffled or S-time result exists or is read.
"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT / "models"))
import prereg_item7_analysis as i7  # noqa: E402
import prereg_item9_analysis as i9  # noqa: E402

C, NWY = 18, len(i7.WYS)


def synthetic_urban(seed=1):
    rng = np.random.default_rng(seed)
    rate = rng.uniform(0.2, 1.5, C)                               # pp per year, differs by catchment
    return 10 + rng.uniform(0, 30, C) + np.arange(NWY)[:, None] * rate


def traj_from(fc_slope, k0_slope, urban, rng, noise=True, k0_base=0.7):
    e = (lambda s: rng.normal(0, s, urban.shape)) if noise else (lambda s: 0.0)
    return {"FC": 700 + fc_slope * urban + e(0.5), "K0": k0_base + k0_slope * urban + e(1e-5)}


def test_item7_outcomes():
    u = synthetic_urban()
    rng = np.random.default_rng(2)
    flat = lambda: traj_from(0.0, 0.0, u, rng)
    support = i7.analyze({"B": traj_from(-3.0, 0.002, u, rng), "Bs": flat(), "Bt": flat()}, u)
    assert support["outcome"] == "Support", support["outcome"]
    partial = i7.analyze({"B": traj_from(-3.0, 0.0, u, rng), "Bs": flat(), "Bt": flat()}, u)
    assert partial["outcome"] == "Partial", partial["outcome"]
    assert partial["primary"]["FC_vs_Bs"]["passes"] and not partial["primary"]["K0_vs_Bs"]["passes"]
    nls = i7.analyze({"B": traj_from(-3.0, 0.0, u, rng), "Bs": flat(), "Bt": traj_from(-3.0, 0.0, u, rng)}, u)
    assert nls["outcome"] == "Not land-use specific", nls["outcome"]
    assert nls["b_own_direction"]["FC"]["passes"] and not nls["primary"]["FC_vs_Bt"]["passes"]
    # exactly flat (K0 base 0.5 and FC 700 are exactly representable, so every slope is exactly 0)
    zero = {m: traj_from(0.0, 0.0, u, rng, noise=False, k0_base=0.5) for m in ("B", "Bs", "Bt")}
    none = i7.analyze(zero, u)
    assert none["outcome"] == "No support", none["outcome"]
    assert none["primary"]["FC_vs_Bs"]["wilcoxon_p_one_sided"] == 1.0
    # realistic null: noisy, no slope in any model
    null = i7.analyze({m: traj_from(0.0, 0.0, u, np.random.default_rng(11 + j)) for j, m in
                       enumerate(("B", "Bs", "Bt"))}, u)
    assert null["outcome"] == "No support", null["outcome"]
    # wrong direction for B never counts
    wrong = i7.analyze({"B": traj_from(+3.0, -0.002, u, rng), "Bs": flat(), "Bt": flat()}, u)
    assert wrong["outcome"] == "No support", wrong["outcome"]
    return {"support": support["outcome"], "partial": partial["outcome"], "nls": nls["outcome"],
            "none": none["outcome"], "noisy_null": null["outcome"], "wrong_direction": wrong["outcome"]}


def test_item7_slopes_determinism_and_h2():
    u = synthetic_urban()
    y = 5.0 - 2.5 * u
    assert np.allclose(i7.ols_slopes(y, u), -2.5)
    rng = np.random.default_rng(3)
    traj = {"B": traj_from(-3.0, 0.002, u, rng), "Bs": traj_from(0, 0, u, rng), "Bt": traj_from(0, 0, u, rng)}
    x = np.linspace(0, 5, C)
    dbeta = 0.02 * x + np.random.default_rng(4).normal(0, 0.005, C)
    r1, r2 = i7.analyze(traj, u, x, dbeta), i7.analyze(traj, u, x, dbeta)
    assert json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True), "not deterministic"
    assert r1["h2"]["rho_X_dbeta"][0] > 0.9 and r1["h2"]["rho_X_dbeta"][1] < 0.05
    assert "0.10" in r1["partial_union_note"]
    return {"h2_supported": r1["h2"]["supported"]}


def test_item7_extraction_plumbing():
    """Real files, extraction only: reproduce the published exploratory water-year means for model B."""
    seeds = [111111, 222222, 333333, 444444, 555555]
    traj = i7.wy_parameters("B", seeds=seeds, prefix="model_{m}_v2_seed")
    urban, x = i7.urban_inputs()
    pub = pd.read_csv(ROOT / "docs" / "phase4" / "exploratory" / "exploratory_in-sample_fc_k0_water_year_means.csv",
                      dtype={"STAID": str})
    pub = pub[pub.model == "B"]
    st = i7.main_comparison_staids()
    for name, arr in (("FC", traj["FC"]), ("K0", traj["K0"]), ("urban_pct", urban)):
        want = pub.pivot(index="water_year", columns="STAID", values=name).loc[i7.WYS, st].values
        assert np.allclose(arr, want, rtol=0, atol=5e-5), name       # published CSV has 4 decimals
    assert x.shape == (18,) and np.all(x >= 0)
    return {"extraction_matches_published": True}


def test_item9_noise_floor_and_selection():
    st = [f"{i:08d}" for i in range(C)]
    seeds = i9.SEEDS
    per_seed = np.array([0.70, 0.72, 0.71, 0.69, 0.73, 0.70, 0.72, 0.71, 0.70, 0.72])
    a = pd.DataFrame(np.tile(per_seed, (C, 1)), index=st, columns=seeds)
    nf = i9.noise_floor(a)
    sigma = per_seed.std(ddof=1)
    assert np.isclose(nf["sigma_A_val"], sigma)
    assert np.isclose(nf["floor"], 2 * sigma * np.sqrt(2) / np.sqrt(10))
    assert nf["margin"] == max(0.021, nf["floor"])

    rng = np.random.default_rng(5)
    base = rng.uniform(0.5, 0.8, C)
    jitter = lambda: rng.normal(0, 0.002, C)
    sel = i9.selection({"A": base, "S": base + 0.05 + jitter(), "Ss": base + jitter(), "St": base + jitter()}, 0.021)
    assert sel["outcome"] == "Selected" and sel["S_vs_St_attribution"].startswith("S beats S-time"), sel
    s = base + 0.05 + jitter()
    tm = i9.selection({"A": base, "S": s, "Ss": base + jitter(), "St": s + jitter() * 0.1}, 0.021)
    assert tm["outcome"] == "Selected" and tm["S_vs_St_attribution"].startswith("S-time matches S"), tm
    ns = i9.selection({"A": base, "S": base + jitter(), "Ss": base + jitter(), "St": base + jitter()}, 0.021)
    assert ns["outcome"] == "Not selected"
    flex = i9.selection({"A": base, "S": base + 0.05 + jitter(), "Ss": base + 0.05 + jitter(),
                         "St": base + jitter()}, 0.021)
    assert flex["outcome"] == "Not selected" and flex["S_vs_A"]["passes_1_3"], "criterion 4 must block"
    big = i9.selection({"A": base, "S": base + 0.03 + jitter(), "Ss": base + jitter(), "St": base + jitter()}, 0.04)
    assert big["outcome"] == "Not selected" and not big["S_vs_A"]["crit1_margin"], "margin must apply"
    return {"noise_floor": nf, "selected": sel["outcome"], "time_match": tm["S_vs_St_attribution"][:16],
            "not_selected": ns["outcome"], "criterion4_blocks_flexibility": flex["outcome"]}


def test_item9_reading_and_guard():
    st = [f"{i:08d}" for i in range(3)]
    with tempfile.TemporaryDirectory() as tmp:
        runs = Path(tmp)
        for k, s in enumerate(i9.SEEDS[:2]):
            d = runs / f"model_A_fit_seed{s}"
            d.mkdir()
            rows = [{"STAID": c, "period": p, "nse": v} for j, c in enumerate(st)
                    for p, v in (("train", 0.9), ("val", 0.5 + 0.1 * j + 0.01 * k))]
            pd.DataFrame(rows).to_csv(d / "metrics.csv", index=False)
        got = i9.val_nse("A", runs=runs, seeds=i9.SEEDS[:2], staids=st)
        assert got.shape == (3, 2) and np.allclose(got.iloc[:, 0], [0.5, 0.6, 0.7])
    assert not i9._committed(ROOT / "docs" / "phase4" / "item9" / "__does_not_exist__.json")
    assert i9._committed(ROOT / "README.md")
    return {"reader_ok": True, "guard_ok": True}


if __name__ == "__main__":
    import time
    t = time.time()
    out = {}
    for f in (test_item7_outcomes, test_item7_slopes_determinism_and_h2, test_item9_noise_floor_and_selection,
              test_item9_reading_and_guard, test_item7_extraction_plumbing):
        out[f.__name__] = f()
    print(json.dumps(out, indent=1, default=float))
    print(f"PASSED: pre-registered analysis tests ({time.time() - t:.1f} s)")
