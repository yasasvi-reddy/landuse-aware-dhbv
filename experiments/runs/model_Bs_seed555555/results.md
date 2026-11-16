# Model Bs results (model_Bs_seed555555)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.71 | 0.72 | -0.02 | 0.67 | 0.87 | 0.75 | 0.90 | 1.18 |
| mean | 0.70 | 0.70 | 0.00 | 0.67 | 0.85 | 0.76 | 0.91 | 1.28 |
| p25 | 0.67 | 0.69 | -0.05 | 0.61 | 0.85 | 0.71 | 0.83 | 0.90 |
| p75 | 0.73 | 0.75 | 0.02 | 0.71 | 0.89 | 0.81 | 0.96 | 1.49 |
| min | 0.59 | 0.44 | -0.12 | 0.50 | 0.70 | 0.59 | 0.73 | 0.65 |
| max | 0.82 | 0.85 | 0.27 | 0.83 | 0.92 | 0.95 | 1.18 | 2.36 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.82 | 0.85 | -0.02 | 0.83 | 0.92 | 0.89 | 1.11 | 0.80 |  |
| 05528000 | des_plaines | 0.76 | 0.79 | -0.03 | 0.77 | 0.90 | 0.85 | 0.86 | 0.65 |  |
| 03362500 | indiana | 0.78 | 0.76 | 0.01 | 0.69 | 0.89 | 0.72 | 0.92 | 1.15 |  |
| 04087220 | root_river | 0.68 | 0.76 | -0.08 | 0.74 | 0.88 | 0.77 | 0.95 | 1.22 | pinned: parLP(high) |
| 03361850 | indiana | 0.69 | 0.75 | -0.06 | 0.67 | 0.89 | 0.71 | 0.91 | 1.45 |  |
| 04087240 | root_river | 0.73 | 0.75 | -0.01 | 0.70 | 0.88 | 0.74 | 0.91 | 0.90 |  |
| 05540060 | isolated_kress | 0.73 | 0.73 | 0.00 | 0.61 | 0.88 | 0.75 | 0.73 | 0.92 | volume bias -27% |
| 05529000 | des_plaines | 0.71 | 0.73 | -0.02 | 0.76 | 0.87 | 0.88 | 0.84 | 0.74 |  |
| 05551200 | fox_river | 0.67 | 0.73 | -0.05 | 0.67 | 0.87 | 0.76 | 0.82 | 0.99 |  |
| 05536255 | isolated_calumet | 0.65 | 0.72 | -0.07 | 0.66 | 0.87 | 0.68 | 0.99 | 1.47 | pinned: parLP(high) |
| 05539000 | isolated_hickory | 0.59 | 0.71 | -0.12 | 0.53 | 0.89 | 0.62 | 0.75 | 1.49 | volume bias -25% |
| 05551700 | fox_river | 0.73 | 0.70 | 0.03 | 0.72 | 0.84 | 0.83 | 0.84 | 0.70 |  |
| 05528500 | des_plaines | 0.75 | 0.70 | 0.05 | 0.58 | 0.87 | 0.71 | 0.73 | 1.21 | volume bias -27% |
| 05527800 | des_plaines | 0.67 | 0.69 | -0.02 | 0.70 | 0.84 | 0.75 | 0.96 | 0.89 |  |
| 02334885 | atlanta | 0.63 | 0.68 | -0.05 | 0.61 | 0.84 | 0.66 | 0.88 | 1.72 | pinned: parFC(high) |
| 03362000 | indiana | 0.71 | 0.65 | 0.05 | 0.50 | 0.86 | 0.59 | 0.76 | 2.07 | volume bias -24% |
| 02146600 | charlotte | 0.61 | 0.48 | 0.13 | 0.59 | 0.70 | 0.77 | 1.17 | 2.33 |  |
| 02142900 | charlotte | 0.71 | 0.44 | 0.27 | 0.65 | 0.71 | 0.95 | 1.18 | 2.36 | train-test NSE gap 0.27 |

Training: 50 epochs, final loss 0.932 (min 0.889); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
