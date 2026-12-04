"""Write docs/final/ from the pre-registered analysis outputs (last pipeline stage; reads no model output itself).

    python experiments/write_final_report.py [--out docs/final]

Inputs (whatever exists): docs/phase4/item9/{noise_floor,selection_result,final_result}.json,
docs/phase4/item7/item7_result.json, docs/phase4/itemC/{stage1,stage2,final}_result.json, beta.json of every S-family
run, experiments/pipeline/state.json. Outputs: comparisons.csv, item7_primary.csv, item7_secondary.csv, beta.csv,
noise_floor.csv, primary_metrics.csv, RESULTS_SUMMARY.md (completed / not completed / exploratory).
"""
import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    p = ROOT / path
    return json.loads(p.read_text()) if p.exists() else None


def comparison_rows(reg, stage, period, res, pairs):
    rows = []
    for key, label in pairs:
        c = (res or {}).get(key) or (res or {}).get("comparisons", {}).get(key)
        if not c:
            continue
        rows.append({"registration": reg, "stage": stage, "period": period, "comparison": label,
                     "diff_of_medians": c["diff_of_medians"], "median_paired_diff": c["median_paired_diff"],
                     "ci95_median_paired_low": c["ci95_median_paired_diff"][0],
                     "ci95_median_paired_high": c["ci95_median_paired_diff"][1],
                     "ci95_diff_of_medians_low": c["ci95_diff_of_medians"][0],
                     "ci95_diff_of_medians_high": c["ci95_diff_of_medians"][1],
                     "wilcoxon_p_two_sided": c["wilcoxon_p_two_sided"], "n_better_of_18": c["n_improved"],
                     "crit_a_margin": c["crit1_margin"], "crit_b_wilcoxon": c["crit2_wilcoxon"],
                     "crit_c_ci": c["crit3_ci"], "passes_a_to_c": c["passes_1_3"], "margin": res["margin"]})
    return rows


def fmt(c):
    lo, hi = c["ci95_median_paired_diff"]
    return (f"Δ median NSE {c['diff_of_medians']:+.3f}, median paired difference {c['median_paired_diff']:+.3f} "
            f"(95% CI {lo:+.3f} to {hi:+.3f}), Wilcoxon p = {c['wilcoxon_p_two_sided']:.3f}, better in "
            f"{c['n_improved']}/18 catchments: {'passes' if c['passes_1_3'] else 'does not pass'} criteria (a)-(c)")


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    nf, sel, f9 = load("docs/phase4/item9/noise_floor.json"), load("docs/phase4/item9/selection_result.json"), \
        load("docs/phase4/item9/final_result.json")
    i7 = load("docs/phase4/item7/item7_result.json")
    s1, s2, fc = (load(f"docs/phase4/itemC/{n}_result.json") for n in ("stage1", "stage2", "final"))
    state = load("experiments/pipeline/state.json") or {}

    rows = comparison_rows("prereg-item9-v1", "selection", "validation WY1999-2004", sel,
                           [("S_vs_A", "S − A"), ("S_vs_Ss", "S − S-shuffled"), ("S_vs_St", "S − S-time")])
    rows += comparison_rows("prereg-item9-v1", "final", "test WY2005-2023", f9, [("candidate_vs_A", "S − A")])
    rows += comparison_rows("prereg-itemC-v1", "stage 1", "validation WY1999-2004", s1,
                            [("C_vs_A", "C − A"), ("C_vs_B", "C − B")])
    rows += comparison_rows("prereg-itemC-v1", "stage 2", "validation WY1999-2004", s2,
                            [("C_vs_Cs", "C − C-shuffled"), ("C_vs_Ct", "C − C-time")])
    rows += comparison_rows("prereg-itemC-v1", "final", "test WY2005-2023", fc,
                            [("candidate_vs_A", "C − A"), ("candidate_vs_B", "C − B")])
    pd.DataFrame(rows).to_csv(out / "comparisons.csv", index=False, float_format="%.4f")

    if i7:
        pd.DataFrame([{"test": k, **{x: v[x] for x in ("median", "wilcoxon_p_one_sided", "passes")},
                       "ci95_low": v["ci95_median"][0], "ci95_high": v["ci95_median"][1]}
                      for k, v in {**i7["primary"], **{f"B_own_{p}": v for p, v in i7["b_own_direction"].items()}}
                      .items()]).to_csv(out / "item7_primary.csv", index=False, float_format="%.5f")
        sec = [{"analysis": f"H1-cross {p}", **{k: (json.dumps(v) if isinstance(v, list) else v) for k, v in e.items()}}
               for p, e in i7["h1_cross"].items()]
        if i7.get("h2"):
            sec.append({"analysis": "H2", **{k: json.dumps(v) for k, v in i7["h2"].items()}})
        pd.DataFrame(sec).to_csv(out / "item7_secondary.csv", index=False)

    betas = []
    for p in sorted((ROOT / "experiments" / "runs").glob("model_S*_seed*/beta.json")):
        b = json.loads(p.read_text())
        for i, row in enumerate(b["rows"]):
            for j, col in enumerate(b["columns"]):
                v = b["beta"][i][j]
                betas.append({"run": p.parent.name, "parameter": row, "covariate": col, "beta": v,
                              "sign": "+" if v > 0 else ("-" if v < 0 else "0")})
    bdf = pd.DataFrame(betas)
    bdf.to_csv(out / "beta.csv", index=False, float_format="%.6f")
    if nf:
        pd.DataFrame([nf]).drop(columns=["per_seed_median_A_val"], errors="ignore").to_csv(out / "noise_floor.csv",
                                                                                           index=False)
    pm = []
    for reg, period, r in (("prereg-item9-v1", "validation", sel), ("prereg-item9-v1", "test", f9),
                           ("prereg-itemC-v1", "validation (stage 1)", s1), ("prereg-itemC-v1", "validation (stage 2)", s2),
                           ("prereg-itemC-v1", "test", fc)):
        for m, v in ((r or {}).get("primary_metric") or (r or {}).get("primary_metric_test") or {}).items():
            pm.append({"registration": reg, "period": period, "model": m, "median_of_10seed_mean_NSE": v})
    pd.DataFrame(pm).to_csv(out / "primary_metrics.csv", index=False, float_format="%.4f")

    done, notdone = [], []
    stages = state.get("stages", {})
    for name in state.get("stage_order", []):
        st = stages.get(name, {}).get("status", "not started")
        if name == "f_final_report" and st == "running":     # this report is that stage: it is being written now
            st = "done (this report)"
        (notdone if st.startswith("not completed") or st in ("not started", "running") else done).append((name, st))

    L = ["# Results summary (pre-registered work run by the unattended pipeline)", "",
         f"Written automatically by `experiments/write_final_report.py` from the locked analysis outputs. Pipeline "
         f"cutoff: {state.get('cutoff')}. Margin for every comparison: {nf['margin'] if nf else 'n/a'} NSE "
         f"(validation noise floor {nf['floor']:.4f})." if nf else "", "",
         "How to read: every comparison is an effect size (difference in NSE, higher is better for the first model) "
         "with a bootstrap 95% CI over the 18 catchments. 'Passes' means all pre-registered criteria hold. "
         "**Failing to pass is not evidence of no effect**; the CI shows which effects remain compatible.", "",
         "## Completed", ""]
    if sel:
        L += [f"**Item 9, Model S (land use scales FC/K0 through 4 global terms), validation period.** "
              f"Outcome: **{sel['outcome']}**.",
              f"- S vs A: {fmt(sel['S_vs_A'])}.", f"- S vs S-shuffled: {fmt(sel['S_vs_Ss'])}.",
              f"- S vs S-time (reporting control): {fmt(sel['S_vs_St'])}. Attribution: {sel['S_vs_St_attribution']}."]
        if not bdf.empty:
            fit = bdf[bdf.run.str.startswith("model_S_fit")]
            if not fit.empty:
                g = fit.groupby(["parameter", "covariate"]).beta.agg(["mean", "min", "max",
                                                                      lambda x: int((x > 0).sum())])
                L += ["- Learned β in S (10 fit-period seeds; mean, range, seeds > 0):"] + [
                    f"  - {p} × {c}: mean {r['mean']:+.3f} (range {r['min']:+.3f} to {r['max']:+.3f}), "
                    f"positive in {int(r['<lambda_0>'])}/10" for (p, c), r in g.iterrows()]
        L.append("")
    if f9:
        L += [f"**Item 9 final stage (test period, evaluated once).** S vs A: {fmt(f9['comparisons']['candidate_vs_A'])}.",
              ""]
    if i7:
        L += [f"**Item 7, do B's FC and K0 respond to urban fraction beyond time or shuffled land use?** "
              f"Outcome: **{i7['outcome']}** ({i7['partial_union_note']} where relevant)."]
        for k, v in i7["primary"].items():
            L.append(f"- {k.replace('_vs_', ' slope, B minus ').replace('Bs', 'B-shuffled').replace('Bt', 'B-time')}: "
                     f"median {v['median']:+.4g}, 95% CI {v['ci95_median'][0]:+.4g} to {v['ci95_median'][1]:+.4g}, "
                     f"one-sided p = {v['wilcoxon_p_one_sided']:.3f}: {'passes' if v['passes'] else 'does not pass'}.")
        L.append("- Secondary results (H1-cross, H2) are in item7_secondary.csv; they do not decide the outcome.")
        L.append("")
    if s1:
        L += [f"**Model C (B plus land-use change features), stage 1, validation period.** "
              f"C vs A (gate): {fmt(s1['C_vs_A'])}. C vs B (reported): {fmt(s1['C_vs_B'])}."]
        L.append(f"- Result: {s1['outcome'] or 'C beats A; controls required'}." if not s2 else "")
    if s2:
        L += [f"**Model C stage 2.** Outcome: **{s2['outcome']}**. C vs C-shuffled: {fmt(s2['C_vs_Cs'])}. "
              f"C vs C-time: {fmt(s2['C_vs_Ct'])}."]
    if fc:
        L += [f"**Model C final stage (test period, evaluated once).** " + "; ".join(
            f"{k.replace('candidate_vs_', 'C vs ')}: {fmt(v)}" for k, v in fc["comparisons"].items()) + "."]
    L += ["", "Pipeline stages finished:"] + [f"- {n}: {s}" for n, s in done] + ["", "## Not completed", ""]
    L += [f"- {n}: {s}" for n, s in notdone] or ["- nothing: every pipeline stage reached a final status."]
    L += ["- Not part of this pipeline (still open): item 8 graph test; item 11 dataset-v3 (effluent screen done, "
          "needs attribution review); item 12 status-quo baseline; Model D (not specified).", "",
          "## Exploratory (not confirmatory, listed so it is not mistaken for a result)", "",
          "- Test-period diagnostics of v1/v2 B (`docs/phase4/README_v2.md` §9).",
          "- In-sample FC/K0 pre-step (`docs/phase4/exploratory/`).",
          "- Seed-count analysis (`docs/phase4/seed_count/`).",
          "- Item 11 automatic effluent screen (`docs/phase1/item11_effluent_screen.csv`).",
          "- The pipeline itself ran no analysis beyond the locked scripts.", "",
          "Tables: comparisons.csv (every pre-registered comparison), item7_primary.csv, item7_secondary.csv, "
          "beta.csv (every S-family run), noise_floor.csv, primary_metrics.csv.", ""]
    (out / "RESULTS_SUMMARY.md").write_text("\n".join(x for x in L if x is not None))
    return {"comparisons": len(rows), "betas": len(betas), "completed": len(done), "not_completed": len(notdone)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "final"))
    print(build(Path(ap.parse_args().out)))
