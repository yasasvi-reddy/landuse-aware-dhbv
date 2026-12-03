# Pre-registration DRAFT: Item 9, structured FC/K0 scaling by land use (Model S) with a shuffled control

**Status: DRAFT, not locked, nothing trained.** Written 2026-12-02.
- **Approved so far:** writing and reviewing the code (decision 2026-12-02). Model S code and its zero-scaling
  equivalence test are in `models/dhbv.py`, `models/data.py` and `tests/test_model_s_equivalence.py`.
- **Before any training run,** this draft is approved, committed and tagged.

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
- **Implementation (written 2026-12-03, reviewed by the equivalence test; not yet used for any training):**
  - `models/dhbv.py` `LandUseScaledLstm`: Model A's `LstmModel` sees only A's 28 input columns. β (2 × 2, rows
    FC and K0, columns urban and developed open) shifts the raw outputs of the 16 FC channels and the 16 K0 channels
    before hydrodl2's sigmoid.
  - `models/data.py` `SCALED`: models `S` and `Ss` append the 2 covariates (fraction − fit-period mean) as the last
    input columns. `experiments/train.py`: `--model S|Ss`, `--protocol validation` (fit WY1986-1998, evaluate
    WY1999-2004; the test period is never simulated), and the learned β saved to `beta.json`.
  - **Acceptance test:** `tests/test_model_s_equivalence.py` **passed** (2026-12-03; 20.8 s, peak memory 1.46 GB).
    - With β frozen at 0 and Model A's trained weights, S gives bit-identical FC, K0 and streamflow for every
      training water year.
    - The same seed gives identical initialization.
    - One minibatch with dropout gives an identical loss and identical gradients for all 8 LSTM weight tensors.
    - β ≠ 0 changes only FC and K0.
    - S-shuffled permutes S's yearly covariate values with the B-shuffled seeds.
    - **Consequence:** training S with β frozen at 0 would follow Model A step for step. That isn't run, because it
      would be training.

## Control: S-shuffled

- **Same as S,** but each catchment's annual land-use rows are permuted across calendar years, exactly as for
  B-shuffled (`models/data.py` `_shuffle_years`, seeds 20261115 + catchment index).
- **u_ref and o_ref** are recomputed on the shuffled series over the fit period.
- **Purpose:** a gain that is only extra flexibility (4 more parameters) shows up in S-shuffled too.

## Protocol (`docs/phase4/followup_plan.md`)

- **Data:** frozen `dataset-v2`.
- **Selection stage (no test data):** fit WY1986-1998, validate WY1999-2004.
  - Runs: A, S and S-shuffled, retrained on the fit period with the same 10 seeds each.
  - 9 iterations per epoch follow from hydroDL's rule for the shorter period.
- **Final stage, only if S passes the selection stage:**
  - S is the single pre-chosen final candidate.
  - It is retrained on WY1986-2004 with the same 10 seeds and evaluated **once** on the test period WY2005-2023
    against Model A on WY1986-2004 with the same 10 seeds. The 5 existing A runs cover seeds 111111-555555, so 5 more
    A runs are needed.
  - If S does not pass, the test period is not touched for S.

## Primary metric, comparisons and margin

- **Primary metric:** the median over the 18 main catchments of each catchment's 10-seed mean NSE. On the
  validation period at the selection stage; on the test period at the final stage.
- **Comparisons:** S vs A and S vs S-shuffled, with criteria 1-4 of `analysis_plan.md` applied to S in place of B:
  1. Δ median NSE ≥ margin;
  2. Wilcoxon signed-rank on per-catchment differences, p < 0.05, positive;
  3. bootstrap 95% CI of the median paired difference excludes 0;
  4. S also beats S-shuffled by criteria 1-3.
- **Margin (decided 2026-12-02):**
  - δ = 0.021 NSE, fixed, for the test period.
  - On the validation period: margin = max(0.021, validation noise floor). The floor is 2·σ_A,val·√2/√10, where
    σ_A,val is the between-seed SD of A's validation median. It is computed from the fit-period A runs *before any S
    result is viewed*, and recorded in a commit.
- **Seeds (decided 2026-12-02):** 10 for every model in every comparison, A included:
  - 111111, 222222, 333333, 444444, 555555, 666666, 777777, 888888, 999999, 101010;
  - the same 10 seeds for A, S and S-shuffled.
  - With 18 heterogeneous catchments, the simulated power to pass is high only for true gains clearly above 0.021.
    It is about 0.85 at 0.030 if the gain is uniform across catchments, and much lower if it is as uneven as B's
    observed differences.
- **Secondary (reported, not decisive):**
  - the learned β with signs (expected β_FC,u < 0, β_K0,u > 0);
  - KGE and its components, FHV, FLV and flashiness;
  - per-catchment paired differences for all 18;
  - the urban-change subset.

## Reporting (decision 2026-12-02, applies to every result of this registration)

- **Every comparison is reported as an effect size with its bootstrap 95% CI** (10,000 resamples of catchments),
  whatever the pass/fail outcome.
- **Failing to pass the decision rule is not evidence of no effect.** It means only that this design could not show
  an effect of the pre-registered size. The CI shows which effect sizes remain compatible with the data.

## Outcomes (fixed now)

| Outcome | Condition |
|---|---|
| **Selected** | S beats A and S-shuffled on validation by criteria 1-4. The final stage follows |
| **Not selected** | anything else. Reported with all numbers; no tuning, no test evaluation of S |
| **Final win** | S beats A on the test period by criteria 1-3. A test-period S-shuffled is not run, because the control decision was made at selection |

## Cost (from `docs/phase4/seed_count/README.md` §5)

- **Selection stage:** A, S and S-shuffled × 10 seeds = 30 fit-period runs, about 15 min elapsed each, two at a time:
  **about 7.5 h**.
- **Final stage, only if selected:** 10 S runs plus 5 extra A runs on the full training period, about 23 min elapsed
  each: **about 6 h**.
- **Code:** written and tested (see "Model S (definition)"). The diff is reviewed before any run.
