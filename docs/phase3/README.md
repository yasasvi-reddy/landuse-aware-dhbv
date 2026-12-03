# Phase 3: Model A (static land-use baseline)

**Dataset frozen as `dataset-v1`** ([DATA_FREEZE.md](DATA_FREEZE.md)). All models A, B, C, D and D-no-edges use
exactly this version. Any later data change needs explicit approval and invalidates earlier results. Main set: 18
catchments. `run1` below predates the final set (it trained on 20) and is superseded by the multi-seed runs.

Run 2026-11-15. Code: `models/` (`data.py`, `dhbv.py`, `metrics.py`), `experiments/train.py`,
`experiments/report.py`. Run folder: `experiments/runs/model_A_run1/` (trained model `model.pt`, config,
normalization statistics, training log, daily simulations, metrics, figures). Full results table:
[`results.md`](../../experiments/runs/model_A_run1/results.md).

## Setup

| Item | Choice |
|---|---|
| Model | dMG `DplModel`: LSTM parameterization network (`LstmModel`) + hydrodl2 `Hbv` 1.0 with routing |
| Dynamic HBV parameters | **FC and K0** (fixed project decision, identical for A, B, C). All others and routing are static, taken from the LSTM's last step in each window |
| LSTM inputs (Model A) | daily P, T, PET (log-sqrt transform for P and PET, then z-score) + the 25 static attributes tiled over time, including the **2006 static land use** in 6 categories. Static + weather blocks only, no land-use or lag blocks |
| HBV forcing | P (mm/d), mean T (°C), calibrated Hamon PET (mm/d) |
| Catchments | the 20 in the main comparison (Rowlett Cr excluded, Kress Cr included) |
| Split | warm-up 1980-01-01..1985-09-30; train WY1986-2004; test WY2005-2023 |
| Target | measured streamflow only (USGS-estimated days are NaN, skipped by the loss and the metrics) |
| Normalization | training-period statistics only (dynamic inputs over all training days and catchments; static attributes across the 20 catchments) |
| Hyperparameters | published dPLHBV settings, unchanged: hidden 256, dropout 0.5, 16 parallel HBV components, 365-day windows + 365-day warm-up, batch 100, 50 epochs (iterations/epoch by hydroDL's rule: 16 for this run1 with 20 catchments; 14 for all later 18-catchment runs, per their training logs), Adadelta, loss = 0.75·RMSE + 0.25·RMSE(log-sqrt), seed 111111 |
| Training protocol | no early stopping and no validation split; the test period is never used during training |
| Evaluation | one water year at a time, each with its own 365-day warm-up, matching training conditions |

## Training

- **Converged without instability:** the loss fell from 1.52 to about 1.0 by epoch 8, then fluctuated between
  0.94 and 1.0 for the remaining epochs (`loss_curve.png`). No NaN batches.
- **Runtime:** CPU (M1), about 37 s per epoch, about 33 min in total.

## Results (test = WY2005-2023, measured days)

| Across 20 catchments | NSE train | NSE test | NSE gap (train − test) | KGE test | r | α (sd ratio) | β (mean ratio) | RMSE test (mm/d) |
|---|---|---|---|---|---|---|---|---|
| **median** | 0.74 | **0.76** | −0.02 | **0.80** | 0.87 | 0.92 | 0.99 | 1.14 |
| mean | 0.71 | 0.70 | 0.01 | 0.74 | 0.85 | 0.90 | 1.04 | 1.27 |
| min | 0.48 | 0.35 | −0.15 | 0.48 | 0.67 | 0.62 | 0.83 | 0.63 |
| max | 0.82 | 0.84 | 0.36 | 0.87 | 0.92 | 1.12 | 1.43 | 2.59 |

- **Test performance is in a plausible range** for a regionally trained conceptual model, and the median shows no
  overfitting gap.
- **Per-catchment detail** (train and test NSE, KGE and its components, RMSE, gap, flags) is in `results.md`.
- **Plausibility flags were fixed before looking at results:** test NSE < 0, volume bias > 20%, train-test NSE gap
  > 0.2, or a parameter pinned at a bound.

## Problems, reported rather than tuned away

**1. Charlotte cluster (all 3 catchments): systematic overprediction, worse in test.**

| Catchment | Volume bias, train | Volume bias, test | Train-test NSE gap |
|---|---|---|---|
| 02146750 McAlpine below McMullen | +17% | **+43%** | ~0 |
| 02146600 McAlpine at Sardis | +22% | **+37%** | **0.23** |
| 02142900 Long Cr | +19% | **+28%** | **0.36** |

- **The bias is already present in training,** so this is not only overfitting. The model compensates with LP
  pinned near its maximum (0.93-0.99, which suppresses ET) and FC near the top of its range.
- **Observed runoff fell at constant precipitation.** At 02146750, P is 1,186 mm/yr in train vs 1,185 in test,
  but observed Q falls from 478 to 388 mm/yr (Q/P 0.40 → 0.32). 02146600 drops from 0.35 to 0.31.
- **Model A cannot represent that kind of nonstationarity by construction.** That is the role of Models B and C.
- **But the direction is opposite to the FC/K0 hypothesis:** less runoff as urban cover kept rising (30% → 54% at
  02146750). Possible causes include stormwater detention, a rating or measurement change, or other water
  management. **Not yet diagnosed.** Flagged for Phase 6; it should be understood before B/C differences in
  Charlotte are interpreted as land-use effects.
- **Charlotte is also only 3 of 20 catchments,** in a climate unlike the 14 Midwestern ones. A single regional LSTM
  may partly underfit it.

**2. Pheasant Branch (05427948): weakest fit** (test NSE 0.44, KGE 0.48, α 0.62, r 0.67). As expected from
Phase 2: glacial terrain, runoff ratio 0.11, internally drained areas. No flag tripped, but it's the outlier
of the set.

**3. Suwanee Cr (02334885): FC pinned at its upper bound** (~1000 mm), underestimated variability (α 0.69) and
−13% volume in test. Test NSE is still 0.69.

- **Baseline for Models B-D:** FC is at the ceiling on 68% of days (72% of component-days). Bounds stay at
  [50, 1000] for every catchment and model; read any FC movement at Suwanee under B-D with that in mind.

**4. Hickory Cr: test NSE is higher than train** (0.79 vs 0.63, a −0.15 gap). Not a problem in itself; train-test
gaps run both ways (median −0.02), reflecting differences between climate periods.

## Caveats for the A/B/C comparison

- **Single training run, one seed.** Seed-to-seed variance of δHBV is not yet measured. With 20 catchments,
  differences between A, B and C could be comparable to it. Before comparing models, train each over several
  seeds (an ensemble or a spread) with identical settings.
- **The loss plateaued by epoch ~10 of 50.** The epoch count follows the published setup and is kept identical
  for B and C. It isn't tuned here, so as not to optimize on the comparison.
- **Static parameters come from the last step of each window,** as dMG and dPLHBV do, so even Model A's "static"
  HBV parameters vary between water years with the weather-driven LSTM state. FC and K0 vary daily
  (`parameter_check.csv`: FC's time standard deviation 14-108 mm across catchments).

## Separately reported cases (excluded from the main comparison)

Model A metrics come from run1, which was trained on the 20-catchment set that included 02146750 and 05427948 but
not Rowlett Cr. The multi-seed runs use the 18-catchment main set and do not train on these three.

| STAID | Catchment | Reason excluded | NSE train | NSE test | KGE test | β test | RMSE test |
|---|---|---|---|---|---|---|---|
| 08061540 | Rowlett Cr TX | imported-water confound | n/a | n/a | n/a | n/a | n/a |
| 02146750 | McAlpine Cr below McMullen NC | gauge step change after WY1998 | 0.60 | 0.61 | 0.53 | 1.43 | 1.88 |
| 05427948 | Pheasant Branch WI | water balance cannot close | 0.48 | 0.44 | 0.48 | 0.86 | 1.16 |

Rowlett Cr was excluded before Model A was first trained, so it has no Model A metrics yet. It can be evaluated
with a model trained on the main set, as an out-of-sample catchment.

## Multi-seed Model A (5 seeds, frozen `dataset-v1`, 18 catchments), 2026-11-15

**Runs:** `experiments/runs/model_A_seed{111111,222222,333333,444444,555555}`. Settings are identical to run1, with
50 epochs and 14 iterations per epoch for 18 catchments.

**Aggregation:** `experiments/multi_seed_report.py`, output in `docs/phase3/multiseed/`.

**Training behaviour:**

- **No NaN batches and no divergence in any seed.** Final losses were 0.90-0.92.
- **Seed 555555's first attempt hung at epoch 16** (no error; most likely system sleep, since `caffeinate -i` doesn't
  prevent lid or forced sleep). It was rerun from scratch with identical settings under `caffeinate -dims`.
  - Its loss at epoch 10 matched the hung attempt exactly (0.9637), confirming the seeded run is reproducible.
  - The hung attempt's log is kept as `model_A_seed555555_hung_attempt1.log`.

### Aggregate across catchments: mean ± std over 5 seeds

| Statistic across 18 catchments | NSE train | NSE test | NSE gap | KGE test | r | α | β | RMSE test |
|---|---|---|---|---|---|---|---|---|
| median | 0.73 ± 0.01 | 0.75 ± 0.02 | -0.02 ± 0.01 | 0.78 ± 0.03 | 0.87 ± 0.01 | 0.90 ± 0.08 | 1.02 ± 0.07 | 1.17 ± 0.03 |
| mean | 0.72 ± 0.01 | 0.71 ± 0.01 | 0.01 ± 0.01 | 0.75 ± 0.03 | 0.86 ± 0.00 | 0.89 ± 0.08 | 1.02 ± 0.07 | 1.26 ± 0.03 |

Aggregate median test NSE per seed: 111111: 0.765, 222222: 0.729, 333333: 0.733, 444444: 0.750, 555555: 0.761.

### Seed noise floor (what B/C/D differences must clear)

- **Between-seed std of the aggregate median test NSE: 0.016.**
  - The mean of the aggregate median is 0.747; seeds range from 0.729 to 0.765.
  - A difference in median test NSE between two 5-seed models below roughly 2 × 0.016 / √5 × √2 ≈ 0.021
    (two standard errors of a difference of 5-seed means) is not distinguishable from seed noise.
  - A single-seed comparison would need ≳ 0.047.
- **Per-catchment std of test NSE across seeds:** median 0.023, max 0.131.
  - Long Cr (0.131) and McAlpine at Sardis (0.109) are far noisier than the rest (0.010-0.049).
  - Per-catchment B/C/D differences there need correspondingly larger margins.

### Per catchment: mean ± std over 5 seeds

| STAID | Cluster | NSE train | NSE test (std = seed noise) | NSE gap | KGE test | r | α | β | RMSE test |
|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.82 ± 0.01 | **0.84 ± 0.01** | -0.02 ± 0.01 | 0.82 ± 0.02 | 0.92 ± 0.00 | 0.93 ± 0.07 | 1.12 ± 0.05 | 0.82 ± 0.02 |
| 05528000 | des_plaines | 0.76 ± 0.02 | **0.80 ± 0.02** | -0.04 ± 0.01 | 0.85 ± 0.02 | 0.90 ± 0.01 | 0.96 ± 0.04 | 0.90 ± 0.03 | 0.64 ± 0.04 |
| 05539000 | isolated_hickory | 0.62 ± 0.02 | **0.78 ± 0.02** | -0.16 ± 0.03 | 0.74 ± 0.12 | 0.90 ± 0.01 | 0.80 ± 0.11 | 0.90 ± 0.09 | 1.30 ± 0.06 |
| 03362500 | indiana | 0.81 ± 0.01 | **0.77 ± 0.02** | 0.04 ± 0.01 | 0.80 ± 0.02 | 0.88 ± 0.01 | 0.91 ± 0.06 | 1.10 ± 0.08 | 1.14 ± 0.05 |
| 04087240 | root_river | 0.76 ± 0.02 | **0.77 ± 0.02** | -0.01 ± 0.01 | 0.81 ± 0.03 | 0.88 ± 0.01 | 0.92 ± 0.07 | 1.09 ± 0.07 | 0.86 ± 0.04 |
| 05540060 | isolated_kress | 0.74 ± 0.01 | **0.77 ± 0.02** | -0.03 ± 0.01 | 0.77 ± 0.08 | 0.89 ± 0.01 | 0.90 ± 0.08 | 0.83 ± 0.06 | 0.85 ± 0.03 |
| 05529000 | des_plaines | 0.72 ± 0.02 | **0.76 ± 0.02** | -0.04 ± 0.01 | 0.82 ± 0.01 | 0.88 ± 0.01 | 0.97 ± 0.03 | 0.87 ± 0.02 | 0.70 ± 0.02 |
| 05551200 | fox_river | 0.71 ± 0.01 | **0.75 ± 0.02** | -0.04 ± 0.01 | 0.81 ± 0.07 | 0.87 ± 0.01 | 0.90 ± 0.07 | 0.94 ± 0.07 | 0.95 ± 0.03 |
| 03361850 | indiana | 0.72 ± 0.03 | **0.74 ± 0.05** | -0.02 ± 0.03 | 0.77 ± 0.03 | 0.88 ± 0.01 | 0.94 ± 0.13 | 1.10 ± 0.12 | 1.47 ± 0.14 |
| 04087220 | root_river | 0.69 ± 0.01 | **0.73 ± 0.03** | -0.05 ± 0.03 | 0.78 ± 0.02 | 0.86 ± 0.01 | 0.92 ± 0.10 | 1.11 ± 0.08 | 1.29 ± 0.08 |
| 05536255 | isolated_calumet | 0.66 ± 0.03 | **0.73 ± 0.03** | -0.07 ± 0.01 | 0.70 ± 0.03 | 0.87 ± 0.01 | 0.90 ± 0.15 | 1.18 ± 0.13 | 1.44 ± 0.07 |
| 05527800 | des_plaines | 0.74 ± 0.02 | **0.73 ± 0.03** | 0.01 ± 0.02 | 0.78 ± 0.03 | 0.86 ± 0.01 | 0.93 ± 0.06 | 1.13 ± 0.06 | 0.84 ± 0.04 |
| 05551700 | fox_river | 0.76 ± 0.02 | **0.71 ± 0.03** | 0.05 ± 0.02 | 0.82 ± 0.05 | 0.85 ± 0.02 | 0.94 ± 0.06 | 0.96 ± 0.06 | 0.68 ± 0.04 |
| 03362000 | indiana | 0.74 ± 0.03 | **0.71 ± 0.02** | 0.04 ± 0.02 | 0.71 ± 0.11 | 0.85 ± 0.01 | 0.79 ± 0.12 | 0.91 ± 0.09 | 1.90 ± 0.07 |
| 05528500 | des_plaines | 0.77 ± 0.01 | **0.70 ± 0.02** | 0.06 ± 0.01 | 0.73 ± 0.08 | 0.85 ± 0.01 | 0.86 ± 0.08 | 0.84 ± 0.06 | 1.20 ± 0.04 |
| 02334885 | atlanta | 0.61 ± 0.01 | **0.67 ± 0.03** | -0.06 ± 0.03 | 0.61 ± 0.08 | 0.84 ± 0.00 | 0.67 ± 0.08 | 0.88 ± 0.05 | 1.74 ± 0.08 |
| 02146600 | charlotte | 0.59 ± 0.05 | **0.42 ± 0.11** | 0.16 ± 0.08 | 0.56 ± 0.08 | 0.70 ± 0.02 | 0.87 ± 0.17 | 1.23 ± 0.15 | 2.45 ± 0.22 |
| 02142900 | charlotte | 0.67 ± 0.05 | **0.40 ± 0.13** | 0.27 ± 0.11 | 0.61 ± 0.10 | 0.71 ± 0.01 | 0.98 ± 0.18 | 1.20 ± 0.13 | 2.42 ± 0.26 |

### Reading

- **Model A is stable and plausible on the frozen 18:** median test NSE 0.75 ± 0.02 and KGE 0.78 ± 0.03, with no
  median overfitting gap (−0.02 ± 0.01). That is consistent with run1 (0.76 on the earlier 20-catchment set).
- **The two remaining Charlotte catchments are the weak, unstable members:**
  - test NSE 0.40 ± 0.13 (Long Cr) and 0.42 ± 0.11 (Sardis);
  - train-test gaps of 0.27 and 0.16;
  - test volume bias +20% and +23%;
  - the highest seed variance of all catchments.
  - This is not the excluded 02146750 gauge artefact (Sardis's runoff ratio has no significant step and Long Cr's
    none at all), so the regional model appears to underfit the Southeast, where only these two and Atlanta's two
    are represented.
- **KGE components:** r is very stable across seeds (median std < 0.01). α and β are less so (between-seed std
  of the median 0.08 and 0.07). Volume and variability balance shift between seeds more than timing does.
- **Hickory Cr** still has test NSE well above train (gap −0.16 ± 0.03): a property of its climate periods, not
  overfitting.
- **Suwanee Cr:** α 0.67 ± 0.08 (variability underestimated). Its FC baseline saturation is recorded above.
