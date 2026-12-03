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
