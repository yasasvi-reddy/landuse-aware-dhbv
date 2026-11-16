# Phase 4+ analysis plan (pre-registered)

Written and committed 2026-11-15, **before any Model B or B-shuffled result exists**. It applies unchanged to every
later comparison (C, D, D-no-edges). Code that implements it: `experiments/compare_models.py`, committed together
with this plan.

## Data, models, fixed settings

- **Data:** the frozen `dataset-v1` (docs/phase3/DATA_FREEZE.md), with the hash check enforced by
  `experiments/train.py`.
- **Main set:** the 18 catchments with `main_comparison = 1`.
- **Split:** train WY1986-2004, test WY2005-2023, warm-up 1980-Sep 1985. Metrics are computed on measured days only
  (USGS-estimated days are masked).
- **Fixed settings for every model, with no exceptions:** hyperparameters, epochs (50), iterations-per-epoch rule,
  optimizer, loss, dynamic parameters (FC and K0 only), parameter bounds, seeds (111111, 222222, 333333, 444444,
  555555), and the evaluation procedure.
  - Each model differs from Model A **only in which input blocks the LSTM parameterization network receives**.
  - Any deviation is logged in this file under "Deviations" and flagged in the report.

| Model | LSTM inputs |
|---|---|
| A | static attributes (incl. the 2006 static land-use snapshot) + daily weather |
| B | A + the dynamic land-use block (`/landuse`, 6 category percentages) as time-varying LSTM input. Timing follows the frozen `dataset-v1` rule (Phase 2 design.md section 2): year-*y* land cover applies to every day of year *y* (forward-filled), with 1980-1984 backfilled with 1985 values |
| B-shuffled | B, but each catchment's annual land-use rows (all 44 years, 1980-2023) are permuted across years within that catchment, with a fixed permutation seed per catchment (`20261115 + catchment index in the main set`, recorded in each run's config). Same width, and normalization is computed the same way, on training years of the shuffled series |
| C | B + land-use lag block (Phase 2 design.md section 3) |
| D, D-no-edges | to be specified before they are run, under the same rules |

**Land-use timing ("1-year LULC lag rule").** This is read as the frozen land-use timing rule above, unchanged
from `dataset-v1`, with no additional shift. No time-shifted variant is run unless the user specifies one before
B results are seen; any such variant would be a separate, pre-registered model, not a re-analysis.

**B-shuffled implementation.** `models/data.py` (`SHUFFLED`, `_shuffle_years`) permutes the shuffle in memory; the
frozen files are not modified. Each run records the permutation in `config.json`
(`landuse_shuffle_permutations`). B-shuffled has the same 34 inputs as B (A has 28). The permuted years keep each
catchment's own land-use values, so only their temporal alignment with forcing and streamflow is destroyed.

**Normalization:** every model computes its own normalization statistics from training years only (and, for static
attributes, across the 18 catchments).

## Metrics

- **Primary metric:** the **median across the 18 catchments of test-period NSE**, where each catchment's NSE is the
  **mean over the 5 seeds**. Models are compared on this quantity: A vs B vs B-shuffled (later C, D, D-no-edges).
- **Secondary metrics:**
  - KGE and its components (r, α, β);
  - RMSE;
  - the train-test NSE gap;
  - per-catchment paired differences (5-seed mean NSE of model X minus model A, per catchment).

## Primary subset: catchments with the largest test-period urban change

- **Definition, fixed now:** catchments whose `pct_urban` (NLCD classes 22-24, ≥ 20% impervious) increased by
  **≥ 5.0 percentage points from 2004 to 2023** (the land use at the start of the test period vs its end).
- **11 of 18 catchments qualify** (urban change 2004 → 2023, pp):

  | STAID | Change | STAID | Change |
  |---|---|---|---|
  | 02334885 | 14.7 | 03362000 | 8.2 |
  | 02142900 | 12.9 | 05539000 | 7.3 |
  | 05551200 | 9.8 | 05540060 | 7.1 |
  | 05551700 | 8.7 | 05536255 | 5.9 |
  | 03361850 | 8.3 | 05527800 | 5.5 |
  | 02337000 | 5.1 | | |

- **The other 7:**

  | STAID | Change | STAID | Change |
  |---|---|---|---|
  | 05528000 | 4.7 | 02146600 | 3.9 |
  | 05529000 | 4.3 | 04087240 | 3.8 |
  | 03362500 | 4.3 | 04087220 | 3.2 |
  | 05528500 | 1.2 | | |

- **This threshold will not be adjusted after seeing results.**
- **Secondary year-level analysis** (also fixed now): within the 11 subset catchments, compute test-period NSE on
  the **"post-change years" only**. These are the test water years in which the catchment's `pct_urban` exceeds its
  2004 value by ≥ 3.0 pp, and they are the years where a static-land-use model should be most misspecified.
  Reported as the median across subset catchments of 5-seed mean NSE on those years, for each model.

## Statistical tests

All tests use per-catchment 5-seed means of test NSE.

1. **Wilcoxon signed-rank test** on the 18 paired per-catchment differences (X − A, and X − X-shuffled where
   defined). Two-sided, α = 0.05. Repeated on the 11-catchment subset.
2. **Bootstrap 95% CI** over catchments (10,000 resamples of catchments with replacement, fixed RNG seed 20261115)
   for:
   - the difference in the median of per-catchment NSE between the two models;
   - the median of the paired differences.
3. **Seed noise floor:** from the Model A multi-seed run, the between-seed std of the aggregate median test NSE is
   **0.016**. The minimum meaningful difference between two 5-seed models is
   **2 × 0.016 × √2 / √5 ≈ 0.021** in median test NSE (two standard errors of a difference of 5-seed means). Smaller
   differences are reported as indistinguishable from seed noise, whatever the test p-values.

## Win condition: B over A

**B beats A only if all of the following hold, on the 18-catchment main set:**

1. Primary metric: median test NSE(B) − median test NSE(A) **≥ 0.021** (the noise floor).
2. Wilcoxon signed-rank on per-catchment differences (B − A): **p < 0.05**, with a positive median difference.
3. The bootstrap 95% CI of the median paired difference (B − A) **excludes 0**.
4. **B beats B-shuffled** by the same criteria: median NSE difference ≥ 0.021, Wilcoxon p < 0.05 and a CI excluding
   0. Without this, a gain over A could come from extra input capacity rather than from land-use information.

**Outcomes:**

- **Meets 1-4 on the subset but not on all 18:** reported as "B helps where land use changed most". That is a
  weaker, secondary result, not a win.
- **Meets none or only some:** reported as no demonstrated improvement, with all numbers.
- **The same structure applies to C vs B** (and C vs a C-shuffled control, if run), and to D variants.

## Reporting commitments

- **All 18 catchments are reported for every model**, whether or not they favor the newer model: per-catchment
  5-seed mean ± std for NSE, KGE and its components, RMSE, and the train-test gap, in the same format as the Model A
  table.
- **Separately reported cases are never pooled** into the main-set statistics: Rowlett Cr 08061540, McAlpine Cr
  below McMullen 02146750, and Pheasant Branch 05427948. They get their own table, evaluated with the main-set
  models as out-of-training catchments where that is possible, labelled as such.
- **Abnormal training is flagged:** NaN batches, divergence (loss ≥ 2 after epoch 10), stalls, or one seed behaving
  differently (any seed's aggregate median test NSE more than 3 std from the other seeds' mean).
- **No tuning in response to results.** If B does not beat A, that is the result.

## Deviations

- **Model B / B-shuffled run (2026-11-16):** no deviations in settings, data or seeds.
  - Post-hoc analyses, labelled as such in docs/phase4/README.md: a sensitivity without the flagged seed B-222222,
    and mechanism diagnostics (experiments/diagnose_b.py).
  - The separate-case evaluation covers A and B only. B-shuffled permutation seeds are defined only for the main
    set.

## Addendum 1 (2026-11-16): land-use timing and dataset-v2

Added after the v1 Model B results were seen. The rest of the plan above is unchanged.

1. **Lag definition (user, final):** every day in calendar year *c* uses Annual NLCD year *c* − 1, for the land-use
   block and for the lag features.
   - There is no water-year logic and no mid-year switch.
   - Lag features are computed from the lagged series: 3-year change = NLCD(*c* − 1) − NLCD(*c* − 4), and the time
     since major transition is counted on the lagged series.
   - Days before the first available lagged year use the NLCD 1985 backfill. As a result, the first months of
     WY1986 training (Oct-Dec 1985) are mildly optimistic.
   - The static 2006 snapshot for Model A is unchanged.
2. **This plan's "1-year LULC lag rule" means the definition above.** `dataset-v1` did not implement it: it used
   NLCD(*c*) ([lag_audit.md](lag_audit.md)). The table row for Model B above described the v1 timing and is
   superseded by item 1.
3. **Model B on `dataset-v2` is the pre-registered model, implemented as intended.** B-shuffled on `dataset-v2` is
   its control, and permutes the lagged calendar-year rows with the same per-catchment seeds.
4. **Win conditions, metrics, tests, the noise floor (0.021), the urban-change subset (≥ 5.0 pp, 2004 → 2023, the same
   11 catchments) and the post-change-years definition are unchanged.** The subset and post-change years stay
   defined from the unlagged annual NLCD table.
5. **Disclosure:** the v1 B and B-shuffled results (B worse than A and B-shuffled; B over-predicting test volume)
   were seen before the v2 runs. They are labelled superseded, not deleted. No setting, input or criterion was
   changed in response to them.
6. **Model A** uses only blocks that are array-identical between v1 and v2. Its 5-seed results carry over to v2 if
   the rerun of one seed on v2 reproduces the v1 outputs exactly
   ([dataset-v2/model_A_v2_check.md](dataset-v2/model_A_v2_check.md)).
