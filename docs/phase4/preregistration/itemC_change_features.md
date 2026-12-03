# Pre-registration: Model C, B plus land-use change features

**Status: PRE-REGISTERED.** Approved by the user 2026-12-03 13:38 EST and locked by tag `prereg-itemC-v1`. Nothing has been trained
for C at lock time; the code for the controls has not been written yet (section 7).

- Written 2026-12-03; revised the same day (gate, sequence, analysis holds).
- **At lock time:**
  - the item 9 selection outcome had **not** been opened;
  - the item 7 analysis had **not** been run;
  - no validation result of S, S-shuffled, S-time, B, B-shuffled or B-time had been opened.
- **The section 10 holds end with this lock commit.** The 16:06 EST fallback in section 10 was not needed.

## 1. Model C (definition from the existing code)

- **Inputs:** `definitions.MODEL_BLOCKS["C"] = ("static", "weather", "landuse", "landuse_lag")`. These are Model B's
  inputs plus the 9 features of `/landuse_lag` in `dataset-v2` (`models/data.py` `NN_DYNAMIC["landuse_lag"]`).
- **LSTM input width:** 43. That is 3 weather + 6 land-use levels + 9 change features + 25 static. B has 34, A has
  28.
- **Everything else is identical to B:** architecture, hyperparameters, 50 epochs, Adadelta, loss, FC/K0 dynamic,
  bounds.

**The 9 change features** (`docs/phase2/design.md` §3; `preprocessing/landuse.py`). Annual values are forward-filled
to daily.

| Feature | Definition |
|---|---|
| `change_3yr_<category>` (6) | pct(*t*) − pct(*t* − 3), in pp |
| `change_magnitude_3yr` | % of pixels whose category differs between *t* − 3 and *t* |
| `years_since_major_transition` | years since the last gross 1-year change ≥ 1.0 pp |
| `transition_censored` | 1 if no major transition yet |

- **Notes on the clock:** the 1.0 pp threshold is fixed a priori (`MAJOR_TRANSITION_PP`). When censored, the clock
  counts from 1980.
- **Lag handling:** the same rule as the land-use block (`dataset-v2`, `LANDUSE_TIMING_LAG = 1`). Every feature is
  computed on the lagged series, so day *c* sees, for example, change_3yr = NLCD(*c* − 1) − NLCD(*c* − 4).
  - Calendar 1980-1985 uses the NLCD 1985 backfill: zero change and a censored clock.
  - Verified by `tests/test_landuse_timing.py`.
- **Normalization:** z-scored with fit-period statistics, like every dynamic input. There is no log transform.

## 2. Why C might help, and why it might fail

**It might help:**

- **It carries information the LSTM cannot rebuild by itself.** A training sample is 365 days plus a 365-day
  warm-up, so the LSTM sees at most about 2 years of land use. A 3-year change, or the time since a transition, is
  beyond that horizon. Legacy effects of recent construction or drainage change are the motivating mechanism.
- **The change features extrapolate less than B's levels.** Input data only, WY1999-2004 vs WY1986-1998:
  - urban change exceeds its fit-period maximum in 4 of 18 catchments;
  - gross change exceeds it in 6 of 18;
  - B's urban level exceeds it in all 18.
  - B's suspected failure is extrapolation (exploratory, `README_v2.md` §9), so C may be less exposed to it.

**It might fail:**

- **Same source data:** C is built from the NLCD series B already has, and B did not beat A on the test period
  (`README_v2.md`).
- **Few transitions:** a median of 5 major-transition years per catchment in the fit period. Sugar Cr (03362500) has
  none and is censored throughout.
- **Flexibility:** 9 more inputs with 18 catchments may only add flexibility.
- **The clock is partly time-like.** It equals the year count wherever no transition happens (Sugar Cr: correlation
  with the calendar year +1.0). The median correlation over WY1986-2004 is −0.52.

## 3. Protocol (`docs/phase4/followup_plan.md`; same as item 9)

- **Data:** frozen `dataset-v2`.
- **Periods:** fit WY1986-1998, validate WY1999-2004, `--protocol validation`.
- **Test period WY2005-2023:** untouched. It is evaluated only in a separate final stage, and only by the user's
  decision.
- **Seeds:** 111111, 222222, 333333, 444444, 555555, 666666, 777777, 888888, 999999, 101010.
- **Run folders:** `experiments/runs/model_<X>_fit_seed<seed>`.
- **Reused, not rerun:** A and B fit-period runs from the current queue (`fit_queue_A.json`, `fit_queue_main.json`).
- **Primary metric:** median over the 18 catchments of the 10-seed mean validation NSE.

## 4. Pass rule (same as item 9)

- **Margin:** max(0.021, validation noise floor).
  - The floor was computed and committed from the 10 fit-period A runs in `295f3be`: σ_A,val = 0.0216, floor =
    0.0193.
  - **So the margin is 0.021.** This number is known before this registration.
- **"X beats Y" means all three criteria hold** (`analysis_plan.md`):
  - (a) Δ median NSE (X − Y) ≥ margin;
  - (b) two-sided Wilcoxon on the per-catchment differences, p < 0.05, with a positive median difference;
  - (c) the bootstrap 95% CI of the median paired difference excludes 0.
- **Bootstrap:** percentile CIs, 10,000 resamples of catchments.
  - Stage 1 uses `default_rng(20261115)` in the order C vs A, then C vs B.
  - Stage 2 uses a fresh `default_rng(20261115)` in the order C vs C-shuffled, then C vs C-time.
- **"Matches"** (for C-time) means |Δ median| < margin *and* the CI of the median paired difference lies entirely
  within ±margin.

## 5. Comparisons and gate

- **Gate, "C selected":** C beats A *and* C beats C-shuffled, each by criteria (a)-(c).
- **Primary, reported and not gated:** C vs B. It asks whether change information adds to the land-use levels, and
  is reported with its own pass/fail by criteria (a)-(c) in every outcome.
- **Reporting control, not a gate:** C-time, read with the "matches" rule above.

## 6. Sequence (fixed now)

1. **Stage 1: run C** (10 seeds). Then evaluate C vs A and C vs B.
2. **If C does not beat A** by criteria (a)-(c):
   - the outcome is **"Not selected"**;
   - no control is run;
   - nothing is evaluated on the test period;
   - C vs B is still reported.
3. **If C beats A,** stage 2 follows: run C-shuffled and C-time (10 seeds each). Then evaluate C vs C-shuffled and
   C vs C-time.
4. **Before any control run:** the tests for both controls must pass (section 7).
5. **Code fixes may not change this rule,** the criteria, the margin or the sequence. A fix that would change any of
   them needs a new, separately locked registration.

## 7. Controls (code not yet written)

**C-shuffled (Cs):**

- As C, but each catchment's annual rows of the **9 change features only** are permuted across years.
- The land-use level block stays real.
- Seeds are 20261115 + catchment index, as for B-shuffled.
- It separates change information from extra input width (flexibility).

**C-time (Ct):**

- As C, but the 9 change features are replaced by the B-time calendar-year ramp, max(*c* − 1, 1985). Width stays 43.
- **The ramp is z-scored with fit-period statistics, like B-time.** All of C's dynamic inputs, including the change
  features it replaces, are z-scored before they enter the LSTM, so a z-scored ramp enters on the same footing.
  - S-time was scaled differently only because S's covariates bypass the LSTM and are not z-scored.
- It separates change information from a time trend.

**Why C needs both:**

- **Without Cs,** a gain over A cannot be told apart from "more inputs helped".
- **Without Ct,** it cannot be told apart from "the model used a time index". The clock is time-like in some
  catchments.

**Tests that must pass before any control run:**

- Cs permutes only the lag block, with the right seeds;
- Ct's ramp values and z-scoring are correct;
- the default path for A, B, Bs, Bt, S, Ss and St is unchanged;
- C, Cs and Ct run a forward pass on the training years untrained. There is no equivalence test, since C is not A
  at any setting.

## 8. Outcomes and interpretation (fixed now)

| Outcome | Condition |
|---|---|
| Not selected (no gain over A) | C does not beat A |
| Not selected (flexibility) | C beats A; C does not beat Cs |
| Selected: change information | C beats A and Cs; Ct does not match C |
| Selected: time-trend-like | C beats A and Cs; Ct matches C |

**What each outcome means:**

- **Not selected (no gain over A):**
  - the design could not show that C improves on the static baseline;
  - this is not evidence of no effect, and the CI is reported;
  - no controls are run and there is no test-period evaluation.
- **Not selected (flexibility):**
  - C's gain over A is attributed to extra inputs, not to change information;
  - no test-period evaluation.
- **Selected: change information:**
  - the change features add land-use-change information beyond a time trend and beyond extra inputs;
  - a final stage is possible, by the user's decision.
- **Selected: time-trend-like:**
  - C passes the gate, but the gain is attributed to a time trend, not to land-use change;
  - a final stage is possible, by the user's decision, and is reported with this attribution.

**C vs B, reported in every outcome:**

- If C beats B, change features add to the land-use levels.
- If C does not beat B, C's gain (if any) is not shown to exceed what levels alone give.
- Either way, the CI is reported.

**Final stage (only if selected, and only by the user's decision):**

- C is retrained on WY1986-2004 with the same 10 seeds.
- It is evaluated once on the test period against A and B.
- A has 5 full-period seeds, so it needs 5 more.
- B has 5 full-period seeds (`dataset-v2`), so it needs 5 more.

## 9. Reporting (same as items 7 and 9)

- Every comparison is reported as an effect size with its bootstrap 95% CI, whatever the outcome.
- Failing to pass is not evidence of no effect.
- All 18 catchments are reported; the separately reported cases are not pooled.
- Anything beyond this registration is labelled exploratory.

## 10. Analysis holds (fixed 2026-12-03 12:06 EST)

- **Item 9 selection** (`prereg_item9_analysis.py --selection`) and the **item 7 analysis** are held until the C
  lock commit exists. The training queue keeps running.
- **If the user has not approved this draft by 2026-12-03 16:06 EST,** the item 9 selection is run anyway, and a
  disclosure is added to this draft stating that item 9's outcome was seen before the C lock.
- **The item 7 analysis stays held until C is locked,** with no time limit.

## 11. What has already been seen (disclosure)

1. **Model B on dataset-v1 (superseded) and dataset-v2:** test-period results. B does not beat A, loses to
   B-shuffled, and B vs B-time is inconclusive (`README_v2.md`). Also the exploratory test-period diagnostics of A,
   B, B-shuffled and B-time (§9 there).
2. **The exploratory, in-sample FC/K0 pre-step** on the existing v2 models (`docs/phase4/exploratory/`).
3. **The item 9 validation noise floor and margin** (`295f3be`).
4. **Training-loss logs** (not validation results) of the A, S, S-shuffled and S-time fit-period runs, seen while
   monitoring training.
5. **Descriptive properties of the change-feature input data** used in section 2: transition counts, censoring,
   ranges, correlation with time. These are inputs only.
6. **Not seen when this draft was written:** any validation result of S, S-shuffled, S-time, B, B-shuffled or
   B-time, and any output of Model C, which has never been run.
7. **The lock commit must state** whether the item 9 selection outcome had been opened before it (section 10).

## 12. Cost (from the queue logs, 2026-12-03)

- **Per run:** about 13 min elapsed when a pair runs cleanly (26 min per pair). The memory-pressure stalls seen in
  this queue push the average to about 19 min.
- **A and B are reused,** so they need no runs.

| Plan | New runs | Elapsed |
|---|---|---|
| C only (stage 1; final if C fails vs A) | 10 | ~2.2-3.2 h |
| C plus both controls (if C beats A) | 30 | ~6.5-9.5 h |
| Final stage (if selected and approved) | 20 | ~7.7 h |

- **The final stage** is 10 C runs plus 5 A and 5 B full-period runs, about 23 min each.
- **Code for Cs and Ct and their tests:** about 1-2 h, needed only before stage 2.
