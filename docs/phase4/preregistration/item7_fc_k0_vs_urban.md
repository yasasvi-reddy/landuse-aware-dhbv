# Pre-registration: Item 7, how FC and K0 in Model B relate to urban fraction

**Status: PRE-REGISTERED.** Approved by the user 2026-12-03 and locked by tag `prereg-item7-v1`. Nothing has been
trained for this test at lock time.
- Written 2026-12-02; amended 2026-12-03 (primary H1 redesigned; see the disclosure).
- The approved exploratory pre-step was run before the lock (see "What has already been seen").
- The analysis code (`experiments/prereg_item7_analysis.py`) was committed before the lock.

## Why

- **B does not beat A** on `dataset-v2` (`docs/phase4/README_v2.md` §3; `docs/STATUS.md`).
- **Exploratory test-period diagnostics** (`README_v2.md` §9) found that B's per-year volume ratio *rises* with
  urban fraction (median ρ +0.23), while A's falls (−0.15).
- **That suggests a mechanism:** B maps urbanization onto FC and K0 in the physically expected direction (lower soil
  storage FC, faster upper-zone recession K0, so more and faster runoff), but too strongly. It then over-predicts
  when land use moves beyond the training range.
- **This test checks that mechanism directly on the parameters,** without using the test period.

## What has already been seen (disclosure)

- **Test-period exploratory diagnostics of A, B, B-shuffled and B-time** on v1 and v2
  (`followup_plan.md`, "Disclosure"; `README_v2.md` §9).
- **`parameter_check.csv` in every run folder** (written by `experiments/report.py`) holds, per catchment, each FC
  and K0 mean and time-SD over WY1986-2023, including the test period, plus a bound-pinning flag.
  - These were generated but never related to urban fraction.
  - They are not used here.
- **The exploratory, in-sample pre-step (2026-12-03, `docs/phase4/exploratory/`) has plotted and correlated FC and
  K0 with urban fraction** for the existing v2 models over WY1986-2004 (5 seeds, trained on all of WY1986-2004).
  Those results were seen before this test was approved:
  - **Within catchments (Theil-Sen, median per 10 pp urban):**

    | | B | B-shuffled | B-time |
    |---|---|---|---|
    | FC | −21 mm, 18/18 negative | +1.5 mm | +23 mm |
    | K0 | +0.006, 18/18 positive | +0.000 | +0.024, steeper than B |

  - **Across catchments:** FC ρ −0.34, K0 ρ +0.38, both in the hypothesized direction but not significant.
- **Redesign after the pre-step was seen (2026-12-03).** The primary H1 test was changed from the cross-catchment
  Spearman correlation to the within-catchment paired slope comparison below.
  - **Reason:** statistical power. With n = 18, a cross-catchment correlation cannot detect |ρ| below about 0.40 at
    one-sided α = 0.05. The redesign was not made because of the direction of any result.
  - **The cross-catchment analysis is kept as a secondary result.**
  - **Readers should know the in-sample within-catchment slopes above were visible when the redesign was made.**

## Data and runs (protocol of `docs/phase4/followup_plan.md`)

- **Data:** frozen `dataset-v2` only (hash check enforced).
- **Periods:** fit WY1986-1998 (1985-10-01 .. 1998-09-30); validation WY1999-2004 (1998-10-01 .. 2004-09-30);
  warm-up as before. **The test period WY2005-2023 is not touched.**
- **Models retrained on the fit period,** settings otherwise identical to the existing runs (architecture,
  hyperparameters, 50 epochs, FC/K0 dynamic, bounds FC [50, 1000] and K0 [0.05, 0.9]):
  - **A:** static land use; the parameters vary only through weather.
  - **B:** the model under diagnosis.
  - **B-shuffled:** the same land-use values in permuted years, as a land-use-without-timing control.
  - **B-time:** a calendar-year ramp in place of land use, as a time-index control.
- **Seeds (decided 2026-12-02):** 10 for every model, the same 10 for all four:
  111111, 222222, 333333, 444444, 555555, 666666, 777777, 888888, 999999, 101010.
- **Iterations:** hydroDL's rule gives 9 iterations per epoch for the fit period. This follows from the rule; it is
  not a setting change.
- **Parameter extraction:** daily FC and K0 for every seed from `dhbv.descaled_parameters`, run the same way as
  evaluation (one water year at a time, with a 365-day warm-up). They are averaged over the 16 HBV components, then
  over each water year (WY1986-2004), then over seeds.
- **Urban fraction:** `pct_urban` as fed to B (`/landuse`, NLCD(*c* − 1)), averaged over each water year.

## Hypotheses

- **H1, primary, within catchment.** Within each catchment, B's FC falls and K0 rises with urban fraction more
  steeply than in each control: B-shuffled (land use without timing) and B-time (time index without land use).
- **H1-cross, secondary.** Across catchments, B's change in parameters from the fit period to the validation period
  tracks each catchment's change in urban fraction, more strongly than in the controls.
- **H2, secondary, link to the error.** Across catchments, B's added volume bias relative to A in the validation
  period grows with how far validation-period land use lies outside the fit-period range.

## Metrics (per catchment *c*; parameters are 10-seed means of water-year means)

**Primary:**

- **b_m,c(P):** for each model m ∈ {B, B-shuffled, B-time} and parameter P ∈ {FC, K0}, the OLS slope of water-year
  mean P on water-year mean urban % over the 19 water years WY1986-2004 (the fit and validation years).
  - Units: mm per pp for FC; 1/d per pp for K0.
  - Urban % is the value fed to B (`/landuse`, NLCD(*c* − 1)) for all three models, so the slopes are comparable.
- **d_c(P, k) = b_B,c(P) − b_k,c(P):** the paired difference against control k ∈ {B-shuffled, B-time}.

**Secondary:**

- **ΔU_c:** mean urban % over validation WYs minus mean over fit WYs.
- **ΔFC_c, ΔK0_c:** the same difference for each model's water-year mean FC and K0.
- **X_c, extrapolation:** max urban % in validation minus max urban % in fit (pp).
- **Δβ_c:** B's validation-period volume ratio (simulated/observed mean over measured days) minus A's.

## Decision rule (fixed now)

**Primary test.** For each parameter P ∈ {FC, K0} and each control k ∈ {B-shuffled, B-time}, 4 tests in all, each
across the 18 main catchments. The test **passes** only if both hold:

1. **one-sided Wilcoxon signed-rank on d_c(P, k), p < 0.05,** with alternative median d < 0 for FC and > 0 for K0
   (`scipy.stats.wilcoxon`, default zero handling; p = 1 if all d_c are 0);
2. **the bootstrap 95% CI of the median of d_c(P, k) lies entirely on the expected side of 0** (below 0 for FC,
   above 0 for K0).

**Bootstrap details:** percentile CIs, 10,000 resamples of the 18 catchments with replacement. One generator,
`numpy.random.default_rng(20261202)`, is used in this fixed order:

1. the primary tests: FC vs B-shuffled, FC vs B-time, K0 vs B-shuffled, K0 vs B-time;
2. B's own direction: FC, then K0;
3. H1-cross: ρ_B − ρ_B-shuffled, then ρ_B − ρ_B-time, for FC, then for K0.

**Multiplicity:**

- **No multiplicity correction is applied.** Instead, the outcome categories below require the tests to pass
  jointly.
- **"Partial" is a union over FC and K0,** so its nominal false-positive rate is up to about 0.10. This is reported
  with the result.

**B's own direction (used only to tell "Not land-use specific" from "No support").** One-sided Wilcoxon of b_B,c(P)
against 0 in the expected direction, p < 0.05, *and* a bootstrap 95% CI of the median b_B,c(P) entirely on the
expected side of 0.

**H1 outcomes, defined on the primary test, applied in this order:**

| Outcome | Condition | Meaning |
|---|---|---|
| **Support** | for both FC and K0, the test passes against both controls | B's land-use inputs move FC/K0 in the expected direction beyond what timing alone or shuffled land use gives |
| **Partial** | the test passes against both controls for exactly one of FC or K0 | |
| **Not land-use specific** | no parameter passes against both controls, but B's own slopes are in the expected direction for at least one parameter | |
| **No support** | none of the above | |

**Secondary, reported, not decisive:**

- **H1-cross:** Spearman ρ(ΔU, ΔK0) > 0 and ρ(ΔU, ΔFC) < 0 for B (one-sided p < 0.05), plus 95% bootstrap CIs of
  ρ_B − ρ_control, for each control.
- **H2:** ρ(X, Δβ) > 0 with one-sided p < 0.05, *and* ρ(ΔK0, Δβ) > 0 or ρ(ΔFC, Δβ) < 0 with one-sided p < 0.05.

**Interpretation, fixed now:**

- **Support:** consistent with B mapping land use onto FC/K0 in the physically expected direction. With H2, this is
  consistent with a correct-direction but over-steep map that extrapolates badly.
- **Partial:** support for one parameter only, at the union false-positive rate stated above.
- **For every parameter or control for which the test does not pass** (the failing part of Partial, and all of Not
  land-use specific and No support): **failing this test means only that the design could not show the effect.**
  It is not evidence that the effect is absent. The CIs show which effect sizes remain compatible.
- **Two cautions:**
  - Within every catchment, urban fraction rises steadily over time, so a slope on urban % is also a slope on time.
    B-time and B-shuffled are the controls that separate land use from time.
  - The models are fitted on WY1986-1998, so the WY1999-2004 part of each slope is out of sample. Climate and other
    trends that differ between catchments remain possible confounders. These are associations, not causal
    estimates.

## Analysis code (committed before any training)

- **Script:** `experiments/prereg_item7_analysis.py`; tests in `tests/test_prereg_analysis.py` (synthetic data only).
- **Run folders:** `experiments/runs/model_<A|B|Bs|Bt>_fit_seed<seed>` (`--protocol validation`).

## Reporting (decision 2026-12-02, applies to every result of this registration)

- **Every comparison is reported as an effect size with its bootstrap 95% CI** (10,000 resamples of catchments),
  whatever the pass/fail outcome.
- **Failing to pass the decision rule is not evidence of no effect.** It means only that this design could not show
  an effect of the pre-registered size. The CI shows which effect sizes remain compatible with the data.

## Out of scope and limits

- No test-period data, no tuning, and no change to inputs, architecture or bounds.
- Reported for all 18 catchments. The separately reported cases are not included.
- **Exploratory pre-step (approved 2026-12-02, exploratory and in-sample, not confirmatory).** The same extraction
  was run on the *existing* v2 models over WY1986-2004 (`docs/phase4/exploratory/`).
  - **Its results were seen before this registration is locked.** Any reader must take that into account.
  - It cannot confirm or refute H1 or H2.

## Cost (from `docs/phase4/seed_count/README.md` §5)

A, B, B-shuffled and B-time × 10 seeds = 40 fit-period runs, about 15 min elapsed each, two at a time:
**about 10 h**. Extraction and analysis take minutes.
