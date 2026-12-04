# Handoff (written 2026-12-03; updated 2026-12-04)

> **Current state (2026-12-04, final for now): nothing is running and nothing new is planned.**
> - **The pipeline finished 03:29** with all six stages final; `docs/final/RESULTS_SUMMARY.md` has the results.
>   - S: not selected.
>   - Item 7: not land-use specific.
>   - C: not selected.
>   - No test-period stage ran.
> - **Model D is closed as untestable on the current 18 catchments** (user decision; `docs/phase4/itemD/PHASE1B.md`).
>   There are 6 directed edges, but only 4 receiving catchments and one three-level chain (Des Plaines). With n = 4
>   the minimum possible two-sided Wilcoxon p is 0.125, so the pre-registered rule cannot pass. No D
>   pre-registration exists.
> - **Not started:** item 8 (graph test), item 11 (larger pool; on hold, with scoping and an unreviewed effluent
>   screen in `docs/phase1/`), item 12 (status-quo baseline).
> - **Proposed future work (not planned):** a connected-network catchment pool, screened differently, on which a
>   message-passing model could be tested.
> - Sections 1-2 below describe the pipeline as it ran.

This is for a fresh session with no memory of the project. Read this file, then `docs/STATUS.md` (the single source
of truth for results and decisions).

## 1. What is running

**An unattended pipeline,** started 2026-12-03 15:44 EST and detached from any terminal or Claude Code session:

- `experiments/pipeline.py`, launched by `scripts/run_pipeline.sh`;
- runs in its own session, re-parented to launchd, under `caffeinate -dims`;
- runs the remaining pre-registered work in stages, committing and pushing after each stage.

**Hard stop: no training run is launched at or after `2026-12-04T21:43:00-05:00`.** Anything not done by then is
reported as not completed.

| Stage | What it does |
|---|---|
| **a_item9_selection** | wait for the remaining S-time runs; run `prereg_item9_analysis.py --selection`; write `docs/phase4/item9/interim_summary.md` |
| **b_item7** | wait for B, B-shuffled, B-time (10 seeds each); run `prereg_item7_analysis.py` |
| **c_C_stage1** | 10 C runs (fit-period protocol); `prereg_itemC_analysis.py --stage1` (C vs A gate, C vs B reported) |
| **d_S_final** | only if item 9's outcome is "Selected": final stage for S (10 S + 5 extra A full-period runs; test period evaluated once) |
| **e_C_controls_final** | only if C beats A at stage 1: control tests, then C-shuffled and C-time, stage 2 analysis, and the final stage if C is selected |
| **f_final_report** | `docs/final/` tables and RESULTS_SUMMARY.md |

**Authorization:** the user authorized stages d and e on 2026-12-03, under exactly the conditions above.

**The queue started earlier is adopted, not replaced.** `experiments/run_queue.py --models S Ss St B Bs Bt`,
started 2026-12-03 04:09, status `experiments/runs/fit_queue_main.json`. The pipeline waits for it, and resumes it
itself only if that runner has died with runs still missing.

**Power:** keep the Mac on AC power with the lid open. On 2026-12-03 it slept on battery with the lid closed, which
stalled training; everything now runs under `caffeinate -dims`.

## 2. How to check and restart

```bash
scripts/status.sh      # read-only: running or not, stage, runs done/total, ETA, failures, last commit
scripts/restart.sh     # one command: relaunches the pipeline if it is not running; otherwise does nothing
```

- **Completed runs are never retrained.** A completed run is one whose `experiments/runs/<run>/metrics.csv` exists.
  An interrupted run is restarted from scratch; training is deterministic per seed.
- **Finished stages are never redone.** Stages that ended "not completed" are retried on restart.
- **Logs:** `experiments/pipeline/pipeline.log` (the pipeline), `experiments/pipeline/logs/` (each analysis and
  queue), `experiments/runs/<run>.log` (each training run).
- **State:** `experiments/pipeline/state.json` holds stage statuses, the cutoff, the heartbeat and the planned runs.

## 3. Locked rules (do not change; any change needs a new, separately locked registration)

| Tag | File | Core rule |
|---|---|---|
| `prereg-item7-v1` | `docs/phase4/preregistration/item7_fc_k0_vs_urban.md` | within-catchment slopes of FC/K0 on urban %, B vs B-shuffled and B-time; outcomes Support, Partial, Not land-use specific, No support |
| `prereg-item9-v1` | `docs/phase4/preregistration/item9_structured_fc_k0_scaling.md` | Model S selected if it beats A and S-shuffled on validation (criteria 1-4); S-time is a reporting control; final stage only if selected |
| `prereg-itemC-v1` | `docs/phase4/preregistration/itemC_change_features.md` | C selected if it beats A and C-shuffled; C vs B reported; controls only if C beats A; final stage only if selected |

**Common to all three:**

- **Data:** the frozen `dataset-v2` only; `models/data.py` checks the hash before every training run.
- **Seeds:** 10 (111111, 222222, 333333, 444444, 555555, 666666, 777777, 888888, 999999, 101010).
- **Periods:** fit WY1986-1998, validate WY1999-2004. The test period WY2005-2023 is used only in pre-registered
  final stages.
- **Margin:** 0.021. It is max(0.021, validation noise floor 0.0193), committed in `295f3be`.
- **Reporting:** effect sizes with bootstrap 95% CIs are always reported. Failing to pass is not evidence of no
  effect.
- **Results are opened only through the locked analysis scripts.** Anything else is labelled exploratory.

## 4. What each file is

| Path | Meaning |
|---|---|
| `experiments/pipeline.py` | the orchestrator (state, waiting, launching, cutoff, commits) |
| `experiments/pipeline_stages.py` | stage definitions; re-imported at each stage boundary, so stages can be appended while it runs |
| `experiments/run_queue.py` | runs training jobs two at a time; resumable; `--deadline` and `--retry-once` |
| `experiments/train.py` | trains one model; `--protocol validation` (fit, then validation) or `full` (train, then test) |
| `experiments/prereg_item9_analysis.py` | item 9 noise floor (done) and selection |
| `experiments/prereg_item7_analysis.py` | item 7 analysis |
| `experiments/prereg_itemC_analysis.py` | C stage 1 and stage 2 |
| `models/data.py`, `models/dhbv.py` | input assembly, and the model (A, B, Bs, Bt, C, Cs, Ct, S, Ss, St) |
| `tests/` | guard tests; the pipeline runs the control tests before any C-shuffled/C-time run |
| `experiments/runs/model_<X>_fit_seed<seed>/` | fit-period runs: config, normalization statistics, model, simulation, metrics (and `beta.json` for S models) |
| `docs/phase4/item9/`, `docs/phase4/item7/`, `docs/phase4/itemC/` | analysis outputs, written by the pipeline |
| `docs/STATUS.md` | project status and decision log |
| `docs/DATA_BACKUP.md` | data backup on the private release assets, and how to restore it |

## 5. Pending (as of this handoff)

1. **Stages a-c are running.** Remaining at 15:44 EST:
   - the last S-time pair;
   - 30 B, B-shuffled and B-time runs;
   - 10 C runs.
2. **Stages d, e and f were added on 2026-12-03** (commits `ab8c8fe` and the f_final_report commit). The running
   pipeline re-imports `pipeline_stages.py` at each stage boundary, so they were picked up without a restart.
   `state.json` → `stage_order` lists all six once stage a ends.
   - Tests: `tests/test_final_stage.py`, `tests/test_final_report.py`, `tests/test_itemC_analysis.py`.
3. **Outside the pipeline, not started:**
   - item 8 (graph test);
   - item 11 data build: the effluent screen is done but needs attribution review (`docs/phase1/item11_*`);
   - item 12 (status-quo baseline);
   - Model D (not specified);
   - Phase 7 write-up, only on request.
