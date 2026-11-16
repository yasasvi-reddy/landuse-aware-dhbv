# Model Bs results (model_Bs_seed333333)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.70 | 0.73 | -0.02 | 0.79 | 0.86 | 0.94 | 1.05 | 1.22 |
| mean | 0.69 | 0.70 | -0.00 | 0.77 | 0.85 | 0.95 | 1.06 | 1.28 |
| p25 | 0.66 | 0.68 | -0.06 | 0.75 | 0.85 | 0.93 | 0.93 | 0.89 |
| p75 | 0.73 | 0.75 | 0.02 | 0.82 | 0.87 | 1.02 | 1.17 | 1.47 |
| min | 0.60 | 0.41 | -0.21 | 0.58 | 0.70 | 0.66 | 0.86 | 0.65 |
| max | 0.82 | 0.83 | 0.30 | 0.87 | 0.92 | 1.07 | 1.28 | 2.46 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.82 | 0.83 | -0.01 | 0.82 | 0.92 | 0.93 | 1.14 | 0.83 |  |
| 05539000 | isolated_hickory | 0.60 | 0.81 | -0.21 | 0.80 | 0.90 | 0.83 | 0.93 | 1.20 | pinned: parLP(high) |
| 05540060 | isolated_kress | 0.75 | 0.76 | -0.02 | 0.80 | 0.88 | 0.94 | 0.86 | 0.87 |  |
| 04087220 | root_river | 0.69 | 0.75 | -0.06 | 0.84 | 0.87 | 0.95 | 1.08 | 1.23 | pinned: parLP(high) |
| 05536255 | isolated_calumet | 0.67 | 0.75 | -0.08 | 0.75 | 0.87 | 0.93 | 1.21 | 1.38 | volume bias +21%; pinned: parLP(high) |
| 05551700 | fox_river | 0.77 | 0.74 | 0.02 | 0.87 | 0.87 | 1.02 | 1.01 | 0.65 |  |
| 05551200 | fox_river | 0.71 | 0.74 | -0.03 | 0.83 | 0.86 | 0.91 | 0.95 | 0.97 |  |
| 03361850 | indiana | 0.72 | 0.74 | -0.02 | 0.81 | 0.87 | 1.00 | 1.14 | 1.50 |  |
| 05528000 | des_plaines | 0.67 | 0.73 | -0.06 | 0.86 | 0.87 | 1.05 | 0.97 | 0.73 |  |
| 03362000 | indiana | 0.74 | 0.73 | 0.01 | 0.78 | 0.85 | 0.85 | 0.96 | 1.84 |  |
| 04087240 | root_river | 0.66 | 0.72 | -0.05 | 0.78 | 0.86 | 1.02 | 1.17 | 0.96 |  |
| 03362500 | indiana | 0.74 | 0.71 | 0.04 | 0.78 | 0.86 | 1.01 | 1.17 | 1.29 |  |
| 05529000 | des_plaines | 0.63 | 0.69 | -0.06 | 0.82 | 0.86 | 1.07 | 0.92 | 0.80 |  |
| 05528500 | des_plaines | 0.73 | 0.68 | 0.05 | 0.77 | 0.84 | 0.94 | 0.86 | 1.25 | pinned: parLP(high) |
| 02334885 | atlanta | 0.62 | 0.68 | -0.06 | 0.62 | 0.85 | 0.66 | 0.91 | 1.71 |  |
| 05527800 | des_plaines | 0.66 | 0.64 | 0.02 | 0.70 | 0.84 | 1.04 | 1.24 | 0.97 | volume bias +24% |
| 02146600 | charlotte | 0.60 | 0.42 | 0.18 | 0.58 | 0.70 | 0.93 | 1.28 | 2.46 | volume bias +28% |
| 02142900 | charlotte | 0.72 | 0.41 | 0.30 | 0.64 | 0.72 | 1.04 | 1.22 | 2.41 | volume bias +22%; train-test NSE gap 0.30 |

Training: 50 epochs, final loss 0.913 (min 0.887); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
