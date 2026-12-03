# Pre-registration DRAFT: Item 7, how FC and K0 in Model B relate to urban fraction

**Status: DRAFT, confirmatory test NOT approved, not locked, nothing trained.** Written 2026-12-02.
- **The approved exploratory pre-step** has been run on the existing models (see "Out of scope and limits").
- **Once approved,** this draft is committed and tagged before any training run.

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
  K0 with urban fraction** for the existing v2 models over WY1986-2004. Those results were seen before this test
  was approved:
  - B lowers FC and raises K0 with urban fraction in 18/18 catchments;
  - B-time raises K0 just as strongly;
  - the cross-catchment relations are in the hypothesized direction but not significant.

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

- **H1, direction and land-use specificity.** Across catchments, B's change in parameters from the fit period to the
  validation period tracks each catchment's change in urban fraction: K0 rises and FC falls more where urban
  fraction rose more. This relation is stronger in B than in B-shuffled and B-time.
- **H2, link to the error.** Across catchments, B's added volume bias relative to A in the validation period grows
  with how far validation-period land use lies outside the fit-period range.

## Metrics (per catchment *c*, means over seeds)

- **ΔU_c:** mean urban % over validation WYs minus mean over fit WYs.
- **ΔFC_c, ΔK0_c:** the same difference for each model's water-year mean FC and K0.
- **X_c, extrapolation:** max urban % in validation minus max urban % in fit (pp; ≥ 0 because urban is
  non-decreasing).
- **Δβ_c:** validation-period volume ratio (simulated/observed mean over measured days) of B minus that of A.

## Decision rule (fixed now)

All correlations are Spearman across the 18 main catchments. Bootstrap CIs use 10,000 resamples of catchments,
RNG seed 20261202.

**H1 supported** only if all of the following hold:

1. **For B:** ρ(ΔU, ΔK0) > 0 and ρ(ΔU, ΔFC) < 0, each with one-sided p < 0.05.
2. **For both parameters,** B's correlation exceeds each control's in the expected direction:
   - the 95% bootstrap CI of ρ_B − ρ_B-shuffled excludes 0;
   - the 95% bootstrap CI of ρ_B − ρ_B-time excludes 0.
3. **Magnitude:** the median over catchments of B's ΔK0_c/ΔU_c and ΔFC_c/ΔU_c have the expected signs
   (reported; this does not decide).

**H1 outcomes:**

| Outcome | Condition | Meaning |
|---|---|---|
| **Support** | 1 and 2 hold for both K0 and FC | B uses land use as intended |
| **Partial** | 1 and 2 hold for exactly one of K0 or FC | |
| **Not land-use specific** | 1 holds but 2 fails | the association is no stronger than a time index or shuffled land use gives |
| **No support** | 1 fails (no association, or the wrong sign) | |

**H2 supported** if ρ(X, Δβ) > 0 with one-sided p < 0.05, *and* ρ(ΔK0, Δβ) > 0 or ρ(ΔFC, Δβ) < 0 with one-sided
p < 0.05. Otherwise H2 has no support.

**Interpretation, fixed now:**

- **H1 supported and H2 supported:** B's failure is consistent with a correct-direction but over-steep land-use →
  FC/K0 map that extrapolates badly. This motivates item 9 (a constrained map).
- **H1 not supported:** B's land-use inputs are not driving FC/K0 as hypothesized. The explanation lies elsewhere,
  for example in the static parameters, routing or weather interactions, and item 9's premise weakens.
- **H1 supported but H2 not supported:** the parameter response exists but does not explain the error.
- **Two cautions:**
  - With 18 catchments, ρ has wide uncertainty (|ρ| ≈ 0.40 for p ≈ 0.05).
  - Urban change is confounded with other trends that differ between catchments (for example climate). These are
    associations, not causal estimates.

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
