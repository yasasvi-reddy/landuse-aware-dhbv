# Pre-registration: Item 9, structured FC/K0 scaling by land use (Model S) with a shuffled control

**Status: PRE-REGISTERED.** Approved by the user 2026-12-03 and locked by tag `prereg-item9-v1`. Nothing has been
trained at lock time.
- Written 2026-12-02; amended 2026-12-03 (S-time reporting control and its scaling, final-stage references,
  noise-floor order).
- Model code, tests and analysis code (`experiments/prereg_item9_analysis.py`) were committed before the lock.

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
  - reference values u_ref,c and o_ref,c = each catchment's mean over the run's **training period**, using training
    data only and no test-year information. That is the fit period WY1986-1998 at the selection stage. **At the final
    stage, u_ref and o_ref are recomputed on WY1986-2004**, the final training period.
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
  - `models/data.py` `SCALED`: models `S`, `Ss` and `St` append the 2 covariates (fraction − training-period mean
    for S and Ss; the scaled year ramp for St) as the last input columns. The reference period is the run's training
    period. `experiments/train.py`: `--model S|Ss|St`, `--protocol validation` (fit WY1986-1998, evaluate
    WY1999-2004; the test period is never simulated), and the learned β saved to `beta.json`.
  - **Acceptance test:** `tests/test_model_s_equivalence.py` **passed** (2026-12-03, rerun after the S-time scaling
    change: 42.9 s, peak memory 1.41 GB). Checks:
    - With β frozen at 0 and Model A's trained weights, S gives bit-identical FC, K0 and streamflow for every
      training water year.
    - The same seed gives identical initialization.
    - One minibatch with dropout gives an identical loss and identical gradients for all 8 LSTM weight tensors.
    - β ≠ 0 changes only FC and K0.
    - S-shuffled permutes S's yearly covariate values with the B-shuffled seeds.
    - S-time's covariate has mean 0 and the target SD over the reference period.
    - S-time with β frozen at 0 reproduces Model A exactly: same initialization, bit-identical FC, K0 and
      streamflow, identical loss and gradients.
    - **Consequence:** training S or S-time with β frozen at 0 would follow Model A step for step. That isn't run,
      because it would be training.
  - **The default path for existing models is unchanged** apart from the new config fields
    (`tests/test_default_path_unchanged.py`, passed 2026-12-03).

## Control: S-shuffled

- **Same as S,** but each catchment's annual land-use rows are permuted across calendar years, exactly as for
  B-shuffled (`models/data.py` `_shuffle_years`, seeds 20261115 + catchment index).
- **u_ref and o_ref** are recomputed on the shuffled series over the fit period.
- **Purpose:** a gain that is only extra flexibility (4 more parameters) shows up in S-shuffled too.

## Reporting control: S-time (not a selection gate)

- **Same as S,** but both land-use covariates are replaced by the calendar-year ramp built the same way as B-time:
  on every day of calendar year *c*, max(*c* − 1, 1985).
  - **Centring:** on its mean over the run's training period.
  - **Scaling (decided 2026-12-03):** its SD over the training period equals the pooled SD of S's urban covariate
    (u_t − u_ref,c), pooled over all training-period days and all 18 catchments. This is one catchment-independent
    constant, computed from training-period land-use data only, with no outcomes; it puts the ramp on the same scale
    as S's covariate. For reference, it is 0.0377 over WY1986-2004.
  - It is identical in both covariate columns (`models/data.py`, model `St`).
- **Runs:** at the selection stage with the same 10 seeds. Its result **does not enter the selection decision**
  (criteria 1-4 use A and S-shuffled only).
- **"Matches" means** |median NSE(S) − median NSE(S-time)| < margin *and* the bootstrap 95% CI of the median paired
  difference (S − S-time) lies entirely within (−margin, +margin). This is the same equivalence criterion as for
  B-time in `followup_plan.md`.
- **Interpretation rule, fixed now:**
  - **If S-time matches S,** any gain of S is attributed to a time trend, not to land use. This holds whatever the
    selection outcome, and is reported with the result.
  - **If S beats S-time by criteria 1-3,** the gain is attributed to land use beyond a time trend.
  - **Otherwise,** the attribution is reported as inconclusive.

## Protocol (`docs/phase4/followup_plan.md`)

- **Data:** frozen `dataset-v2`.
- **Selection stage (no test data):** fit WY1986-1998, validate WY1999-2004.
  - Runs: A, S, S-shuffled and S-time (reporting control), retrained on the fit period with the same 10 seeds each.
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
    σ_A,val is the between-seed SD of A's validation median.
  - **Order of work, fixed now:** after the 10 fit-period A runs finish, the validation noise floor and the resulting
    margin are computed and committed **before any S, S-shuffled or S-time result is opened**.
- **Seeds (decided 2026-12-02):** 10 for every model in every comparison, A included:
  - 111111, 222222, 333333, 444444, 555555, 666666, 777777, 888888, 999999, 101010;
  - the same 10 seeds for A, S, S-shuffled and S-time.
  - With 18 heterogeneous catchments, the simulated power to pass is high only for true gains clearly above 0.021.
    It is about 0.85 at 0.030 if the gain is uniform across catchments, and much lower if it is as uneven as B's
    observed differences.
- **Secondary (reported, not decisive):**
  - S vs S-time with the interpretation rule above;
  - the learned β with signs (expected β_FC,u < 0, β_K0,u > 0);
  - KGE and its components, FHV, FLV and flashiness;
  - per-catchment paired differences for all 18;
  - the urban-change subset.

## Reporting (decision 2026-12-02, applies to every result of this registration)

- **Every comparison is reported as an effect size with its bootstrap 95% CI** (10,000 resamples of catchments),
  whatever the pass/fail outcome.
- **Failing to pass the decision rule is not evidence of no effect.** It means only that this design could not show
  an effect of the pre-registered size. The CI shows which effect sizes remain compatible with the data.

## Analysis code (committed before any training)

- **Script:** `experiments/prereg_item9_analysis.py`; tests in `tests/test_prereg_analysis.py` (synthetic data only).
- **Run folders:** `experiments/runs/model_<A|S|Ss|St>_fit_seed<seed>` (`--protocol validation`).
- **Step 1, `--noise-floor`:** reads only the A runs and writes `docs/phase4/item9/noise_floor.json`, which is
  committed before step 2.
- **Step 2, `--selection`:** criteria 1-4, S vs S-time, and the secondary results.
- **Bootstrap:** percentile CIs, 10,000 resamples of catchments, `numpy.random.default_rng(20261115)` as in
  `analysis_plan.md`. One generator is used in the order S vs A, S vs S-shuffled, S vs S-time.
- **Wilcoxon:** two-sided, as in `analysis_plan.md`.

## Outcomes (fixed now)

| Outcome | Condition |
|---|---|
| **Selected** | S beats A and S-shuffled on validation by criteria 1-4. The final stage follows |
| **Not selected** | anything else. Reported with all numbers; no tuning, no test evaluation of S |
| **Final win** | S beats A on the test period by criteria 1-3. A test-period S-shuffled is not run, because the control decision was made at selection |

## Cost (from `docs/phase4/seed_count/README.md` §5)

- **Selection stage:** A, S, S-shuffled and S-time × 10 seeds = **40 fit-period runs**, about 15 min elapsed each,
  two at a time: **about 10 h**.
- **Together with item 7** (A, B, B-shuffled, B-time × 10 fit-period runs), with the 10 fit-period A runs shared:
  **70 unique runs, about 17.5 h**.
- **Final stage, only if selected:** 10 S runs plus 5 extra A runs on the full training period, about 23 min elapsed
  each: **about 6 h**.
- **Code:** written and tested (see "Model S (definition)"). The diff is reviewed before any run.
