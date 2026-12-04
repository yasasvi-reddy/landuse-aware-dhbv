# Project status: single source of truth

> **The unattended pipeline finished 2026-12-04 03:29** (all stages final; `docs/final/RESULTS_SUMMARY.md`):
> - S: not selected;
> - item 7: not land-use specific;
> - C: not selected;
> - no test-period stage ran.
>
> **Model D is closed as untestable on the current 18** (user decision 2026-12-04;
> `docs/phase4/itemD/PHASE1B.md`):
> - 6 edges, 4 receivers, one three-level chain;
> - the minimum possible Wilcoxon p is 0.125.
>
> **Not started:** items 8, 11 (on hold) and 12. **Proposed future work:** a connected-network catchment pool. **No
> work is running or planned.**
>
> *Earlier note:* **Unattended pipeline running since 2026-12-03 15:44 EST.** See `docs/HANDOFF.md`.
> - Check: `scripts/status.sh`. Resume: `scripts/restart.sh`.
> - **Hard stop: no training run is launched at or after 2026-12-04T21:43:00-05:00.**
> - Stages: a item 9 selection → b item 7 → c C stage 1 → (d S final stage if selected) → (e C controls and final
>   stage if C beats A) → final report in `docs/final/`.

As of 2026-12-02, from the status audit (read-only; branch `docs-sync`). Every entry names its evidence.

- **If another doc disagrees with this file,** this file wins, and the other doc should be corrected.
- **Numbers on slides and in talks** should be copied from here.

## Roadmap

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Frozen dataset `dataset-v2`, file hashes recorded before training | **done** | tag `dataset-v2`; `docs/phase4/dataset-v2/dataset_manifest.csv` (whole-file + per-block SHA-256), committed `c2400a9` before the first v2 run; `models/data.py` `verify_frozen_dataset()`; every v2 run's `config.json` has `"dataset": "dataset-v2"` |
| 2 | Catchment screening, 186-gauge pool → 18 main + 3 excluded | **done** | `docs/phase1/screening_funnel_full.md`; `docs/phase1/selected_catchments.csv` |
| 3 | Land-use timing bug found and fixed; v1 superseded | **done** | `docs/phase4/lag_audit.md` (`8bad343`); `c2400a9`; `tests/test_landuse_timing.py`; SUPERSEDED labels (`c2aed9d`) |
| 4 | Model A (static 2006 NLCD), 5 seeds | **done** | `experiments/runs/model_A_seed*` (`9f95ec3`); valid for v2 by bit-identical rerun (`docs/phase4/dataset-v2/model_A_v2_check.md`, `7fedb50`) |
| 5 | Model B (annual land use, NLCD(*c* − 1)), 5 seeds | **done** | `experiments/runs/model_B_v2_seed*` (`2374010`); `docs/phase4/README_v2.md` |
| 6 | Controls B-shuffled and B-time, 5 seeds | **done** | `model_Bs_v2_seed*`, `model_Bt_v2_seed*` (`2374010`); B-time seed 333333 flagged (`README_v2.md` §5) |
| 7 | Diagnose why B does not beat A | **pre-registered, not run** | confirmatory test locked: `docs/phase4/preregistration/item7_fc_k0_vs_urban.md`, tag `prereg-item7-v1` (`dfe729b`), analysis code `experiments/prereg_item7_analysis.py`. Exploratory only so far: `experiments/diagnose_v2.py`, `README_v2.md` §9, in-sample pre-step `docs/phase4/exploratory/` |
| 8 | Graph test: real edges vs no-edge control | **not started** | edges exist as data only (`docs/phase1/cluster_metrics.csv`, `docs/phase4/itemD/phase1b_trace.csv`) |
| 9 | Structured FC/K0 scaling by land use + shuffled control | **pre-registered, code tested, not trained** | `docs/phase4/preregistration/item9_structured_fc_k0_scaling.md`, tag `prereg-item9-v1` (`dfe729b`); Model S / S-shuffled / S-time in `models/dhbv.py`, `models/data.py`, `experiments/train.py`; analysis `experiments/prereg_item9_analysis.py`; tests `tests/test_model_s_equivalence.py`, `tests/test_default_path_unchanged.py`, `tests/test_prereg_analysis.py` (all passed) |
| 10 | Models C, D, D-no-edges | **C: not selected. D: closed as untestable on the current 18 (user decision 2026-12-04)** | C: `docs/final/RESULTS_SUMMARY.md`. D: `docs/phase4/itemD/PHASE1B.md`. There are 6 edges and one three-level chain (Des Plaines), but only 4 receivers; with n = 4 the minimum possible two-sided Wilcoxon p is 0.125, so the pre-registered rule cannot pass. No D pre-registration, no D runs |
| 11 | Larger, more varied catchment pool | **not started, on hold (user decision 2026-12-04)** | scoping only: `docs/phase1/item11_scoping.md`; automatic effluent screen, unreviewed: `docs/phase1/item11_effluent_screen.csv` |
| 12 | Status-quo land-use baseline | **not started** | no evidence found |

## Screening funnel (summary; full version in `docs/phase1/screening_funnel_full.md`)

**GAGES-II pool** (`docs/phase1/pool_funnel.json`):

| Stage | Gauges |
|---|---|
| all gauges | 9,067 |
| non-reference | 7,120 |
| developed-land change 2001-06 ≥ 1% | 960 |
| area 25-1,500 km² | 712 |
| active | 623 |
| ≥ 18 flow years | 288 |
| no major dams | 194 |
| low storage | **186** |

**Screening of the pool** (`screening_ranked.csv`): 183 with an NLDI basin; 151 with overlap completeness ≥ 0.95;
142 with basin area within 10% of GAGES-II; **116 passing both** (derived by the audit, not in an earlier doc).

**Selection history:**

| Stage | Selected | Main comparison | Commit |
|---|---|---|---|
| Round 1 | 8 | | |
| Expansion round | 22 | | `e839842` |
| −3 Calumet, +Hickory | 20 | | `3553b86` |
| +Kress | **21** | | `8e5c763` |
| Rowlett excluded | | 20 | `7c7824b` |
| McMullen excluded | | 19 | `4638bb2` |
| Pheasant Branch excluded | | **18** | `9e1b413` |

- **No "retained after initial screening" count exists.**
- **"22" was a selection stage, not a screening result.**

## Static inputs: 25 (not "24 GAGES-II")

Source: `nn_static_inputs` in every run's `config.json`; `preprocessing/build_dataset.py` (`static_block`,
`gagesii_static`, `climate_attributes`).

| Group | n | Attributes |
|---|---|---|
| GAGES-II | 11 | `log_area_km2`, `elev_mean_m`, `slope_pct`, `compactness`, `awc`, `permeability`, `clay_pct`, `sand_pct`, `rock_depth`, `water_table_depth`, `topwet` |
| Daymet climate, training period only (WY1986-2004) | 8 | `p_mean`, `pet_mean` (calibrated Hamon), `aridity`, `frac_snow`, `high_prec_freq`, `high_prec_dur`, `low_prec_freq`, `low_prec_dur` |
| NLCD 2006 land-use fractions | 6 | `static_urban`, `static_developed_open`, `static_agriculture`, `static_forest`, `static_wetland_water`, `static_other` |

- **`log_area_km2`:** log10 of GAGES-II `DRAIN_SQKM`, except 6 catchments with an override
  (`definitions.RUNOFF_AREA_KM2`): Pheasant Branch's USGS contributing area, and the outline areas of the 5 catchments
  rebuilt on NHDPlus HR.
- **Correction:** the earlier slide figure "24 GAGES-II static attributes" was wrong. There are 25 static inputs,
  11 of them from GAGES-II.

## Split

From `preprocessing/definitions.py`:

| Period | Dates |
|---|---|
| Warm-up | 1980-01-01 .. 1985-09-30 |
| Train | WY1986-2004 (1985-10-01 .. 2004-09-30) |
| Test | WY2005-2023 (2004-10-01 .. 2023-09-30) |

- **Static land-use snapshot:** NLCD 2006.
- **Target:** measured streamflow, with USGS-estimated days masked.
- **Validation protocol for future variant selection** (`docs/phase4/followup_plan.md`): fit WY1986-1998, validate
  WY1999-2004. The test period is used only for a pre-chosen final candidate.

## Final results (dataset-v2, 5 seeds, test WY2005-2023)

Source: `docs/slides/results_numbers.csv`, identical to `docs/phase4/comparison_v2/comparison.json`; per-catchment
values in `comparison_v2/paired_differences_test_nse.csv`.

| Model | Median NSE | Median KGE |
|---|---|---|
| A (static) | **0.738** | **0.775** |
| B (annual land use) | 0.731 | 0.799 |
| B-shuffled | 0.752 | 0.770 |
| B-time | 0.726 | 0.770 |

| Comparison | Δ median NSE | Median paired Δ | Wilcoxon p (two-sided) | Bootstrap 95% CI (median paired Δ) | Result |
|---|---|---|---|---|---|
| B − A | −0.007 | −0.014 | 0.048 | [−0.039, +0.004] | win not met; B better in 8/18 |
| B − B-shuffled | −0.021 | −0.017 | 0.001 | [−0.037, −0.005] | B worse (15/18) |
| B − B-time | +0.005 | −0.005 | 0.442 | [−0.036, +0.013] | **inconclusive** |
| B-shuffled − A | +0.013 | +0.004 | 0.081 | [−0.004, +0.011] | equivalent within δ |
| B-time − A | −0.013 | +0.002 | 0.468 | [−0.052, +0.014] | no difference shown |

- **Pre-registered margin:** δ = +0.021 NSE (`analysis_plan.md`; `comparison.json` `noise_floor`).
- **Largest per-catchment drop:** Long Cr 02142900, B − A = −0.392.
- **RMSE:** no RMSE on the slides, but RMSE is reported in `docs/phase3/multiseed/model_A_multiseed_aggregate.csv`,
  `docs/phase4/multiseed_v2/*_aggregate.csv`, `docs/phase4/comparison_v2/per_catchment.csv` and `README_v2.md`
  §6-7.
- **Seed count and power:** `docs/phase4/seed_count/README.md`.

## Aggregation convention: do not mix

- **Primary metric (pre-registered; use this):** the median over the 18 catchments of each catchment's 5-seed mean.
  Model A: **NSE 0.738, KGE 0.775**. Used in `comparison.json`, the slides and this file.
- **A different convention, not to be mixed in:** the mean over seeds of each seed's median over catchments. Model A:
  NSE 0.747, KGE 0.782. It appears in the `*_multiseed_aggregate.csv` files and in the "median" rows of the aggregate
  tables in `docs/phase3/README.md` and `README_v2.md` §6.
- **Never compare a number from one convention with a number from the other.**

## Superseded or pre-freeze results still in the repo (kept, labelled)

| Item | Status |
|---|---|
| `experiments/runs/model_B_seed*`, `model_Bs_seed*`; `docs/phase4/comparison/`, `docs/phase4/multiseed/`, `docs/phase4/README.md` | `dataset-v1`, superseded (`SUPERSEDED.md`, `c2aed9d`) |
| `experiments/runs/model_A_run1` | 20 catchments, before the freeze; superseded by the 5-seed runs |
| `experiments/runs/model_A_seed*` | ran on `dataset-v1`; valid for v2 (bit-identical check) |

## Not in git

`data/processed` (v2), `data/processed_v1` and `data/raw` are gitignored. They are backed up as private release
assets with restore verified (`docs/DATA_BACKUP.md`).

## Decisions log

**2026-12-02:**

1. `docs-sync` merged into `main`.
2. Data backup approved: release assets for dataset-v2, dataset-v1, and `data/raw` without `_screening_cache`.
3. **10 seeds for all new comparisons,** with A run on the same 10 seeds for any paired comparison.
4. **Margin δ = 0.021 fixed.** Validation-period runs use max(0.021, validation noise floor).
5. **Pass rule unchanged.** Results are always reported as an effect size with a bootstrap 95% CI. Failing to pass is
   not evidence of no effect.
6. Item 7: the exploratory in-sample pre-step is allowed. The confirmatory test is not approved yet.
7. Item 9: code and the zero-scaling equivalence test are approved. No training.

**2026-12-03:**

1. **Item 7:** the primary H1 is within-catchment, with "Partial" noted as a union (nominal false-positive rate up
   to about 0.10). No multiplicity correction.
2. **Item 9:** S-time added as a reporting control, its ramp scaled to the pooled SD of S's urban covariate; the
   noise floor is committed before any S result is opened.
3. **Both pre-registrations locked:** tags `prereg-item7-v1` and `prereg-item9-v1` (`dfe729b`), before any training.
4. **Model C pre-registration locked** (tag `prereg-itemC-v1`), before the item 9 selection or the item 7
   analysis was opened.
5. **Unattended pipeline started 2026-12-03 15:44 EST** (`experiments/pipeline.py`, `scripts/run_pipeline.sh`).
   - Cutoff 2026-12-04T21:43:00-05:00.
   - The user authorized stage d (S final stage, only if S is Selected) and stage e (C controls and final stage, only
     if C beats A) in advance.
6. **2026-12-03 18:25: switched to `caffeinate -dims`** (user decision). The Mac had been sleeping on battery
   with the lid closed, stalling training.
   - A standalone `caffeinate -dims -w <pipeline pid>` now covers the running pipeline.
   - New launches (`run_pipeline.sh`, `run_queue.py`) use `-dims`.
   - Keep the Mac on AC power with the lid open: `-s` holds only on AC power, and a closed lid can still force sleep.
7. **2026-12-04, stage D1 (read-only):** Model D is untestable on the current 18.
   - There are 6 edges and 1 three-level chain (Des Plaines), but only 4 receiving catchments.
   - No D draft was written. Adding the 83 item-11 candidates gives at most 8 receivers and no new chain.
   - Next is a user decision: drop D, redesign the test, or build a larger, differently screened network pool.
8. **2026-12-04, user decisions:**
   - Model D is closed as untestable on the current 18 catchments (6 edges, 4 receivers, one three-level chain,
     minimum possible Wilcoxon p = 0.125). No new pre-registration and no downloads.
   - Item 11 is on hold. Items 8 and 12 are not started. Nothing new is started.
   - **Proposed future work, not planned:** a connected-network catchment pool, screened differently (for example
     relaxed area and dam filters), so that a message-passing model could be tested on enough receiving catchments.
