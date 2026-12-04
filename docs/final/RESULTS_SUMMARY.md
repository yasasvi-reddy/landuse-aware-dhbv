# Results summary (pre-registered work run by the unattended pipeline)

Written automatically by `experiments/write_final_report.py` from the locked analysis outputs. Pipeline cutoff: 2026-12-04T21:43:00-05:00. Margin for every comparison: 0.021 NSE (validation noise floor 0.0193).

How to read: every comparison is an effect size (difference in NSE, higher is better for the first model) with a bootstrap 95% CI over the 18 catchments. 'Passes' means all pre-registered criteria hold. **Failing to pass is not evidence of no effect**; the CI shows which effects remain compatible.

## Completed

**Item 9, Model S (land use scales FC/K0 through 4 global terms), validation period.** Outcome: **Not selected**.
- S vs A: Δ median NSE +0.011, median paired difference +0.007 (95% CI +0.003 to +0.010), Wilcoxon p = 0.000, better in 17/18 catchments: does not pass criteria (a)-(c).
- S vs S-shuffled: Δ median NSE +0.005, median paired difference -0.001 (95% CI -0.001 to +0.002), Wilcoxon p = 0.899, better in 7/18 catchments: does not pass criteria (a)-(c).
- S vs S-time (reporting control): Δ median NSE +0.004, median paired difference -0.000 (95% CI -0.001 to +0.002), Wilcoxon p = 1.000, better in 8/18 catchments: does not pass criteria (a)-(c). Attribution: S-time matches S: any gain of S is attributed to a time trend, not to land use.
- Learned β in S (10 fit-period seeds; mean, range, seeds > 0):
  - parFC × pct_developed_open_minus_reference: mean -0.103 (range -0.112 to -0.089), positive in 0/10
  - parFC × pct_urban_minus_reference: mean -0.467 (range -0.495 to -0.431), positive in 0/10
  - parK0 × pct_developed_open_minus_reference: mean +0.009 (range +0.009 to +0.010), positive in 10/10
  - parK0 × pct_urban_minus_reference: mean +0.025 (range +0.020 to +0.029), positive in 10/10

**Item 7, do B's FC and K0 respond to urban fraction beyond time or shuffled land use?** Outcome: **Not land-use specific** (Partial is a union over FC and K0; nominal false-positive rate up to about 0.10 where relevant).
- FC slope, B minus B-shuffled: median -1.882, 95% CI -2.031 to -1.587, one-sided p = 0.000: passes.
- FC slope, B minus B-time: median +2.124, 95% CI -0.3505 to +3.699, one-sided p = 0.967: does not pass.
- K0 slope, B minus B-shuffled: median +0.0003829, 95% CI +0.0002316 to +0.0006176, one-sided p = 0.000: passes.
- K0 slope, B minus B-time: median -0.001521, 95% CI -0.003357 to -0.0004312, one-sided p = 1.000: does not pass.
- Secondary results (H1-cross, H2) are in item7_secondary.csv; they do not decide the outcome.

**Model C (B plus land-use change features), stage 1, validation period.** C vs A (gate): Δ median NSE +0.014, median paired difference +0.009 (95% CI -0.002 to +0.022), Wilcoxon p = 0.229, better in 13/18 catchments: does not pass criteria (a)-(c). C vs B (reported): Δ median NSE -0.005, median paired difference -0.006 (95% CI -0.020 to +0.002), Wilcoxon p = 0.048, better in 7/18 catchments: does not pass criteria (a)-(c).
- Result: Not selected (no gain over A).

Pipeline stages finished:
- a_item9_selection: done
- b_item7: done
- c_C_stage1: done
- d_S_final: skipped: S Not selected (prereg-item9-v1: no test-period evaluation of S)
- e_C_controls_final: skipped: C does not beat A (prereg-itemC-v1: Not selected; no controls, no test period)
- f_final_report: done

## Not completed

- nothing: every pipeline stage reached a final status.
- Not part of this pipeline (still open): item 8 graph test; item 11 dataset-v3 (effluent screen done, needs attribution review); item 12 status-quo baseline; Model D (not specified).

## Exploratory (not confirmatory, listed so it is not mistaken for a result)

- Test-period diagnostics of v1/v2 B (`docs/phase4/README_v2.md` §9).
- In-sample FC/K0 pre-step (`docs/phase4/exploratory/`).
- Seed-count analysis (`docs/phase4/seed_count/`).
- Item 11 automatic effluent screen (`docs/phase1/item11_effluent_screen.csv`).
- The pipeline itself ran no analysis beyond the locked scripts.

Tables: comparisons.csv (every pre-registered comparison), item7_primary.csv, item7_secondary.csv, beta.csv (every S-family run), noise_floor.csv, primary_metrics.csv.
