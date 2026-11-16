# Phase 4 follow-up plan (pre-registered, dataset-v2)

**Written and committed 2026-11-16, before any Model B, B-shuffled or B-time run on `dataset-v2` exists.**
- **Unchanged:** [analysis_plan.md](analysis_plan.md) and its Addendum 1 still govern. This plan adds the B-time
  control, the exploratory diagnostics and the validation protocol.
- **Code committed with this plan:**
  - `models/data.py` (`TIME_RAMP`);
  - `experiments/train.py` (`--model Bt`);
  - `experiments/compare_models.py` (`--runs`, the B-vs-B-time pair, the equivalence flag);
  - `experiments/diagnose_v2.py`;
  - `experiments/eval_separate.py` (`--runs`).
- **No new architecture, input set or hyperparameter change.** The three runs below are the only training in this
  step.

## Precondition

The Model A rerun on `dataset-v2` (seed 111111) must reproduce the v1 outputs exactly
([dataset-v2/model_A_v2_check.md](dataset-v2/model_A_v2_check.md)). If it does not, nothing below is run.

## Runs (dataset-v2, hash check enforced)

Identical settings to Model A and the v1 B runs: architecture, hidden 256, dropout 0.5, nmul 16, warm-up 365,
rho 365, batch 100, 50 epochs, Adadelta, loss, FC/K0 dynamic parameters, bounds, and seeds 111111, 222222, 333333,
444444, 555555. Run folders: `experiments/runs/model_<X>_v2_seed<seed>`.

| Run | LSTM inputs | Width |
|---|---|---|
| **B** (`--model B`) | static + weather + `/landuse` (6 categories, NLCD(*c* − 1) rule) | 34 |
| **B-shuffled** (`--model Bs`) | as B, but each catchment's 44 calendar-year rows of the (lagged) land-use block are permuted across years, with the same per-catchment seeds as v1 (`20261115 + index in the main set`, recorded in each config) | 34 |
| **B-time** (`--model Bt`) | as B, but each of the six land-use inputs is replaced by the same catchment-independent calendar-year ramp: on every day of calendar year *c*, max(*c* − 1, 1985), the year of the NLCD layer feeding the land-use block that day | 34 |

- **B-time's ramp is z-scored with training-period statistics,** like every dynamic input (mean 1993.76, std 5.47).
- **Training sees ramp values 1985-2003; the test period sees 2004-2022.** So B-time extrapolates in time exactly as
  B's land use does.
- **Static and weather inputs are bit-identical** across B, B-shuffled and B-time.
- **Model A:** its five v1 seeds are reused for `dataset-v2` if the precondition holds. Its inputs are
  array-identical between versions.

## Confirmatory comparisons

All use per-catchment 5-seed mean test NSE (WY2005-2023, measured days), on the 18-catchment main set.

1. **B vs A and B vs B-shuffled:** exactly the win condition of `analysis_plan.md` (criteria 1-4, noise floor 0.021,
   Wilcoxon p < 0.05, bootstrap CI over catchments). Unchanged.
2. **B vs B-time (new).**
   - **Hypothesis:** if B uses its land-use inputs only as a time index, B-time is statistically indistinguishable
     from B.
   - **Δ** is the per-catchment difference B − B-time. Decision rule, fixed now:

   | Outcome | Criterion (all must hold) |
   |---|---|
   | **(a) B carries land-use information beyond a time index** | median NSE(B) − median NSE(B-time) ≥ +0.021; Wilcoxon on Δ p < 0.05 with a positive median; bootstrap 95% CI of the median Δ excludes 0 |
   | **(b) Indistinguishable: consistent with time-index use** | \|median NSE(B) − median NSE(B-time)\| < 0.021, **and** the bootstrap 95% CI of the median Δ lies entirely within (−0.021, +0.021). This is an equivalence criterion; a non-significant Wilcoxon alone is not evidence of equivalence |
   | **(c) B-time beats B** | (a) with the sign reversed |
   | **(d) Inconclusive** | none of the above |

   - **Interpretation gate:** the time-index reading of (b) is drawn only if B differs from A, meaning
     \|median NSE(B) − median NSE(A)\| ≥ 0.021, Wilcoxon p < 0.05 and a CI excluding 0, in either direction. If B is
     indistinguishable from A, outcome (b) is reported but called uninformative about mechanism, since all three
     would then be equivalent.
   - **B-time vs A** is reported with the same criteria.
3. **Urban-change subset** (the same 11 catchments): all comparisons are repeated as secondary results.

Abnormal-run rules are as in `analysis_plan.md`: NaN batches, divergence, stalls, and any seed more than 3 std from
the others. Flagged runs are reported, not dropped. A sensitivity analysis without a flagged seed may be shown,
labelled post hoc.

## Exploratory diagnostics (not confirmatory)

These come from `experiments/diagnose_v2.py`, run on the saved simulations with no new training. They describe;
they decide nothing.

- **Flow-regime signatures, test period:**
  - FHV: % bias of the high-flow segment, flow-duration exceedance < 0.02;
  - FLV: % bias of the low-flow segment, 0.7-1.0, in log space, floored at 0.001 mm/d (both Yilmaz et al. 2008);
  - Richards-Baker flashiness of observed vs simulated flow.
  - All for A, B, B-shuffled and B-time, per catchment, as 5-seed means.
- **Volume bias against urban fraction:** per-water-year volume ratio (simulated/observed), WY1986-2023, plotted
  against observed urban fraction per catchment. Observed urban fraction is the unlagged NLCD of the water year's
  calendar year. Also a per-catchment Spearman correlation.
- **v1 vs v2 B:** per-catchment test NSE, descriptive only.
- **Separately reported catchments:** A, B and B-time are evaluated as out-of-training catchments.
  B-shuffled can't be, because its seeds are defined only for the main set. These are never pooled.

## Validation protocol for all future variant selection

- **Fitting period:** WY1986-1998 (1985-10-01 .. 1998-09-30), with the same warm-up before it.
- **Validation period:** WY1999-2004 (1998-10-01 .. 2004-09-30). It is evaluated one water year at a time with a
  365-day warm-up, like the test period.
- **Selection:**
  - Any choice among candidate variants (input sets, lag representations, architecture or training settings, if
    ever allowed) is made on median validation NSE across the 18, 5-seed means.
  - The choice is fixed in a committed note before any test-period evaluation.
- **Test period (WY2005-2023):** touched only for the single pre-chosen final candidate of each question.
  - That candidate is retrained on the full training period (WY1986-2004) with the same five seeds, then evaluated
    on the test period once.
- **Scope:** the runs in this plan (B, B-shuffled, B-time) are fixed, pre-registered comparisons, not a selection
  among variants. So they are evaluated on the test period directly, as registered.

## Disclosure: the test period has already been used

The test period WY2005-2023 was already used, on `dataset-v1`, to diagnose Models A and B:

1. **Model A run1** (20 catchments, one seed): per-catchment test metrics. Test-period over-prediction at the
   Charlotte catchments triggered the Charlotte investigation. That investigation led to excluding McAlpine Cr
   below McMullen (02146750) on a gauge step change, and to the uniform step-change screen and the water-balance
   diagnostic. Those two screens use observed data only, but they were prompted by the test-period result.
2. **Model A, 5 seeds:**
   - per-catchment test metrics;
   - the noise floor (0.016 between-seed std of median test NSE, giving the 0.021 threshold) is computed from the
     test period;
   - the per-catchment reading of Charlotte as weak.
3. **Model B and B-shuffled on v1 (superseded):**
   - the pre-registered test comparison;
   - post-hoc test-period diagnostics: volume ratio β, per-test-year volume ratio and trend, correlation of
     the NSE loss with urban change and with land-use extrapolation, and the per-catchment inspection of seed
     222222;
   - the separate-case test evaluation.
4. **Not test-period uses:** the lag audit and the v1/v2 block-equality checks are data-only. The outline,
   drainage-area and water-balance (training period) checks used no model output.

Every later result should be read knowing that the analysts have seen test-period behaviour of A and of v1 B.
