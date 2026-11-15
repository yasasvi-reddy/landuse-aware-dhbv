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
| Hyperparameters | published dPLHBV settings, unchanged: hidden 256, dropout 0.5, 16 parallel HBV components, 365-day windows + 365-day warm-up, batch 100, 50 epochs (16 iterations/epoch by hydroDL's rule), Adadelta, loss = 0.75·RMSE + 0.25·RMSE(log-sqrt), seed 111111 |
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
