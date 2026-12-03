# Seed-count analysis (existing results only, no training)

2026-12-02, `experiments/seed_count_analysis.py`, outputs in this folder.

- **Inputs:** per-seed, per-catchment test NSE (`experiments/runs/<run>/metrics.csv`) for A (`model_A_seed*`,
  valid for v2), and for B, B-shuffled and B-time on `dataset-v2` (`model_*_v2_seed*`), 5 seeds each.
- **Cost:** from each run's `train_log.csv` and file times.
- **No model was trained and no data regenerated.**

## 1. Seed-to-seed spread

Per-catchment SD across the 5 seeds of test NSE (`seed_sd_per_catchment.csv`):

| | A | B | B-shuffled | B-time | B − A, seeds paired by index | SE of B − A from 5-seed means |
|---|---|---|---|---|---|---|
| median over 18 catchments | 0.023 | 0.036 | 0.026 | 0.027 | 0.037 | 0.022 |
| max (catchment) | 0.131 | 0.168 | 0.071 | 0.131 | 0.210 | 0.095 |

Between-seed SD of the aggregate median (median over catchments, per seed): A 0.016, B 0.021, B-shuffled 0.020,
B-time 0.027.

## 2. Uncertainty of the median paired difference (B − A) vs number of seeds

`median_paired_diff_seed_sd_vs_n.csv`.

| Seeds per model | Seed component SD, resampling the 5 seeds | Seed component SD, parametric |
|---|---|---|
| 5 | 0.0071 | 0.0074 |
| 10 | 0.0058 | 0.0062 |
| 20 | 0.0049 | 0.0051 |

- **The catchment-sampling component does not shrink with seeds.** The bootstrap over the 18 catchments of the
  5-seed means gives SD 0.0119 and 95% CI [−0.039, +0.004], the same CI as the pre-registered result.
- **The seed component is the smaller part, and it shrinks slowly.** Going from 5 to 20 seeds removes about a third
  of it, not half. With few distinct catchments near the median, the median keeps switching between neighbouring
  catchments.
- **Caveat:** resampling 5 existing seeds understates spread for n > 5, because only 5 distinct values exist per
  catchment. The parametric version avoids that by assuming normal seed noise with the observed SD.

## 3. Can 5 seeds distinguish a true difference of 0.021?

This is simulated power of the pre-registered win rule (`analysis_plan.md` criteria 1-3; `power_B_over_A.csv`).
Seed noise is drawn per catchment from the observed SDs. Two scenarios for the true per-catchment differences:

- **observed heterogeneity:** the observed spread of B − A across catchments (strongly left-skewed: Long Cr −0.39),
  shifted so its median equals the true effect;
- **uniform effect:** every catchment gains the same amount. This is the best case.

| True median difference | Scenario | 5 seeds | 10 | 15 | 20 |
|---|---|---|---|---|---|
| 0.021 | uniform | 0.36 | 0.48 | 0.46 | 0.49 |
| 0.021 | observed heterogeneity | 0.03 | 0.01 | 0.00 | 0.00 |
| 0.030 | uniform | 0.74 | 0.85 | 0.91 | 0.92 |
| 0.030 | observed heterogeneity | 0.17 | 0.17 | 0.17 | 0.14 |
| 0.040 | uniform | 0.96 | 0.99 | 1.00 | 1.00 |
| 0.040 | observed heterogeneity | 0.47 | 0.66 | 0.72 | 0.77 |

Values are P(all three criteria met); 400 simulations per cell, so ±0.02-0.025.

**Answer:**

- **5 seeds cannot reliably detect a true difference of exactly 0.021, and no seed count can.**
  - Criterion 1 requires the observed difference to be ≥ 0.021, so a true effect sitting exactly on the margin passes
    about half the time at best (uniform effect: 0.36-0.49).
  - The margin is a minimum meaningful difference. A model needs a true effect clearly above it to pass reliably.
- **With a uniform effect,** 80% power needs about 10 seeds at 0.030 and 5 at 0.040.
- **With the observed heterogeneity, more seeds barely help.**
  - The Wilcoxon criterion is limited by the between-catchment spread (one large loss and many small ones), not by
    seed noise. At 0.021 it even gets harder with more seeds, because seed noise no longer masks the skew.
  - 80% power is not reached by 20 seeds, even at 0.040.
- **So the binding constraint is 18 heterogeneous catchments, not 5 seeds.**

## 4. B-time seed 333333 (flagged in README_v2 §5)

| | With 333333 (pre-registered, 5 seeds) | Without (post hoc, 4 seeds) |
|---|---|---|
| B-time primary median NSE | 0.726 | 0.742 |
| B-time per-catchment seed SD (median) | 0.027 | 0.024 |
| B-time between-seed SD of aggregate median | 0.027 | 0.012 |
| B − B-time: Δ median | +0.005 | −0.011 |
| B − B-time: median paired Δ | −0.005 | −0.016 |
| B − B-time: Wilcoxon p | 0.44 | 0.039 |
| B − B-time: bootstrap 95% CI (median paired Δ) | [−0.040, +0.012]* | [−0.055, +0.008] |
| B-time − A: median paired Δ | +0.002 | +0.011 |

\* This CI comes from a separate bootstrap draw. The canonical pre-registered CI is [−0.036, +0.013]
(`comparison_v2/comparison.json`).

- **Without the outlier,** B-time looks slightly better than B: Wilcoxon p < 0.05, but the CI includes 0 and the
  Δ of medians is −0.011, below the margin.
- **The pre-registered outcome would still be "(d) inconclusive"** (outcome (c) needs Δ ≥ 0.021), and the
  interpretation gate (B differs from A) is still not met.

## 5. Cost (M1, CPU only, from the logs; `run_cost_from_logs.csv`)

| | Median per run |
|---|---|
| Training time (sum of epoch seconds), two runs in parallel | A 41 min, B / B-shuffled 48 min, B-time 44 min |
| Wall-clock per run, two in parallel | 46 min (range 28-85 min; the long ones are memory-pressure slowdowns) |
| Throughput | about 2.6 runs per hour, about 23 min of elapsed time per run |

- **These 20 runs took about 8.7 h of elapsed time** (17.3 run-hours, two at a time).
- **Fit-period runs (WY1986-1998) are cheaper.** By hydroDL's rule they need 9 iterations per epoch instead of 14
  (4,748 instead of 6,940 training days), so about 15 min of elapsed time per run.
- **Memory caps parallelism at 2:** 8 GB RAM, about 1.4 GB per run, and swap pressure was observed.

## 6. Options

| Option | What | Cost per question (new model + control + A), fit/validation protocol | Gain |
|---|---|---|---|
| **1. Keep 5 seeds** | no change | 15 fit-period runs, about 4 h | none; power as in §3 |
| **2. 10 seeds** | 10 seeds for A, the candidate and its control | 30 fit-period runs, about 7.5 h; if the candidate goes to test, +15 full-period runs (10 candidate + 5 extra A), about 6 h | seed component 0.0074 → 0.0062; uniform-effect power at 0.030: 0.74 → 0.85 |
| **3. 20 seeds** | 20 seeds for all three | 60 fit-period runs, about 15 h; +35 full-period runs, about 13.5 h | seed component → 0.0051; uniform-effect power at 0.030 → 0.92; heterogeneous case barely improves |

**Recommendation: Option 2 (10 seeds).** It roughly doubles cost for a moderate gain, and beyond 10 the returns
are small because catchment heterogeneity dominates.

**Two implications to decide alongside it:**

1. **Should the margin stay at 0.021?** It was derived as 2 × 0.016 × √2/√5 from 5-seed noise on the test period. It
   should stay as a fixed minimum meaningful difference rather than shrink with more seeds. Otherwise "meaningful"
   would change with compute.
2. **Should criterion 1 be read as "true effect ≥ margin"?** If you want a 0.021 effect to pass reliably, the
   decision rule itself would have to change (for example, a CI lower bound > 0 plus a point estimate ≥ 0.021).
   That is a pre-registration change and needs your explicit decision.
