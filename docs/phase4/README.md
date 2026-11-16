# Phase 4 (v1, SUPERSEDED): Model B (dynamic land use) vs Model A vs B-shuffled

> **SUPERSEDED: dataset-v1 land-use timing error.** Everything in this file about Model B and B-shuffled is
> superseded:
> - the B and B-shuffled v1 runs (`experiments/runs/model_B_seed*`, `model_Bs_seed*`);
> - their diagnostics (`experiments/diagnose_b.py` outputs, `comparison/diagnostics_*`);
> - the separate-case evaluation of B;
> - the B-vs-A and B-vs-B-shuffled comparison (`comparison/`, `multiseed/`).
>
> `dataset-v1` fed day *c* with NLCD(*c*) instead of the agreed NLCD(*c* − 1)
> ([lag_audit.md](lag_audit.md), [dataset-v2/DATA_FREEZE.md](dataset-v2/DATA_FREEZE.md)). Nothing has been deleted.
> These v1 results were seen before the v2 runs. The pre-registered Model B is B on `dataset-v2`; see
> [followup_plan.md](followup_plan.md) and [README_v2.md](README_v2.md).
>
> The Model A numbers quoted here stay valid for v2, subject to the v2 check in
> [dataset-v2/model_A_v2_check.md](dataset-v2/model_A_v2_check.md).

Run 2026-11-15/16 on frozen `dataset-v1` (hash check enforced), 5 seeds each, 50 epochs, settings identical to
Model A. The pre-registered plan, [analysis_plan.md](analysis_plan.md), was committed (`fd24f97`) before any B
result existed. Every number below comes from `experiments/compare_models.py` (pre-registered) unless it is
marked **post hoc**.

## Result

**B does not beat A. On the pre-registered criteria, B is worse than both A and B-shuffled.**

| Win condition (B over A) | Required | Observed (all 18) | Met? |
|---|---|---|---|
| 1. Δ median test NSE (B − A) | ≥ +0.021 | -0.034 | no |
| 2. Wilcoxon B − A | p < 0.05, positive | p = 7.6e-05, **negative** (B better in 1/18) | no |
| 3. Bootstrap 95% CI, median paired diff (B − A) | excludes 0, positive | [-0.071, -0.015] | no (excludes 0 on the negative side) |
| 4. B over B-shuffled | same criteria | Δ median -0.040, p = 8.4e-04, CI [-0.071, -0.014], B better in 4/18 | no |

- **Urban-change subset** (11 catchments with ≥ 5 pp urban change 2004-2023, fixed in the plan):
  - B − A: Δ median -0.027, median paired -0.052, p = 0.0029, B better in 1/11.
  - B − B-shuffled: Δ median -0.043, p = 0.0068, B better in 2/11.
  - **Not met.** B is worst exactly where land use changed most.
- **Post-change years** (subset catchments, test years with urban ≥ 3 pp above 2004): median NSE A 0.748, B 0.689, B-shuffled 0.756.
- **B-shuffled vs A:** indistinguishable.
  - Δ median +0.006, p = 0.35, CI [-0.009, +0.004].
  - Adding six land-use inputs that carry no temporal information neither helps nor hurts. **The loss in B comes
    from the real land-use time series,** not from the extra input width.

## Noise-floor comparison

- **The pre-registered noise floor is 0.021** (from Model A's between-seed std of median test NSE, 0.016).
- **B − A = -0.034 and B − B-shuffled = -0.040.** Both exceed the floor in
  magnitude, in the wrong direction.
- **B-shuffled − A = +0.006**, within the floor.
- **Seed spread is much higher for B.** Between-seed std of the aggregate median test NSE: A 0.016, B 0.059,
  B-shuffled 0.023.
  - Per-catchment test-NSE std, median: A 0.023, B 0.060, B-shuffled 0.033.
  - B's results depend more on the seed, mostly because of seed 222222 (below).

## Abnormal training: flagged

- **No NaN batches, divergence or stalls in any of the 10 runs.** Final losses were 0.89-0.93, the same as A.
- **One seed behaved differently:** model B seed 222222: aggregate median test NSE 0.609 vs others 0.737 ± 0.018 (more than 3 std; the plan's rule).
  - Its training was normal: loss 0.896, train NSE 0.59-0.79.
  - Its test NSE is below the mean of the other four B seeds in all 18 catchments, with test volume over-predicted (Long Cr test NSE −0.35).
  - This is a test-period generalization failure, not a training failure.
- **Post-hoc sensitivity (not pre-registered; the 5-seed result above stands):**
  - Without seed 222222, B's primary metric is 0.731 vs A 0.738.
  - The median paired difference is -0.006, and B is better in 5/18.
  - So the size of the loss depends on that seed, but even without it B does not improve on A.

## Aggregate across catchments: mean ± std over 5 seeds (same format as Model A)

| Model | Statistic across 18 | NSE train | NSE test | NSE gap | KGE test | r | α | β | RMSE test |
|---|---|---|---|---|---|---|---|---|---|
| A | median | 0.73 ± 0.01 | 0.75 ± 0.02 | -0.02 ± 0.01 | 0.78 ± 0.03 | 0.87 ± 0.01 | 0.90 ± 0.08 | 1.02 ± 0.07 | 1.17 ± 0.03 |
| A | mean | 0.72 ± 0.01 | 0.71 ± 0.01 | 0.01 ± 0.01 | 0.75 ± 0.03 | 0.86 ± 0.00 | 0.89 ± 0.08 | 1.02 ± 0.07 | 1.26 ± 0.03 |
| B | median | 0.73 ± 0.02 | 0.71 ± 0.06 | 0.03 ± 0.04 | 0.76 ± 0.05 | 0.87 ± 0.01 | 1.00 ± 0.11 | 1.09 ± 0.07 | 1.21 ± 0.10 |
| B | mean | 0.72 ± 0.02 | 0.64 ± 0.06 | 0.08 ± 0.06 | 0.73 ± 0.04 | 0.85 ± 0.01 | 1.03 ± 0.10 | 1.10 ± 0.07 | 1.39 ± 0.12 |
| B-shuffled | median | 0.73 ± 0.03 | 0.74 ± 0.02 | -0.02 ± 0.01 | 0.77 ± 0.05 | 0.87 ± 0.01 | 0.88 ± 0.09 | 1.00 ± 0.07 | 1.17 ± 0.04 |
| B-shuffled | mean | 0.71 ± 0.02 | 0.70 ± 0.03 | 0.01 ± 0.01 | 0.74 ± 0.04 | 0.86 ± 0.01 | 0.88 ± 0.09 | 1.01 ± 0.07 | 1.27 ± 0.05 |

Primary metric (median over catchments of 5-seed mean test NSE): A 0.738, B 0.705, B-shuffled 0.744.

- B: between-seed std of aggregate median test NSE 0.059; per-catchment test-NSE std median 0.060, max 0.399.
- B-shuffled: between-seed std of aggregate median test NSE 0.023; per-catchment test-NSE std median 0.033, max 0.165.

## Per-catchment paired differences (5-seed mean test NSE)

Sorted by B − A. ★ marks the urban-change subset. Urban Δ is the 2004 → 2023 change in pp. β is the test volume
ratio (simulated / observed, 5-seed mean).

| STAID | Cluster | Urban Δ | NSE A | NSE B | NSE B-shuf | B − A | B − B-shuf | B-shuf − A | β A | β B | β B-shuf |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 02142900 ★ | charlotte | 12.9 | 0.403 | -0.172 | 0.341 | -0.575 | -0.513 | -0.061 | 1.20 | 1.51 | 1.26 |
| 05551700 ★ | fox_river | 8.7 | 0.715 | 0.575 | 0.737 | -0.140 | -0.162 | +0.022 | 0.96 | 1.06 | 0.94 |
| 02146600 | charlotte | 3.9 | 0.424 | 0.294 | 0.380 | -0.130 | -0.086 | -0.044 | 1.23 | 1.37 | 1.30 |
| 05551200 ★ | fox_river | 9.8 | 0.751 | 0.637 | 0.746 | -0.114 | -0.109 | -0.005 | 0.94 | 1.07 | 0.92 |
| 05540060 ★ | isolated_kress | 7.1 | 0.770 | 0.694 | 0.768 | -0.076 | -0.074 | -0.002 | 0.83 | 0.95 | 0.82 |
| 02337000 ★ | atlanta | 5.1 | 0.836 | 0.770 | 0.834 | -0.066 | -0.064 | -0.002 | 1.12 | 1.20 | 1.13 |
| 02334885 ★ | atlanta | 14.7 | 0.669 | 0.617 | 0.685 | -0.051 | -0.068 | +0.016 | 0.88 | 1.10 | 0.89 |
| 05539000 ★ | isolated_hickory | 7.3 | 0.777 | 0.731 | 0.775 | -0.046 | -0.043 | -0.003 | 0.90 | 1.05 | 0.88 |
| 05529000 | des_plaines | 4.3 | 0.762 | 0.722 | 0.743 | -0.040 | -0.021 | -0.019 | 0.87 | 0.88 | 0.87 |
| 04087220 | root_river | 3.2 | 0.732 | 0.697 | 0.741 | -0.035 | -0.044 | +0.009 | 1.11 | 1.15 | 1.07 |
| 05536255 ★ | isolated_calumet | 5.9 | 0.730 | 0.703 | 0.747 | -0.027 | -0.044 | +0.017 | 1.18 | 1.28 | 1.14 |
| 03361850 ★ | indiana | 8.3 | 0.745 | 0.729 | 0.756 | -0.016 | -0.028 | +0.011 | 1.10 | 1.14 | 1.07 |
| 05528500 | des_plaines | 1.2 | 0.705 | 0.689 | 0.704 | -0.015 | -0.014 | -0.001 | 0.84 | 0.86 | 0.83 |
| 04087240 | root_river | 3.8 | 0.770 | 0.756 | 0.763 | -0.014 | -0.007 | -0.007 | 1.09 | 1.10 | 1.06 |
| 05528000 | des_plaines | 4.7 | 0.800 | 0.790 | 0.790 | -0.010 | +0.000 | -0.010 | 0.90 | 0.89 | 0.90 |
| 03362500 | indiana | 4.3 | 0.770 | 0.764 | 0.762 | -0.007 | +0.002 | -0.009 | 1.10 | 1.11 | 1.07 |
| 03362000 ★ | indiana | 8.2 | 0.708 | 0.706 | 0.705 | -0.002 | +0.002 | -0.003 | 0.91 | 0.96 | 0.89 |
| 05527800 ★ | des_plaines | 5.5 | 0.728 | 0.741 | 0.713 | +0.014 | +0.028 | -0.014 | 1.13 | 1.12 | 1.11 |

## Per catchment, Model B: mean ± std over 5 seeds

| STAID | Cluster | NSE train | NSE test | NSE gap | KGE test | r | α | β | RMSE test |
|---|---|---|---|---|---|---|---|---|---|
| 05528000 | des_plaines | 0.76 ± 0.02 | 0.79 ± 0.03 | -0.03 ± 0.01 | 0.84 ± 0.02 | 0.90 ± 0.01 | 0.98 ± 0.06 | 0.89 ± 0.03 | 0.65 ± 0.05 |
| 02337000 | atlanta | 0.82 ± 0.02 | 0.77 ± 0.06 | 0.05 ± 0.04 | 0.76 ± 0.05 | 0.90 ± 0.01 | 1.07 ± 0.08 | 1.20 ± 0.04 | 0.97 ± 0.12 |
| 03362500 | indiana | 0.80 ± 0.02 | 0.76 ± 0.03 | 0.04 ± 0.02 | 0.79 ± 0.03 | 0.88 ± 0.01 | 0.91 ± 0.09 | 1.11 ± 0.08 | 1.15 ± 0.07 |
| 04087240 | root_river | 0.76 ± 0.03 | 0.76 ± 0.04 | 0.01 ± 0.02 | 0.81 ± 0.03 | 0.88 ± 0.01 | 0.96 ± 0.09 | 1.10 ± 0.07 | 0.89 ± 0.07 |
| 05527800 | des_plaines | 0.76 ± 0.02 | 0.74 ± 0.03 | 0.01 ± 0.01 | 0.80 ± 0.03 | 0.87 ± 0.01 | 0.95 ± 0.08 | 1.12 ± 0.06 | 0.82 ± 0.05 |
| 05539000 | isolated_hickory | 0.64 ± 0.02 | 0.73 ± 0.09 | -0.09 ± 0.07 | 0.80 ± 0.08 | 0.88 ± 0.02 | 1.00 ± 0.15 | 1.05 ± 0.10 | 1.42 ± 0.21 |
| 03361850 | indiana | 0.73 ± 0.04 | 0.73 ± 0.06 | -0.00 ± 0.05 | 0.76 ± 0.06 | 0.87 ± 0.01 | 0.96 ± 0.14 | 1.14 ± 0.11 | 1.51 ± 0.16 |
| 05529000 | des_plaines | 0.71 ± 0.03 | 0.72 ± 0.05 | -0.01 ± 0.03 | 0.81 ± 0.01 | 0.87 ± 0.01 | 1.03 ± 0.07 | 0.88 ± 0.02 | 0.76 ± 0.07 |
| 03362000 | indiana | 0.74 ± 0.03 | 0.71 ± 0.02 | 0.04 ± 0.01 | 0.74 ± 0.11 | 0.85 ± 0.01 | 0.82 ± 0.12 | 0.96 ± 0.10 | 1.90 ± 0.08 |
| 05536255 | isolated_calumet | 0.68 ± 0.02 | 0.70 ± 0.06 | -0.02 ± 0.07 | 0.66 ± 0.08 | 0.87 ± 0.01 | 1.00 ± 0.14 | 1.28 ± 0.12 | 1.50 ± 0.14 |
| 04087220 | root_river | 0.69 ± 0.02 | 0.70 ± 0.08 | -0.01 ± 0.07 | 0.76 ± 0.08 | 0.86 ± 0.02 | 1.00 ± 0.12 | 1.15 ± 0.10 | 1.36 ± 0.18 |
| 05540060 | isolated_kress | 0.75 ± 0.03 | 0.69 ± 0.13 | 0.05 ± 0.11 | 0.78 ± 0.11 | 0.88 ± 0.02 | 1.11 ± 0.17 | 0.95 ± 0.09 | 0.97 ± 0.19 |
| 05528500 | des_plaines | 0.75 ± 0.03 | 0.69 ± 0.05 | 0.06 ± 0.03 | 0.75 ± 0.07 | 0.85 ± 0.02 | 0.92 ± 0.13 | 0.86 ± 0.07 | 1.22 ± 0.10 |
| 05551200 | fox_river | 0.72 ± 0.02 | 0.64 ± 0.10 | 0.08 ± 0.11 | 0.76 ± 0.08 | 0.86 ± 0.01 | 1.14 ± 0.13 | 1.07 ± 0.08 | 1.14 ± 0.16 |
| 02334885 | atlanta | 0.63 ± 0.00 | 0.62 ± 0.07 | 0.01 ± 0.07 | 0.77 ± 0.04 | 0.82 ± 0.01 | 1.04 ± 0.10 | 1.10 ± 0.07 | 1.86 ± 0.17 |
| 05551700 | fox_river | 0.77 ± 0.02 | 0.58 ± 0.08 | 0.19 ± 0.08 | 0.74 ± 0.07 | 0.84 ± 0.02 | 1.17 ± 0.09 | 1.06 ± 0.06 | 0.83 ± 0.08 |
| 02146600 | charlotte | 0.59 ± 0.03 | 0.29 ± 0.18 | 0.29 ± 0.15 | 0.48 ± 0.13 | 0.68 ± 0.02 | 1.04 ± 0.17 | 1.37 ± 0.15 | 2.70 ± 0.33 |
| 02142900 | charlotte | 0.68 ± 0.02 | -0.17 ± 0.40 | 0.85 ± 0.39 | 0.25 ± 0.21 | 0.68 ± 0.03 | 1.43 ± 0.19 | 1.51 ± 0.14 | 3.37 ± 0.55 |

## Per catchment, Model B-shuffled: mean ± std over 5 seeds

| STAID | Cluster | NSE train | NSE test | NSE gap | KGE test | r | α | β | RMSE test |
|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.82 ± 0.01 | 0.83 ± 0.02 | -0.01 ± 0.01 | 0.82 ± 0.00 | 0.92 ± 0.01 | 0.93 ± 0.05 | 1.13 ± 0.02 | 0.83 ± 0.05 |
| 05528000 | des_plaines | 0.75 ± 0.05 | 0.79 ± 0.04 | -0.04 ± 0.01 | 0.83 ± 0.04 | 0.90 ± 0.02 | 0.94 ± 0.08 | 0.90 ± 0.05 | 0.65 ± 0.06 |
| 05539000 | isolated_hickory | 0.61 ± 0.02 | 0.77 ± 0.04 | -0.16 ± 0.04 | 0.71 ± 0.12 | 0.90 ± 0.01 | 0.77 ± 0.11 | 0.88 ± 0.09 | 1.30 ± 0.11 |
| 05540060 | isolated_kress | 0.75 ± 0.01 | 0.77 ± 0.02 | -0.02 ± 0.02 | 0.75 ± 0.09 | 0.89 ± 0.01 | 0.88 ± 0.10 | 0.82 ± 0.06 | 0.86 ± 0.05 |
| 04087240 | root_river | 0.74 ± 0.05 | 0.76 ± 0.03 | -0.02 ± 0.02 | 0.79 ± 0.05 | 0.88 ± 0.01 | 0.89 ± 0.10 | 1.06 ± 0.10 | 0.88 ± 0.06 |
| 03362500 | indiana | 0.79 ± 0.03 | 0.76 ± 0.03 | 0.03 ± 0.01 | 0.78 ± 0.05 | 0.88 ± 0.01 | 0.88 ± 0.11 | 1.07 ± 0.10 | 1.16 ± 0.08 |
| 03361850 | indiana | 0.72 ± 0.03 | 0.76 ± 0.03 | -0.03 ± 0.02 | 0.78 ± 0.06 | 0.88 ± 0.01 | 0.90 ± 0.13 | 1.07 ± 0.11 | 1.44 ± 0.09 |
| 05536255 | isolated_calumet | 0.67 ± 0.02 | 0.75 ± 0.02 | -0.07 ± 0.01 | 0.72 ± 0.04 | 0.87 ± 0.00 | 0.85 ± 0.12 | 1.14 ± 0.10 | 1.39 ± 0.05 |
| 05551200 | fox_river | 0.70 ± 0.02 | 0.75 ± 0.03 | -0.04 ± 0.02 | 0.78 ± 0.07 | 0.87 ± 0.01 | 0.88 ± 0.10 | 0.92 ± 0.07 | 0.96 ± 0.05 |
| 05529000 | des_plaines | 0.70 ± 0.04 | 0.74 ± 0.04 | -0.04 ± 0.02 | 0.81 ± 0.03 | 0.88 ± 0.01 | 0.96 ± 0.07 | 0.87 ± 0.04 | 0.73 ± 0.05 |
| 04087220 | root_river | 0.69 ± 0.02 | 0.74 ± 0.04 | -0.05 ± 0.03 | 0.79 ± 0.05 | 0.87 ± 0.01 | 0.91 ± 0.11 | 1.07 ± 0.09 | 1.26 ± 0.09 |
| 05551700 | fox_river | 0.76 ± 0.02 | 0.74 ± 0.04 | 0.02 ± 0.02 | 0.82 ± 0.06 | 0.87 ± 0.02 | 0.93 ± 0.08 | 0.94 ± 0.06 | 0.66 ± 0.04 |
| 05527800 | des_plaines | 0.72 ± 0.05 | 0.71 ± 0.05 | 0.00 ± 0.01 | 0.75 ± 0.05 | 0.86 ± 0.02 | 0.90 ± 0.11 | 1.11 ± 0.11 | 0.86 ± 0.07 |
| 03362000 | indiana | 0.74 ± 0.03 | 0.70 ± 0.03 | 0.04 ± 0.02 | 0.68 ± 0.12 | 0.85 ± 0.01 | 0.75 ± 0.11 | 0.89 ± 0.09 | 1.91 ± 0.09 |
| 05528500 | des_plaines | 0.75 ± 0.03 | 0.70 ± 0.02 | 0.05 ± 0.01 | 0.72 ± 0.09 | 0.85 ± 0.01 | 0.86 ± 0.11 | 0.83 ± 0.06 | 1.20 ± 0.05 |
| 02334885 | atlanta | 0.62 ± 0.01 | 0.69 ± 0.01 | -0.06 ± 0.02 | 0.64 ± 0.04 | 0.84 ± 0.00 | 0.69 ± 0.05 | 0.89 ± 0.02 | 1.69 ± 0.04 |
| 02146600 | charlotte | 0.58 ± 0.05 | 0.38 ± 0.12 | 0.20 ± 0.07 | 0.54 ± 0.07 | 0.69 ± 0.01 | 0.94 ± 0.14 | 1.30 ± 0.10 | 2.54 ± 0.24 |
| 02142900 | charlotte | 0.70 ± 0.02 | 0.34 ± 0.17 | 0.36 ± 0.14 | 0.59 ± 0.10 | 0.71 ± 0.01 | 1.06 ± 0.16 | 1.26 ± 0.07 | 2.54 ± 0.30 |

The Model A per-catchment table is in [../phase3/README.md](../phase3/README.md).

## Separately reported catchments (never pooled)

- **Evaluated as out-of-training catchments** with each seed's trained main-set model and its saved normalization
  statistics (`experiments/eval_separate.py`). Test period, mean ± std over 5 seeds.
- **B-shuffled is not evaluated here:** its permutation seeds are defined only for the main set.

| STAID | Case | Model | NSE | KGE | β | RMSE |
|---|---|---|---|---|---|---|
| 2146750 | McAlpine Cr below McMullen (gauge step change) | A | 0.28 ± 0.14 | 0.56 ± 0.05 | 1.15 ± 0.12 | 2.53 ± 0.24 |
| 2146750 | McAlpine Cr below McMullen (gauge step change) | B | 0.06 ± 0.27 | 0.46 ± 0.14 | 1.31 ± 0.14 | 2.88 ± 0.40 |
| 5427948 | Pheasant Branch (water balance cannot close) | A | 0.29 ± 0.11 | 0.04 ± 0.13 | 1.91 ± 0.12 | 1.37 ± 0.11 |
| 5427948 | Pheasant Branch (water balance cannot close) | B | 0.01 ± 0.47 | -0.17 ± 0.37 | 2.08 ± 0.32 | 1.59 ± 0.36 |
| 8061540 | Rowlett Cr (imported water) | A | 0.46 ± 0.05 | 0.26 ± 0.12 | 0.54 ± 0.08 | 3.65 ± 0.17 |
| 8061540 | Rowlett Cr (imported water) | B | 0.51 ± 0.07 | 0.32 ± 0.14 | 0.57 ± 0.10 | 3.47 ± 0.26 |

None of these numbers enters the main-set statistics. They are as poor as their exclusion reasons predict.

## Why B is worse: post-hoc diagnostics (explanatory, not pre-registered)

From `experiments/diagnose_b.py`. These describe the result; they change nothing in it.

**1. B over-predicts test-period volume.**

- Median test β: A 1.03, **B 1.10**, B-shuffled 1.00.
- Per catchment, B's NSE loss tracks its added volume bias: Spearman ρ(B − A NSE, B − A β) = −0.80, p < 0.001.
- By test year, the median volume ratio is higher for B than for A in all 19 test years. B's excess grows mildly
  later in the test period (Kendall τ 0.26, p = 0.13; A 0.04, B-shuffled 0.10), which suggests but doesn't prove
  growing drift.

**2. The test period is extrapolation for B.**

- In every catchment, test-period urban land use exceeds anything the LSTM saw in training (urban rises
  monotonically).
- B's loss is larger where urban change was larger: ρ = −0.42, p = 0.09, so suggestive but not significant.
- The largest losses are Long Cr (02142900, −0.58), Hickory Cr (05551700), Sardis (02146600) and Blackberry Cr
  (05551200).
- B learned to map land use to FC/K0 under training-period conditions. Pushed beyond that range, it shifts
  parameters toward more runoff than observed.

**3. What B-shuffled shows.**

- B-shuffled sees the same set of land-use values, but out of time order. In the test period it is fed values
  drawn from the whole 1980-2023 range, so it is also out-of-range in places.
- It learns to largely ignore the land-use inputs, because they're uncorrelated with the response. So it behaves
  like A.
- **B does use the temporal land-use signal, but its use of it doesn't generalize forward in time** on this
  training set (19 training years, 18 catchments).

These are explanations to be tested, not conclusions. Per the plan, nothing was tuned in response.

## Deviations from the plan

- **None in settings, data or seeds.**
- **Additions, all labelled post hoc above:**
  - the sensitivity without seed 222222;
  - the mechanism diagnostics.
- **The B-shuffled separate-case evaluation was not possible** (no permutation seeds outside the main set).
- **Seed 555555 runs:** all were launched under `caffeinate -dims` after the Model A hang; no hangs occurred.
