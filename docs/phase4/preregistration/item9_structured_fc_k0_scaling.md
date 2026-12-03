# Pre-registration DRAFT: Item 9, structured FC/K0 scaling by land use (Model S) with a shuffled control

**Status: DRAFT, not approved, no code written, nothing run.** Written 2026-12-02. Once approved, the model code is
written, reviewed and committed together with this file before any run.

## Idea

- **In B, land use enters the LSTM as six free inputs,** so the map from land use to FC/K0 is unconstrained. That map
  extrapolates poorly when land use moves past the training range (`README_v2.md` §9; item 7).
- **Model S lets land use act on FC and K0 only through a few global, monotone, bounded terms.** The LSTM cannot use
  land use as a time index, and extrapolation stays smooth and bounded.

## Model S (definition)

- **Base:** Model A exactly. Same LSTM inputs (static + weather; no land-use block in the LSTM), architecture,
  hyperparameters, 50 epochs, Adadelta, loss, and dynamic parameters FC and K0 with bounds FC [50, 1000] and
  K0 [0.05, 0.9].
- **Land-use covariates,** daily from `/landuse` of `dataset-v2` (NLCD(*c* − 1)), as fractions:
  - u_t = `pct_urban`/100;
  - o_t = `pct_developed_open`/100;
  - reference values u_ref,c and o_ref,c = each catchment's mean over the **fit period** (training-period statistics
    only; no test-year information).
- **Scaling:** hydrodl2 maps the LSTM output z to a parameter through a sigmoid and then a linear rescale into the
  bounds. For FC and K0 only, and for all 16 HBV components alike:

  z′_P,t = z_P,t + β_P,u · (u_t − u_ref,c) + β_P,o · (o_t − o_ref,c), for P ∈ {FC, K0}

  P_t = lo_P + (hi_P − lo_P) · sigmoid(z′_P,t)

- **Learned terms:** 4 scalars (β_FC,u, β_FC,o, β_K0,u, β_K0,o), shared across catchments and components, initialized
  at 0, unconstrained in sign, and trained jointly with the LSTM by the same optimizer.
  - At β = 0, S is exactly A.
  - Bounds are respected by construction.
- **Unchanged:** all other HBV parameters stay as in A (static, from the last LSTM step).
- **Implementation (to be written after approval):** a thin wrapper that adds the shift to the LSTM output channels
  of FC and K0 before hydrodl2's sigmoid.
  - **Acceptance test before any real run:** with the β frozen at 0, S must reproduce A bit for bit (same seed, same
    data). Frozen β add no randomness and no optimizer interaction.

## Control: S-shuffled

- **Same as S,** but each catchment's annual land-use rows are permuted across calendar years, exactly as for
  B-shuffled (`models/data.py` `_shuffle_years`, seeds 20261115 + catchment index).
- **u_ref and o_ref** are recomputed on the shuffled series over the fit period.
- **Purpose:** a gain that is only extra flexibility (4 more parameters) shows up in S-shuffled too.

## Protocol (`docs/phase4/followup_plan.md`)

- **Data:** frozen `dataset-v2`.
- **Selection stage (no test data):** fit WY1986-1998, validate WY1999-2004.
  - Runs: A, S and S-shuffled, retrained on the fit period with *n* seeds each.
  - 9 iterations per epoch follow from hydroDL's rule for the shorter period.
- **Final stage, only if S passes the selection stage:**
  - S is the single pre-chosen final candidate.
  - It is retrained on WY1986-2004 with the same *n* seeds and evaluated **once** on the test period WY2005-2023
    against Model A on WY1986-2004 with *n* seeds. If n > 5, A needs n − 5 extra seeds there.
  - If S does not pass, the test period is not touched for S.

## Primary metric, comparisons and margin

- **Primary metric:** the median over the 18 main catchments of each catchment's *n*-seed mean NSE. On the
  validation period at the selection stage; on the test period at the final stage.
- **Comparisons:** S vs A and S vs S-shuffled, with criteria 1-4 of `analysis_plan.md` applied to S in place of B:
  1. Δ median NSE ≥ margin;
  2. Wilcoxon signed-rank on per-catchment differences, p < 0.05, positive;
  3. bootstrap 95% CI of the median paired difference excludes 0;
  4. S also beats S-shuffled by criteria 1-3.
- **Margin:** δ = 0.021 NSE, the pre-registered minimum meaningful difference, kept fixed. A validation-period
  seed-noise floor is computed from the fit-period A runs *before S results are viewed*: σ_A,val = between-seed SD of
  A's validation median, giving 2·σ_A,val·√2/√n.
  - **Proposed rule (needs your decision):** margin = max(0.021, that floor).
  - Validation covers only 6 water years, so its noise may exceed the test period's.
- **Seeds:** *n* = 10, recommended in `docs/phase4/seed_count/README.md` (pending your decision).
  - With 18 heterogeneous catchments, the simulated power to pass is high only for true gains clearly above 0.021.
    It is about 0.85 at 0.030 if the gain is uniform across catchments, and much lower if it is as uneven as B's
    observed differences.
- **Secondary (reported, not decisive):**
  - the learned β with signs (expected β_FC,u < 0, β_K0,u > 0);
  - KGE and its components, FHV, FLV and flashiness;
  - per-catchment paired differences for all 18;
  - the urban-change subset.

## Outcomes (fixed now)

| Outcome | Condition |
|---|---|
| **Selected** | S beats A and S-shuffled on validation by criteria 1-4. The final stage follows |
| **Not selected** | anything else. Reported with all numbers; no tuning, no test evaluation of S |
| **Final win** | S beats A on the test period by criteria 1-3. A test-period S-shuffled is not run, because the control decision was made at selection |

## Cost (from `docs/phase4/seed_count/README.md` §5)

- **Selection stage:** 3 models × n seeds of fit-period runs, about 15 min elapsed each, two at a time.

| Seeds | Runs | Elapsed time |
|---|---|---|
| n = 5 | 15 | ~4 h |
| n = 10 | 30 | ~7.5 h |

- **Final stage, only if selected:** n S runs plus (n − 5) extra A runs on the full training period, about 23 min
  elapsed each. About 6 h at n = 10.
- **Code:** the wrapper, the β = 0 acceptance test and the controls, reviewed before any run.
