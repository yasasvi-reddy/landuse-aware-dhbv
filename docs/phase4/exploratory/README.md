# EXPLORATORY, IN-SAMPLE: FC and K0 vs urban fraction in the existing dataset-v2 models

> **These results must not be used as confirmation of anything.**
> - **In-sample:** they cover the training years WY1986-2004 that the models were fitted on.
> - **Seen before the confirmatory test was approved:** the item 7 confirmatory test
>   (`docs/phase4/preregistration/item7_fc_k0_vs_urban.md`) is not approved yet, and these results were seen first.
> - **Purpose:** they only show whether the planned test is worth running.

- **Approval:** the item 7 exploratory pre-step, approved 2026-12-02. Script:
  `experiments/exploratory_fc_k0_vs_urban.py`.
- **Inputs:** no training; the existing runs are run forward only (A `model_A_seed*`; B, B-shuffled and B-time
  `model_*_v2_seed*`; 5 seeds each). The test period (WY2005-2023) is not used.
- **Method:** each water year is computed like evaluation (365-day warm-up, then the year). FC and K0 are averaged
  over the 16 HBV components, then per water year, then over seeds. Urban % is the value fed to B (`/landuse`,
  NLCD(*c* − 1)), as a water-year mean.
- **Runtime:** 76 s; peak memory 0.76 GB.

## Files (all named `exploratory_in-sample_*`)

| File | Contents |
|---|---|
| `…_summary.csv` | per model and parameter: median within-catchment Spearman ρ, number of catchments with a positive slope, median Theil-Sen slope per 10 pp urban, seed agreement on sign, and the cross-catchment correlation of the WY1986-98 → WY1999-2004 change in parameter vs change in urban |
| `…_fc_k0_vs_urban_per_catchment.csv` | the same per catchment |
| `…_fc_k0_water_year_means.csv` | water-year means, 5-seed mean, per catchment and model |
| `…_K0_vs_urban.png`, `…_FC_vs_urban.png` | trajectories vs urban % per catchment, all four models |

## What it shows

Typical levels: FC about 770 mm (bounds 50-1000) and K0 about 0.74 per day (bounds 0.05-0.9). Over WY1986-2004,
urban fraction rose a median 9.4 pp.

| Model | FC vs urban, within catchments | K0 vs urban, within catchments | Cross-catchment Δparam vs Δurban (n = 18) |
|---|---|---|---|
| A | flat (median ρ +0.10; slope +2 mm per 10 pp) | flat (ρ 0.00) | FC ρ −0.01, K0 ρ −0.08 |
| **B** | **falls in 18/18 catchments** (median ρ −0.74; −21 mm per 10 pp; all 5 seeds agree in 18/18) | **rises in 18/18** (median ρ +0.98; +0.006 per 10 pp; seeds agree in 16/18) | FC ρ −0.34 (p = 0.17); K0 ρ +0.38 (p = 0.12) |
| B-shuffled | flat (ρ +0.01) | flat (ρ +0.05) | FC −0.21, K0 −0.08 |
| B-time | **rises** (ρ +0.70; +23 mm per 10 pp) | **rises in 18/18** (ρ +1.00; +0.024 per 10 pp) | FC −0.25, K0 −0.24 |

**Reading, with the weight each point deserves:**

1. **B moves FC and K0 in the physically expected direction as urban fraction rises:** lower soil storage and a
   faster upper-zone recession. The pattern is consistent across all 18 catchments and all seeds.
   - **Weight: low to moderate.** It is in-sample, and urban fraction rises steadily over time in every catchment.
     So "tracks urban %" cannot be separated from "tracks time" within a catchment.
2. **The K0 increase is not land-use specific.** B-time, which only sees a calendar-year ramp, raises K0 as strongly
   and in every catchment, with a larger change.
   - Within catchments, B's K0 pattern is what a pure time trend would also produce. It is not evidence that B reads
     land use.
3. **The FC decrease looks B-specific within catchments.** B-time moves FC the opposite way (up), and A and
   B-shuffled stay flat. This is the most suggestive pattern.
   - **Caveat:** the size is small, about −10 mm (≈1.3%) between WY1986-98 and WY1999-2004. Whether that alone
     drives B's later over-prediction is not shown here.
4. **Across catchments (the shape of the planned confirmatory metric), B's direction is as hypothesized but not
   significant:** FC ρ −0.34, K0 ρ +0.38, with n = 18.
   - The controls go the other way or are near zero: B-time's K0 ρ is −0.24.
   - **Weight: low.** This is in-sample, two-sided p 0.12-0.17, and with 18 catchments |ρ| needs ≈ 0.40 for
     one-sided significance.
5. **Implications for the confirmatory item 7 test:**
   - Its premise is plausible: B does vary FC/K0 with land use, at least for FC.
   - Its control design matters: the K0 effect could be a time artefact, as B-time shows.
   - Its cross-catchment test will have limited power. A null result there would be weakly informative.
