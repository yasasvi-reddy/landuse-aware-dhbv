"""Stage definitions for the unattended pipeline (experiments/pipeline.py). Re-imported at every stage boundary, so
stages can be appended while the pipeline runs. Rules come only from the locked pre-registrations
(prereg-item7-v1, prereg-item9-v1, prereg-itemC-v1); this file never changes a rule.

Each stage: name, description, run(ctx) -> (status, commit_paths). Status is "done", "not completed: <reason>" or
"skipped: <reason>". ctx gives: wait_queue(models), run_queue(models, ...), run_cmd(args, log), runs_complete(names).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEEDS = [111111, 222222, 333333, 444444, 555555, 666666, 777777, 888888, 999999, 101010]
MAIN_QUEUE = ["S", "Ss", "St", "B", "Bs", "Bt"]          # the queue started 2026-12-03 04:09 (fit_queue_main.json)


def fit_runs(models):
    return [f"model_{m}_fit_seed{s}" for m in models for s in SEEDS]


# ---------------------------------------------------------------------------------------------- stage a: item 9
def stage_a(ctx):
    names = fit_runs(["S", "Ss", "St"])
    ctx.wait_queue(MAIN_QUEUE, until_complete=names)
    missing = [n for n in names if not ctx.complete(n)]
    if missing:
        return f"not completed: missing runs {missing}", []
    rc = ctx.run_cmd(["experiments/prereg_item9_analysis.py", "--selection"], "item9_selection")
    res_path = ROOT / "docs/phase4/item9/selection_result.json"
    if rc != 0 or not res_path.exists():
        return "not completed: item 9 selection analysis failed (see log)", []
    write_item9_interim(json.loads(res_path.read_text()))
    return "done", ["docs/phase4/item9"] + ctx.run_paths(names)


def write_item9_interim(r):
    def line(name, c):
        return (f"| {name} | {c['diff_of_medians']:+.3f} | {c['median_paired_diff']:+.3f} | "
                f"[{c['ci95_median_paired_diff'][0]:+.3f}, {c['ci95_median_paired_diff'][1]:+.3f}] | "
                f"{c['wilcoxon_p_two_sided']:.3f} | {c['n_improved']}/18 | {'yes' if c['passes_1_3'] else 'no'} |")
    pm = r["primary_metric"]
    text = "\n".join([
        "# Item 9 interim summary (selection stage, validation period WY1999-2004)", "",
        "Written automatically by the pipeline from `selection_result.json` (`prereg_item9_analysis.py --selection`,",
        "prereg-item9-v1). Validation NSE, median over 18 catchments of 10-seed means. The test period was not touched.", "",
        f"**Outcome: {r['outcome']}.** Margin {r['margin']:.3f} (noise floor committed in 295f3be).", "",
        "Primary metric: " + ", ".join(f"{k} {v:.3f}" for k, v in pm.items()) + ".", "",
        "| Comparison | Δ median | median paired Δ | 95% CI (median paired Δ) | Wilcoxon p | better | passes (a)-(c) |",
        "|---|---|---|---|---|---|---|",
        line("S − A", r["S_vs_A"]), line("S − S-shuffled", r["S_vs_Ss"]), line("S − S-time", r["S_vs_St"]), "",
        f"S vs S-time attribution: {r['S_vs_St_attribution']}.", "",
        r["reporting_note"], "",
        "Learned β per run: `experiments/runs/model_S*_fit_seed*/beta.json` (collected in docs/final/ at the end).", "",
        "Final stage (test period): runs only if the outcome is 'Selected' (authorized by the user 2026-12-03); "
        "otherwise S is not evaluated on the test period.", ""])
    (ROOT / "docs/phase4/item9/interim_summary.md").write_text(text)


# ---------------------------------------------------------------------------------------------- stage b: item 7
def stage_b(ctx):
    names = fit_runs(["B", "Bs", "Bt"])
    ctx.wait_queue(MAIN_QUEUE, until_complete=names)
    missing = [n for n in names + fit_runs(["A"]) if not ctx.complete(n)]
    if missing:
        return f"not completed: missing runs {missing}", []
    rc = ctx.run_cmd(["experiments/prereg_item7_analysis.py"], "item7_analysis")
    if rc != 0 or not (ROOT / "docs/phase4/item7/item7_result.json").exists():
        return "not completed: item 7 analysis failed (see log)", []
    return "done", ["docs/phase4/item7", "experiments/runs/fit_queue_main.json"] + ctx.run_paths(names)


# ---------------------------------------------------------------------------------------------- stage c: C stage 1
def stage_c(ctx):
    ctx.wait_queue(MAIN_QUEUE, until_complete=fit_runs(MAIN_QUEUE))      # two runs at a time: start C after main
    names = fit_runs(["C"])
    ctx.run_queue(["C"], status="experiments/runs/fit_queue_C.json")
    missing = [n for n in names if not ctx.complete(n)]
    if missing:
        return f"not completed: missing C runs {missing}", ctx.run_paths([n for n in names if ctx.complete(n)])
    rc = ctx.run_cmd(["experiments/prereg_itemC_analysis.py", "--stage1"], "itemC_stage1")
    if rc != 0 or not (ROOT / "docs/phase4/itemC/stage1_result.json").exists():
        return "not completed: C stage-1 analysis failed (see log)", ctx.run_paths(names)
    return "done", ["docs/phase4/itemC", "experiments/runs/fit_queue_C.json"] + ctx.run_paths(names)


def planned_runs():
    """Training runs this pipeline is expected to complete (stages a-c); used by scripts/status.sh."""
    return fit_runs(MAIN_QUEUE + ["C"])


STAGES = [
    ("a_item9_selection", "finish S-time; item 9 selection (noise-floor guard); interim summary", stage_a),
    ("b_item7", "finish B, B-shuffled, B-time; item 7 analysis", stage_b),
    ("c_C_stage1", "10 C runs (validation protocol); C vs A (gate) and C vs B", stage_c),
]


# ---------------------------------------------------------------------------------------------- shared helpers
EXTRA = [666666, 777777, 888888, 999999, 101010]          # full-period seeds not yet trained for A and B
GUARD_TESTS = ["tests/test_c_controls.py", "tests/test_default_path_unchanged.py", "tests/test_model_s_equivalence.py"]


def _json(path):
    p = ROOT / path
    return json.loads(p.read_text()) if p.exists() else None


def _stage_ok(ctx, name):
    return ctx.state["stages"].get(name, {}).get("status") == "done"


def full_a_runs():
    return [f"model_A_seed{s}" for s in SEEDS]


# ---------------------------------------------------------------------------------------------- stage d: S final
def stage_d(ctx):
    """prereg-item9-v1 final stage; authorized by the user 2026-12-03; only if S is Selected."""
    if not _stage_ok(ctx, "a_item9_selection"):
        return "not completed: item 9 selection did not complete", []
    sel = _json("docs/phase4/item9/selection_result.json")
    if sel["outcome"] != "Selected":
        return f"skipped: S {sel['outcome']} (prereg-item9-v1: no test-period evaluation of S)", []
    s_names = [f"model_S_final_seed{s}" for s in SEEDS]
    ctx.run_queue(["S"], status="experiments/runs/final_queue_S.json", protocol="full", tag_format="final_seed{seed}")
    ctx.run_queue(["A"], status="experiments/runs/final_queue_A.json", protocol="full", tag_format="seed{seed}",
                  seeds=EXTRA)
    missing = [n for n in s_names + full_a_runs() if not ctx.complete(n)]
    paths = ctx.run_paths(s_names + full_a_runs()) + ["experiments/runs/final_queue_S.json",
                                                       "experiments/runs/final_queue_A.json"]
    if missing:
        return f"not completed: missing final-stage runs {missing}", paths
    rc = ctx.run_cmd(["experiments/prereg_final_test.py", "--item", "9"], "item9_final")
    if rc != 0 or not (ROOT / "docs/phase4/item9/final_result.json").exists():
        return "not completed: item 9 final analysis failed (see log)", paths
    return "done", ["docs/phase4/item9"] + paths


# ---------------------------------------------------------------------------------------------- stage e: C controls
def stage_e(ctx):
    """prereg-itemC-v1 stage 2 and final stage; authorized by the user 2026-12-03; only if C beats A."""
    if not _stage_ok(ctx, "c_C_stage1"):
        return "not completed: C stage 1 did not complete", []
    s1 = _json("docs/phase4/itemC/stage1_result.json")
    if not s1["C_beats_A"]:
        return "skipped: C does not beat A (prereg-itemC-v1: Not selected; no controls, no test period)", []
    for t in GUARD_TESTS:                                    # tests must pass before any control run (sec. 6-7)
        if ctx.run_cmd([t], "guard_tests") != 0:
            return f"not completed: guard test {t} failed; no control run started (rule unchanged)", []
    ctrl = [f"model_{m}_fit_seed{s}" for m in ("Cs", "Ct") for s in SEEDS]
    ctx.run_queue(["Cs", "Ct"], status="experiments/runs/fit_queue_Cctrl.json")
    paths = ctx.run_paths(ctrl) + ["experiments/runs/fit_queue_Cctrl.json"]
    if [n for n in ctrl if not ctx.complete(n)]:
        return "not completed: missing C-shuffled / C-time runs", paths
    rc = ctx.run_cmd(["experiments/prereg_itemC_analysis.py", "--stage2"], "itemC_stage2")
    s2 = _json("docs/phase4/itemC/stage2_result.json")
    if rc != 0 or s2 is None:
        return "not completed: C stage-2 analysis failed (see log)", paths
    paths = ["docs/phase4/itemC"] + paths
    if not s2["selected"]:
        return f"done: {s2['outcome']} (no test-period evaluation)", paths
    c_names = [f"model_C_final_seed{s}" for s in SEEDS]
    b_names = [f"model_B_v2_seed{s}" for s in SEEDS]
    ctx.run_queue(["C"], status="experiments/runs/final_queue_C.json", protocol="full", tag_format="final_seed{seed}")
    ctx.run_queue(["A"], status="experiments/runs/final_queue_A.json", protocol="full", tag_format="seed{seed}",
                  seeds=EXTRA)
    ctx.run_queue(["B"], status="experiments/runs/final_queue_B.json", protocol="full", tag_format="v2_seed{seed}",
                  seeds=EXTRA)
    names = c_names + full_a_runs() + b_names
    paths += ctx.run_paths(names) + [f"experiments/runs/final_queue_{m}.json" for m in "CAB"]
    if [n for n in names if not ctx.complete(n)]:
        return f"not completed: {s2['outcome']}; final-stage runs missing", paths
    rc = ctx.run_cmd(["experiments/prereg_final_test.py", "--item", "C"], "itemC_final")
    if rc != 0 or not (ROOT / "docs/phase4/itemC/final_result.json").exists():
        return f"not completed: {s2['outcome']}; C final analysis failed (see log)", paths
    return f"done: {s2['outcome']}; final stage evaluated", paths


def _planned_conditional():
    runs = []
    sel, s1, s2 = (_json(p) for p in ("docs/phase4/item9/selection_result.json",
                                      "docs/phase4/itemC/stage1_result.json", "docs/phase4/itemC/stage2_result.json"))
    if sel and sel.get("outcome") == "Selected":
        runs += [f"model_S_final_seed{s}" for s in SEEDS] + [f"model_A_seed{s}" for s in EXTRA]
    if s1 and s1.get("C_beats_A"):
        runs += [f"model_{m}_fit_seed{s}" for m in ("Cs", "Ct") for s in SEEDS]
    if s2 and s2.get("selected"):
        runs += [f"model_C_final_seed{s}" for s in SEEDS] + [f"model_B_v2_seed{s}" for s in EXTRA] + \
                [f"model_A_seed{s}" for s in EXTRA]
    return list(dict.fromkeys(runs))


_planned_ac = planned_runs


def planned_runs():  # noqa: F811  (stages a-c plus whatever stages d and e turned out to need)
    return list(dict.fromkeys(_planned_ac() + _planned_conditional()))


STAGES += [
    ("d_S_final", "only if S is Selected: 10 S + 5 A full-period runs; test period evaluated once (prereg-item9-v1)",
     stage_d),
    ("e_C_controls_final", "only if C beats A: control tests, C-shuffled + C-time, stage 2; final stage if selected "
     "(prereg-itemC-v1)", stage_e),
]


# ---------------------------------------------------------------------------------------------- stage f: report
def stage_f(ctx):
    """Always last: docs/final/ from whatever the locked analyses produced; unfinished work listed as not completed."""
    rc = ctx.run_cmd(["experiments/write_final_report.py"], "final_report")
    if rc != 0 or not (ROOT / "docs/final/RESULTS_SUMMARY.md").exists():
        return "not completed: final report failed (see log)", []
    return "done", ["docs/final"]


STAGES += [("f_final_report", "docs/final/: results tables, beta values, RESULTS_SUMMARY.md", stage_f)]
