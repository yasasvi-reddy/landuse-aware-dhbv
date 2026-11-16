# Phase 4 (dataset-v2): B, B-shuffled and B-time vs A

Run 2026-11-16 on `dataset-v2` (land use and lag features use NLCD(*c* − 1); hash check enforced).

- **Seeds and settings:** 5 seeds each, 50 epochs, settings identical to Model A.
- **Pre-registration:** [followup_plan.md](followup_plan.md) and [analysis_plan.md](analysis_plan.md) (with Addendum 1)
  were committed before any v2 run (`c2aed9d`).
- **Sources:** numbers come from `experiments/compare_models.py` (confirmatory) or `experiments/diagnose_v2.py`
  (exploratory, labelled).
- **Superseded:** the v1 Model B results ([README.md](README.md)) are superseded by these.

## 1. Lag audit and dataset-v2

- **`dataset-v1` used NLCD(*c*) for calendar year *c*,** with no lag ([lag_audit.md](lag_audit.md)).
- **`dataset-v2` implements the agreed rule:** NLCD(*c* − 1) for land use and lag features, with lag features
  computed on the lagged series and NLCD 1985 backfill for 1980-1985.
- **`tests/test_landuse_timing.py`** asserts the rule on every day of 1980-2023 in all 21 files. It passes on v2 and
  fails on v1.
- **Tag, manifest and freeze statement:** tag `dataset-v2`; manifest with whole-file and per-block hashes;
  [dataset-v2/DATA_FREEZE.md](dataset-v2/DATA_FREEZE.md). `dataset-v1` is kept.

## 2. Model A on v2: unaffected

- **Inputs:** `/static`, `/weather` and `/target` (and `/annual`, `/pet_calibration`) are array-identical between
  v1 and v2 in all 21 files.
- **Rerun:** Model A seed 111111 rerun on v2 reproduced the v1 run bit for bit: 50 losses, all model tensors,
  normalization stats, daily simulation and metrics ([dataset-v2/model_A_v2_check.md](dataset-v2/model_A_v2_check.md)).
- **So the A 5-seed results are valid for v2:** primary metric 0.738.

## 3. Confirmatory results (pre-registered)

Primary metric (median over the 18 of 5-seed mean test NSE): A **0.738**, B **0.731**, B-shuffled **0.752**, B-time **0.726**.

### B over A: win condition **not met**

| Criterion | Required | Observed (all 18) | Met? |
|---|---|---|---|
| 1. Δ median test NSE (B − A) | ≥ +0.021 | -0.007 | no |
| 2. Wilcoxon B − A | p < 0.05, positive | p = 0.048, negative (B better in 8/18) | no |
| 3. Bootstrap 95% CI, median paired diff | excludes 0, positive | [-0.039, +0.004] | no |
| 4. B over B-shuffled | same criteria | Δ -0.021, p = 0.0010, CI [-0.037, -0.005], B better in 3/18 | no |

- **B vs A is within the noise floor in size,** with a small, consistent negative tendency:
  - Wilcoxon p = 0.048 on the negative side;
  - B's median test NSE is below A's on each of the 5 seeds (per-seed medians A 0.765/0.728/0.733/0.750/0.761,
    B 0.747/0.703/0.722/0.748/0.751).
- **B loses to B-shuffled significantly:**
  - p = 0.0010, the CI excludes 0, B is worse in 15 of 18;
  - Δ of medians -0.021, at the noise floor in size.
- **B-shuffled vs A:** equivalent within the noise floor (Δ +0.013, CI [-0.004, +0.011], p = 0.08).
- **Urban-change subset** (the 11 fixed catchments): B − A Δ -0.007, median paired -0.020, p = 0.083, B better in 4/11. B − B-shuffled p = 0.019, B better in 2/11. **Not met.**
- **Post-change years:** median NSE A 0.748, B 0.731, B-shuffled 0.757, B-time 0.724.

### B vs B-time: outcome **(d) inconclusive**, and uninformative about mechanism

| Outcome | Criterion | Observed | Met? |
|---|---|---|---|
| (a) B beats B-time | Δ ≥ +0.021, p < 0.05 positive, CI excludes 0 | Δ +0.005, p = 0.44, B better in 7/18 | no |
| (b) Equivalent | \|Δ\| < 0.021 and CI of median Δ within ±0.021 | \|Δ\| = 0.005 (yes), CI [-0.036, +0.013] (no, lower end beyond −0.021) | no |
| (c) B-time beats B | (a) reversed | not met | no |
| **(d) Inconclusive** | none of the above | | **yes** |

- **Interpretation gate (fixed in the plan):** the time-index reading needs B to differ from A. It doesn't
  (\|Δ\| = 0.007 < 0.021, CI includes 0).
- **So the B vs B-time comparison is uninformative about whether B uses land use as a time index.**
  Equivalence could not be shown either, because the seed spread is too wide.
- **B-time vs A:** Δ -0.013, p = 0.47, CI [-0.052, +0.014]. No difference shown, and not equivalent within the floor.

## 4. Noise-floor comparison

| Model | Between-seed std of aggregate median test NSE | Per-catchment test-NSE std (median / max) |
|---|---|---|
| A | 0.016 | 0.023 / 0.131 |
| B | 0.021 | 0.036 / 0.167 |
| B-shuffled | 0.020 | 0.026 / 0.071 |
| B-time | 0.027 | 0.027 / 0.131 |

- **Pre-registered floor: 0.021.** Every difference among A, B, B-shuffled and B-time is below it in size.
  The largest is B − B-shuffled at -0.021.
- **All three land-use variants vary more between seeds than A does** (0.020-0.027 against 0.016). On this
  training set, a 5-seed comparison resolves differences of about 0.02-0.03 at best.

## 5. Abnormal training: flagged

- **No NaN batches, divergence or failed runs** in any of the 15 v2 runs. Final losses were 0.88-0.93.
- **One seed behaved differently:** model Bt seed 333333: aggregate median test NSE 0.686 vs others 0.742 ± 0.012 (the plan's 3-std rule).
  - Training was normal: loss 0.887, median train NSE 0.72.
  - Its test NSE is below the other four B-time seeds in 17 of 18 catchments (Long Cr −0.25, Sweetwater Cr
    −0.20).
  - This is a test-period generalization failure, the same pattern as v1 B seed 222222.
  - **Post-hoc sensitivity:** without it, B-time's primary metric is 0.742, B − B-time −0.016 and B-time − A
    +0.011. The confirmatory outcome above stands as computed on 5 seeds.
- **Operational notes (no effect on results; runs are deterministic):**
  - Two memory-pressure slowdowns: swap filled and a few epochs took 8-10 minutes.
  - The queued seed-222222 B and B-shuffled runs were stopped before their first epoch (to stay under a task
    time limit) and rerun from scratch.

## 6. Aggregate across catchments: mean ± std over 5 seeds

| Model | Statistic across 18 | NSE train | NSE test | NSE gap | KGE test | r | α | β | RMSE test |
|---|---|---|---|---|---|---|---|---|---|
| A | median | 0.73 ± 0.01 | 0.75 ± 0.02 | -0.02 ± 0.01 | 0.78 ± 0.03 | 0.87 ± 0.01 | 0.90 ± 0.08 | 1.02 ± 0.07 | 1.17 ± 0.03 |
| A | mean | 0.72 ± 0.01 | 0.71 ± 0.01 | 0.01 ± 0.01 | 0.75 ± 0.03 | 0.86 ± 0.00 | 0.89 ± 0.08 | 1.02 ± 0.07 | 1.26 ± 0.03 |
| B | median | 0.74 ± 0.02 | 0.73 ± 0.02 | 0.01 ± 0.02 | 0.79 ± 0.01 | 0.87 ± 0.00 | 0.97 ± 0.07 | 1.06 ± 0.05 | 1.16 ± 0.04 |
| B | mean | 0.72 ± 0.01 | 0.67 ± 0.02 | 0.05 ± 0.02 | 0.75 ± 0.01 | 0.85 ± 0.00 | 0.99 ± 0.06 | 1.07 ± 0.04 | 1.33 ± 0.04 |
| B-shuffled | median | 0.74 ± 0.02 | 0.75 ± 0.02 | -0.02 ± 0.00 | 0.77 ± 0.04 | 0.88 ± 0.01 | 0.88 ± 0.08 | 0.99 ± 0.07 | 1.15 ± 0.05 |
| B-shuffled | mean | 0.72 ± 0.02 | 0.72 ± 0.02 | 0.01 ± 0.01 | 0.74 ± 0.04 | 0.86 ± 0.00 | 0.87 ± 0.07 | 1.00 ± 0.05 | 1.25 ± 0.03 |
| B-time | median | 0.74 ± 0.01 | 0.73 ± 0.03 | 0.03 ± 0.01 | 0.76 ± 0.03 | 0.87 ± 0.01 | 0.88 ± 0.07 | 1.01 ± 0.07 | 1.16 ± 0.07 |
| B-time | mean | 0.73 ± 0.01 | 0.69 ± 0.04 | 0.04 ± 0.03 | 0.74 ± 0.02 | 0.85 ± 0.01 | 0.91 ± 0.08 | 1.02 ± 0.06 | 1.28 ± 0.07 |

## 7. Per-catchment paired differences (5-seed mean test NSE)

Sorted by B − A. ★ marks the urban-change subset; urban Δ is 2004 → 2023 in pp. β is the 5-seed mean test volume ratio.

| STAID | Cluster | Urban Δ | A | B | B-shuf | B-time | B − A | B − B-shuf | B − B-time | β A | β B | β B-shuf | β B-time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 02142900 ★ | charlotte | 12.9 | 0.403 | 0.011 | 0.398 | 0.331 | -0.392 | -0.387 | -0.320 | 1.20 | 1.45 | 1.22 | 1.26 |
| 05551700 ★ | fox_river | 8.7 | 0.715 | 0.601 | 0.733 | 0.679 | -0.114 | -0.133 | -0.079 | 0.96 | 1.05 | 0.93 | 1.00 |
| 05551200 ★ | fox_river | 9.8 | 0.751 | 0.679 | 0.756 | 0.765 | -0.072 | -0.077 | -0.086 | 0.94 | 1.05 | 0.91 | 0.97 |
| 02337000 ★ | atlanta | 5.1 | 0.836 | 0.782 | 0.837 | 0.733 | -0.054 | -0.055 | +0.049 | 1.12 | 1.19 | 1.12 | 1.18 |
| 05529000 | des_plaines | 4.3 | 0.762 | 0.709 | 0.756 | 0.677 | -0.053 | -0.047 | +0.032 | 0.87 | 0.89 | 0.86 | 0.83 |
| 02146600 | charlotte | 3.9 | 0.424 | 0.394 | 0.418 | 0.415 | -0.030 | -0.024 | -0.021 | 1.23 | 1.29 | 1.26 | 1.22 |
| 05528000 | des_plaines | 4.7 | 0.800 | 0.777 | 0.801 | 0.664 | -0.023 | -0.024 | +0.113 | 0.90 | 0.91 | 0.89 | 0.84 |
| 02334885 ★ | atlanta | 14.7 | 0.669 | 0.647 | 0.682 | 0.706 | -0.022 | -0.034 | -0.058 | 0.88 | 1.07 | 0.89 | 0.98 |
| 05540060 ★ | isolated_kress | 7.1 | 0.770 | 0.750 | 0.776 | 0.808 | -0.020 | -0.026 | -0.058 | 0.83 | 0.90 | 0.81 | 0.85 |
| 05527800 ★ | des_plaines | 5.5 | 0.728 | 0.719 | 0.724 | 0.659 | -0.008 | -0.005 | +0.060 | 1.13 | 1.13 | 1.10 | 1.06 |
| 04087240 | root_river | 3.8 | 0.770 | 0.770 | 0.776 | 0.756 | +0.000 | -0.005 | +0.014 | 1.09 | 1.07 | 1.05 | 1.00 |
| 03362500 | indiana | 4.3 | 0.770 | 0.772 | 0.779 | 0.772 | +0.001 | -0.007 | +0.000 | 1.10 | 1.09 | 1.06 | 1.05 |
| 05539000 ★ | isolated_hickory | 7.3 | 0.777 | 0.779 | 0.773 | 0.781 | +0.002 | +0.006 | -0.002 | 0.90 | 1.00 | 0.87 | 0.97 |
| 05528500 | des_plaines | 1.2 | 0.705 | 0.712 | 0.709 | 0.719 | +0.007 | +0.003 | -0.007 | 0.84 | 0.83 | 0.82 | 0.80 |
| 05536255 ★ | isolated_calumet | 5.9 | 0.730 | 0.739 | 0.748 | 0.742 | +0.009 | -0.009 | -0.003 | 1.18 | 1.22 | 1.12 | 1.23 |
| 04087220 | root_river | 3.2 | 0.732 | 0.742 | 0.746 | 0.751 | +0.010 | -0.004 | -0.008 | 1.11 | 1.09 | 1.08 | 1.08 |
| 03362000 ★ | indiana | 8.2 | 0.708 | 0.723 | 0.704 | 0.711 | +0.015 | +0.019 | +0.012 | 0.91 | 0.92 | 0.87 | 0.90 |
| 03361850 ★ | indiana | 8.3 | 0.745 | 0.761 | 0.771 | 0.775 | +0.016 | -0.010 | -0.014 | 1.10 | 1.11 | 1.06 | 1.07 |

### Per catchment, B (v2): mean ± std over 5 seeds

| STAID | Cluster | NSE train | NSE test | NSE gap | KGE test | r | α | β | RMSE test |
|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.82 ± 0.01 | 0.78 ± 0.05 | 0.04 ± 0.04 | 0.78 ± 0.03 | 0.90 ± 0.02 | 1.05 ± 0.05 | 1.19 ± 0.02 | 0.94 ± 0.11 |
| 05539000 | isolated_hickory | 0.64 ± 0.02 | 0.78 ± 0.03 | -0.14 ± 0.03 | 0.84 ± 0.05 | 0.89 ± 0.01 | 0.94 ± 0.09 | 1.00 ± 0.07 | 1.29 ± 0.07 |
| 05528000 | des_plaines | 0.76 ± 0.03 | 0.78 ± 0.04 | -0.02 ± 0.02 | 0.85 ± 0.02 | 0.89 ± 0.01 | 1.00 ± 0.06 | 0.91 ± 0.03 | 0.67 ± 0.06 |
| 03362500 | indiana | 0.81 ± 0.01 | 0.77 ± 0.02 | 0.04 ± 0.01 | 0.80 ± 0.02 | 0.88 ± 0.01 | 0.90 ± 0.07 | 1.09 ± 0.07 | 1.13 ± 0.06 |
| 04087240 | root_river | 0.77 ± 0.03 | 0.77 ± 0.03 | 0.00 ± 0.02 | 0.83 ± 0.03 | 0.88 ± 0.01 | 0.94 ± 0.07 | 1.07 ± 0.06 | 0.86 ± 0.05 |
| 03361850 | indiana | 0.74 ± 0.02 | 0.76 ± 0.03 | -0.02 ± 0.03 | 0.80 ± 0.03 | 0.88 ± 0.01 | 0.94 ± 0.09 | 1.11 ± 0.07 | 1.42 ± 0.08 |
| 05540060 | isolated_kress | 0.75 ± 0.01 | 0.75 ± 0.05 | 0.00 ± 0.04 | 0.82 ± 0.04 | 0.89 ± 0.01 | 1.03 ± 0.11 | 0.90 ± 0.06 | 0.89 ± 0.08 |
| 04087220 | root_river | 0.69 ± 0.01 | 0.74 ± 0.03 | -0.05 ± 0.04 | 0.80 ± 0.02 | 0.87 ± 0.01 | 0.93 ± 0.08 | 1.09 ± 0.08 | 1.26 ± 0.08 |
| 05536255 | isolated_calumet | 0.68 ± 0.02 | 0.74 ± 0.02 | -0.06 ± 0.04 | 0.71 ± 0.04 | 0.87 ± 0.00 | 0.94 ± 0.09 | 1.22 ± 0.09 | 1.41 ± 0.06 |
| 03362000 | indiana | 0.76 ± 0.01 | 0.72 ± 0.01 | 0.03 ± 0.01 | 0.73 ± 0.08 | 0.86 ± 0.01 | 0.79 ± 0.08 | 0.92 ± 0.06 | 1.85 ± 0.04 |
| 05527800 | des_plaines | 0.74 ± 0.04 | 0.72 ± 0.04 | 0.02 ± 0.02 | 0.78 ± 0.04 | 0.86 ± 0.02 | 0.95 ± 0.08 | 1.13 ± 0.06 | 0.85 ± 0.07 |
| 05528500 | des_plaines | 0.76 ± 0.01 | 0.71 ± 0.02 | 0.05 ± 0.02 | 0.73 ± 0.07 | 0.86 ± 0.01 | 0.87 ± 0.09 | 0.83 ± 0.06 | 1.18 ± 0.04 |
| 05529000 | des_plaines | 0.71 ± 0.03 | 0.71 ± 0.06 | 0.00 ± 0.03 | 0.81 ± 0.03 | 0.87 ± 0.02 | 1.04 ± 0.07 | 0.89 ± 0.03 | 0.77 ± 0.08 |
| 05551200 | fox_river | 0.72 ± 0.01 | 0.68 ± 0.05 | 0.04 ± 0.06 | 0.80 ± 0.05 | 0.86 ± 0.01 | 1.10 ± 0.09 | 1.05 ± 0.05 | 1.08 ± 0.09 |
| 02334885 | atlanta | 0.63 ± 0.00 | 0.65 ± 0.03 | -0.01 ± 0.04 | 0.80 ± 0.02 | 0.83 ± 0.01 | 1.00 ± 0.07 | 1.07 ± 0.04 | 1.79 ± 0.09 |
| 05551700 | fox_river | 0.77 ± 0.02 | 0.60 ± 0.07 | 0.17 ± 0.07 | 0.77 ± 0.06 | 0.84 ± 0.02 | 1.15 ± 0.08 | 1.05 ± 0.05 | 0.81 ± 0.07 |
| 02146600 | charlotte | 0.60 ± 0.02 | 0.39 ± 0.08 | 0.21 ± 0.08 | 0.55 ± 0.05 | 0.69 ± 0.01 | 0.94 ± 0.12 | 1.29 ± 0.12 | 2.52 ± 0.16 |
| 02142900 | charlotte | 0.69 ± 0.02 | 0.01 ± 0.17 | 0.67 ± 0.19 | 0.35 ± 0.13 | 0.69 ± 0.02 | 1.34 ± 0.11 | 1.45 ± 0.10 | 3.12 ± 0.28 |

### Per catchment, B-shuffled (v2): mean ± std over 5 seeds

| STAID | Cluster | NSE train | NSE test | NSE gap | KGE test | r | α | β | RMSE test |
|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.82 ± 0.01 | 0.84 ± 0.01 | -0.02 ± 0.01 | 0.83 ± 0.02 | 0.92 ± 0.00 | 0.92 ± 0.04 | 1.12 ± 0.03 | 0.82 ± 0.02 |
| 05528000 | des_plaines | 0.76 ± 0.03 | 0.80 ± 0.03 | -0.04 ± 0.01 | 0.83 ± 0.02 | 0.90 ± 0.01 | 0.93 ± 0.05 | 0.89 ± 0.02 | 0.63 ± 0.04 |
| 03362500 | indiana | 0.80 ± 0.03 | 0.78 ± 0.03 | 0.02 ± 0.01 | 0.78 ± 0.04 | 0.89 ± 0.01 | 0.85 ± 0.10 | 1.06 ± 0.09 | 1.12 ± 0.06 |
| 05540060 | isolated_kress | 0.76 ± 0.01 | 0.78 ± 0.02 | -0.02 ± 0.02 | 0.74 ± 0.07 | 0.89 ± 0.01 | 0.87 ± 0.07 | 0.81 ± 0.05 | 0.84 ± 0.04 |
| 04087240 | root_river | 0.76 ± 0.03 | 0.78 ± 0.03 | -0.01 ± 0.01 | 0.80 ± 0.03 | 0.89 ± 0.01 | 0.89 ± 0.09 | 1.05 ± 0.08 | 0.85 ± 0.05 |
| 05539000 | isolated_hickory | 0.62 ± 0.02 | 0.77 ± 0.03 | -0.15 ± 0.03 | 0.70 ± 0.11 | 0.90 ± 0.00 | 0.76 ± 0.09 | 0.87 ± 0.08 | 1.31 ± 0.08 |
| 03361850 | indiana | 0.73 ± 0.02 | 0.77 ± 0.02 | -0.04 ± 0.02 | 0.78 ± 0.05 | 0.89 ± 0.01 | 0.87 ± 0.11 | 1.06 ± 0.10 | 1.39 ± 0.06 |
| 05551200 | fox_river | 0.71 ± 0.02 | 0.76 ± 0.01 | -0.05 ± 0.01 | 0.79 ± 0.07 | 0.87 ± 0.00 | 0.87 ± 0.08 | 0.91 ± 0.06 | 0.94 ± 0.03 |
| 05529000 | des_plaines | 0.71 ± 0.03 | 0.76 ± 0.03 | -0.04 ± 0.01 | 0.80 ± 0.01 | 0.88 ± 0.01 | 0.95 ± 0.06 | 0.86 ± 0.03 | 0.71 ± 0.04 |
| 05536255 | isolated_calumet | 0.67 ± 0.02 | 0.75 ± 0.01 | -0.07 ± 0.00 | 0.72 ± 0.03 | 0.87 ± 0.00 | 0.83 ± 0.11 | 1.12 ± 0.11 | 1.39 ± 0.04 |
| 04087220 | root_river | 0.70 ± 0.01 | 0.75 ± 0.03 | -0.05 ± 0.02 | 0.80 ± 0.02 | 0.87 ± 0.01 | 0.91 ± 0.08 | 1.08 ± 0.06 | 1.25 ± 0.07 |
| 05551700 | fox_river | 0.76 ± 0.02 | 0.73 ± 0.04 | 0.03 ± 0.02 | 0.81 ± 0.06 | 0.86 ± 0.02 | 0.92 ± 0.08 | 0.93 ± 0.06 | 0.66 ± 0.05 |
| 05527800 | des_plaines | 0.73 ± 0.04 | 0.72 ± 0.05 | 0.01 ± 0.01 | 0.77 ± 0.05 | 0.86 ± 0.02 | 0.90 ± 0.11 | 1.10 ± 0.09 | 0.84 ± 0.08 |
| 05528500 | des_plaines | 0.76 ± 0.03 | 0.71 ± 0.02 | 0.05 ± 0.01 | 0.72 ± 0.06 | 0.85 ± 0.01 | 0.86 ± 0.08 | 0.82 ± 0.04 | 1.19 ± 0.05 |
| 03362000 | indiana | 0.75 ± 0.02 | 0.70 ± 0.03 | 0.04 ± 0.02 | 0.66 ± 0.11 | 0.86 ± 0.01 | 0.73 ± 0.11 | 0.87 ± 0.09 | 1.91 ± 0.10 |
| 02334885 | atlanta | 0.62 ± 0.00 | 0.68 ± 0.02 | -0.06 ± 0.01 | 0.63 ± 0.04 | 0.84 ± 0.00 | 0.68 ± 0.04 | 0.89 ± 0.04 | 1.70 ± 0.04 |
| 02146600 | charlotte | 0.60 ± 0.02 | 0.42 ± 0.06 | 0.19 ± 0.04 | 0.58 ± 0.03 | 0.69 ± 0.01 | 0.91 ± 0.07 | 1.26 ± 0.06 | 2.47 ± 0.12 |
| 02142900 | charlotte | 0.71 ± 0.02 | 0.40 ± 0.07 | 0.31 ± 0.08 | 0.62 ± 0.04 | 0.71 ± 0.01 | 1.03 ± 0.11 | 1.22 ± 0.07 | 2.44 ± 0.15 |

### Per catchment, B-time (v2): mean ± std over 5 seeds

| STAID | Cluster | NSE train | NSE test | NSE gap | KGE test | r | α | β | RMSE test |
|---|---|---|---|---|---|---|---|---|---|
| 05540060 | isolated_kress | 0.75 ± 0.01 | 0.81 ± 0.01 | -0.05 ± 0.01 | 0.79 ± 0.07 | 0.91 ± 0.01 | 0.89 ± 0.07 | 0.85 ± 0.05 | 0.78 ± 0.02 |
| 05539000 | isolated_hickory | 0.65 ± 0.01 | 0.78 ± 0.02 | -0.13 ± 0.02 | 0.78 ± 0.06 | 0.89 ± 0.01 | 0.83 ± 0.09 | 0.97 ± 0.06 | 1.29 ± 0.07 |
| 03361850 | indiana | 0.74 ± 0.01 | 0.78 ± 0.02 | -0.03 ± 0.02 | 0.78 ± 0.04 | 0.89 ± 0.01 | 0.85 ± 0.08 | 1.07 ± 0.07 | 1.38 ± 0.07 |
| 03362500 | indiana | 0.80 ± 0.02 | 0.77 ± 0.02 | 0.03 ± 0.01 | 0.79 ± 0.04 | 0.88 ± 0.01 | 0.85 ± 0.08 | 1.05 ± 0.07 | 1.13 ± 0.06 |
| 05551200 | fox_river | 0.72 ± 0.00 | 0.77 ± 0.02 | -0.05 ± 0.03 | 0.83 ± 0.02 | 0.88 ± 0.01 | 0.95 ± 0.10 | 0.97 ± 0.07 | 0.92 ± 0.05 |
| 04087240 | root_river | 0.78 ± 0.02 | 0.76 ± 0.02 | 0.02 ± 0.01 | 0.78 ± 0.06 | 0.87 ± 0.01 | 0.84 ± 0.08 | 1.00 ± 0.07 | 0.89 ± 0.04 |
| 04087220 | root_river | 0.72 ± 0.01 | 0.75 ± 0.03 | -0.03 ± 0.02 | 0.76 ± 0.03 | 0.87 ± 0.01 | 0.83 ± 0.07 | 1.08 ± 0.05 | 1.24 ± 0.06 |
| 05536255 | isolated_calumet | 0.69 ± 0.01 | 0.74 ± 0.03 | -0.06 ± 0.03 | 0.70 ± 0.04 | 0.87 ± 0.01 | 0.89 ± 0.08 | 1.23 ± 0.08 | 1.41 ± 0.08 |
| 02337000 | atlanta | 0.82 ± 0.01 | 0.73 ± 0.10 | 0.09 ± 0.09 | 0.77 ± 0.09 | 0.89 ± 0.02 | 1.06 ± 0.10 | 1.18 ± 0.06 | 1.04 ± 0.18 |
| 05528500 | des_plaines | 0.78 ± 0.02 | 0.72 ± 0.03 | 0.06 ± 0.02 | 0.68 ± 0.07 | 0.86 ± 0.02 | 0.80 ± 0.09 | 0.80 ± 0.05 | 1.17 ± 0.06 |
| 03362000 | indiana | 0.75 ± 0.01 | 0.71 ± 0.02 | 0.04 ± 0.03 | 0.67 ± 0.08 | 0.86 ± 0.01 | 0.72 ± 0.08 | 0.90 ± 0.07 | 1.89 ± 0.07 |
| 02334885 | atlanta | 0.63 ± 0.01 | 0.71 ± 0.01 | -0.07 ± 0.01 | 0.78 ± 0.05 | 0.84 ± 0.00 | 0.87 ± 0.08 | 0.98 ± 0.05 | 1.64 ± 0.04 |
| 05551700 | fox_river | 0.76 ± 0.01 | 0.68 ± 0.06 | 0.08 ± 0.05 | 0.81 ± 0.05 | 0.86 ± 0.03 | 1.07 ± 0.09 | 1.00 ± 0.08 | 0.72 ± 0.07 |
| 05529000 | des_plaines | 0.72 ± 0.03 | 0.68 ± 0.07 | 0.04 ± 0.05 | 0.76 ± 0.02 | 0.86 ± 0.02 | 1.01 ± 0.10 | 0.83 ± 0.04 | 0.81 ± 0.08 |
| 05528000 | des_plaines | 0.76 ± 0.03 | 0.66 ± 0.09 | 0.10 ± 0.07 | 0.75 ± 0.05 | 0.85 ± 0.03 | 0.99 ± 0.11 | 0.84 ± 0.06 | 0.82 ± 0.11 |
| 05527800 | des_plaines | 0.76 ± 0.01 | 0.66 ± 0.07 | 0.10 ± 0.07 | 0.77 ± 0.03 | 0.83 ± 0.03 | 0.93 ± 0.11 | 1.06 ± 0.08 | 0.93 ± 0.10 |
| 02146600 | charlotte | 0.61 ± 0.02 | 0.41 ± 0.07 | 0.20 ± 0.06 | 0.58 ± 0.03 | 0.68 ± 0.01 | 0.88 ± 0.11 | 1.22 ± 0.06 | 2.47 ± 0.15 |
| 02142900 | charlotte | 0.69 ± 0.01 | 0.33 ± 0.13 | 0.36 ± 0.12 | 0.58 ± 0.07 | 0.70 ± 0.01 | 1.07 ± 0.14 | 1.26 ± 0.06 | 2.56 ± 0.25 |

## 8. B on dataset-v1 vs B on dataset-v2 (descriptive)

- **Primary metric:** v1 0.705 → v2 0.731. B − A moved from −0.034 (v1) to -0.007 (v2).
- **v2 is higher in 15 of 18 catchments,** median change +0.028.
- **Seed spread is smaller on v2:** between-seed std of the aggregate median 0.059 → 0.021. The v1 outlier
  seed 222222 is not an outlier on v2 (0.703 vs others 0.742 ± 0.014, under 3 std).
- **Largest per-catchment gains:** Long Cr (02142900) −0.17 → +0.01, McAlpine at Sardis (02146600) +0.29 →
  +0.39, Kress Cr (05540060) +0.69 → +0.75.
- **Reading:** with the correct timing, B no longer clearly loses to A. Both versions still fail to show a
  gain, and B still loses to B-shuffled.
- **The difference between v1 and v2 is not itself a pre-registered test.** The two versions differ only in
  land-use timing, but the v1-vs-v2 comparison is still descriptive.

| STAID | B v1 | B v2 | v2 − v1 |
|---|---|---|---|
| 05527800 | 0.74 ± 0.03 | 0.72 ± 0.04 | -0.022 |
| 05528000 | 0.79 ± 0.03 | 0.78 ± 0.04 | -0.013 |
| 05529000 | 0.72 ± 0.05 | 0.71 ± 0.06 | -0.013 |
| 03362500 | 0.76 ± 0.03 | 0.77 ± 0.02 | +0.008 |
| 02337000 | 0.77 ± 0.06 | 0.78 ± 0.05 | +0.012 |
| 04087240 | 0.76 ± 0.04 | 0.77 ± 0.03 | +0.014 |
| 03362000 | 0.71 ± 0.02 | 0.72 ± 0.01 | +0.017 |
| 05528500 | 0.69 ± 0.05 | 0.71 ± 0.02 | +0.022 |
| 05551700 | 0.58 ± 0.08 | 0.60 ± 0.07 | +0.025 |
| 02334885 | 0.62 ± 0.07 | 0.65 ± 0.03 | +0.030 |
| 03361850 | 0.73 ± 0.06 | 0.76 ± 0.03 | +0.033 |
| 05536255 | 0.70 ± 0.06 | 0.74 ± 0.02 | +0.036 |
| 05551200 | 0.64 ± 0.10 | 0.68 ± 0.05 | +0.042 |
| 04087220 | 0.70 ± 0.08 | 0.74 ± 0.03 | +0.045 |
| 05539000 | 0.73 ± 0.09 | 0.78 ± 0.03 | +0.048 |
| 05540060 | 0.69 ± 0.13 | 0.75 ± 0.05 | +0.056 |
| 02146600 | 0.29 ± 0.18 | 0.39 ± 0.08 | +0.100 |
| 02142900 | -0.17 ± 0.40 | 0.01 ± 0.17 | +0.183 |

## 9. Exploratory diagnostics (not confirmatory)

Computed on saved simulations with no training (`experiments/diagnose_v2.py`). Test period, 5-seed means, medians over
18 catchments. These describe the models; they decide nothing.

| | A | B | B-shuffled | B-time | observed |
|---|---|---|---|---|---|
| FHV, high-flow bias % (top 2%) | -7.4 | -2.7 | -9.1 | -9.9 | |
| FLV, low-flow bias % (bottom 30%, log) | -9.5 | -9.0 | -10.6 | -12.2 | |
| Richards-Baker flashiness | 0.353 | 0.389 | 0.350 | 0.350 | 0.383 |
| flashiness, sim / obs | 0.82 | 0.86 | 0.81 | 0.81 | |
| Spearman, per-year volume ratio vs urban % (WY1986-2023), median over catchments | -0.15 | +0.22 | -0.16 | -0.02 | |

**What stands out (exploratory):**

- **Opposite volume drift as catchments urbanize.** A's per-year volume ratio tends to fall as urban fraction
  rises (median ρ -0.15): a static land-use model increasingly under-predicts runoff as catchments urbanize. B's
  rises (median ρ +0.22, positive in 12/18 catchments, vs 7/18 for A).
  - So B does respond to urbanization in the expected direction. Its response is too strong or too early, and
    it over-predicts volume late in the record.
  - B-shuffled behaves like A. B-time is in between.
  - See [comparison_v2/exploratory_volume_ratio_vs_urban.png](comparison_v2/exploratory_volume_ratio_vs_urban.png).
- **High flows:** every model under-predicts the largest flows, B least (FHV median −2.7% vs −7 to −10%).
  - Where urban change is largest, B over-predicts peaks: Long Cr (02142900) +35%, Blackberry Cr (05551700) +17%, Ferson Cr (05551200) +12%.
- **Flashiness:** all models are less flashy than observed (ratio 0.81-0.86), B slightly the least.
- **Low flows:** FLV is dominated by model-independent structural error. It is extreme (−270 to −345%) in two
  Wisconsin catchments with near-zero baseflow, where the log-space metric is unstable. A, B, B-shuffled and
  B-time do not differ there.

## 10. Separately reported catchments (out-of-training, never pooled)

- **Evaluation:** each seed's main-set model, with its saved normalization statistics, run on these catchments.
  Test period, mean ± std over 5 seeds.
- **B-shuffled cannot be evaluated:** its permutation seeds are defined only for the main set.

| STAID | Case | Model | NSE | KGE | β | RMSE |
|---|---|---|---|---|---|---|
| 02146750 | McAlpine Cr below McMullen (gauge step change) | A | 0.28 ± 0.14 | 0.56 ± 0.05 | 1.15 ± 0.12 | 2.53 ± 0.24 |
| 02146750 | McAlpine Cr below McMullen (gauge step change) | B | 0.21 ± 0.13 | 0.53 ± 0.08 | 1.23 ± 0.12 | 2.65 ± 0.22 |
| 02146750 | McAlpine Cr below McMullen (gauge step change) | B-time | 0.36 ± 0.13 | 0.58 ± 0.05 | 1.15 ± 0.09 | 2.39 ± 0.24 |
| 05427948 | Pheasant Branch (water balance cannot close) | A | 0.29 ± 0.11 | 0.04 ± 0.13 | 1.91 ± 0.12 | 1.37 ± 0.11 |
| 05427948 | Pheasant Branch (water balance cannot close) | B | 0.23 ± 0.21 | -0.00 ± 0.23 | 1.94 ± 0.21 | 1.43 ± 0.19 |
| 05427948 | Pheasant Branch (water balance cannot close) | B-time | 0.35 ± 0.10 | 0.16 ± 0.15 | 1.78 ± 0.16 | 1.32 ± 0.09 |
| 08061540 | Rowlett Cr (imported water) | A | 0.46 ± 0.05 | 0.26 ± 0.12 | 0.54 ± 0.08 | 3.65 ± 0.17 |
| 08061540 | Rowlett Cr (imported water) | B | 0.50 ± 0.10 | 0.30 ± 0.18 | 0.55 ± 0.13 | 3.52 ± 0.35 |
| 08061540 | Rowlett Cr (imported water) | B-time | 0.45 ± 0.08 | 0.23 ± 0.12 | 0.52 ± 0.08 | 3.69 ± 0.26 |

## 11. Deviations from the plans

- **None in data, settings, seeds or criteria.**
- **Post-hoc additions, labelled above:** the B-time sensitivity without seed 333333.
- **Operational:** two seed-222222 runs restarted from scratch before their first epoch, as noted in §5.
