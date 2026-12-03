# Item 9 interim summary (selection stage, validation period WY1999-2004)

Written automatically by the pipeline from `selection_result.json` (`prereg_item9_analysis.py --selection`,
prereg-item9-v1). Validation NSE, median over 18 catchments of 10-seed means. The test period was not touched.

**Outcome: Not selected.** Margin 0.021 (noise floor committed in 295f3be).

Primary metric: A 0.695, S 0.705, Ss 0.701, St 0.702.

| Comparison | Δ median | median paired Δ | 95% CI (median paired Δ) | Wilcoxon p | better | passes (a)-(c) |
|---|---|---|---|---|---|---|
| S − A | +0.011 | +0.007 | [+0.003, +0.010] | 0.000 | 17/18 | no |
| S − S-shuffled | +0.005 | -0.001 | [-0.001, +0.002] | 0.899 | 7/18 | no |
| S − S-time | +0.004 | -0.000 | [-0.001, +0.002] | 1.000 | 8/18 | no |

S vs S-time attribution: S-time matches S: any gain of S is attributed to a time trend, not to land use.

Every comparison is reported as an effect size with its bootstrap 95% CI; failing to pass is not evidence of no effect.

Learned β per run: `experiments/runs/model_S*_fit_seed*/beta.json` (collected in docs/final/ at the end).

Final stage (test period): runs only if the outcome is 'Selected' (authorized by the user 2026-12-03); otherwise S is not evaluated on the test period.
