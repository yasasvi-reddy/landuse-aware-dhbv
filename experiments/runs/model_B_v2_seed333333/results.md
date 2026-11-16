# Model B results (model_B_v2_seed333333)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.73 | 0.72 | 0.04 | 0.80 | 0.87 | 1.00 | 1.07 | 1.17 |
| mean | 0.71 | 0.68 | 0.04 | 0.77 | 0.85 | 1.00 | 1.06 | 1.30 |
| p25 | 0.66 | 0.68 | -0.01 | 0.75 | 0.84 | 0.89 | 0.96 | 0.92 |
| p75 | 0.75 | 0.76 | 0.05 | 0.82 | 0.88 | 1.07 | 1.14 | 1.42 |
| min | 0.57 | 0.29 | -0.16 | 0.56 | 0.71 | 0.75 | 0.77 | 0.76 |
| max | 0.81 | 0.80 | 0.36 | 0.89 | 0.90 | 1.26 | 1.28 | 2.65 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 05539000 | isolated_hickory | 0.65 | 0.80 | -0.16 | 0.89 | 0.90 | 0.97 | 1.01 | 1.23 | pinned: parLP(high) |
| 04087220 | root_river | 0.67 | 0.78 | -0.10 | 0.82 | 0.88 | 0.86 | 1.00 | 1.18 | pinned: parLP(high) |
| 05540060 | isolated_kress | 0.76 | 0.77 | -0.02 | 0.83 | 0.89 | 1.02 | 0.87 | 0.85 |  |
| 03362500 | indiana | 0.81 | 0.76 | 0.05 | 0.81 | 0.88 | 0.96 | 1.15 | 1.16 |  |
| 02337000 | atlanta | 0.81 | 0.76 | 0.05 | 0.77 | 0.90 | 1.07 | 1.19 | 0.99 |  |
| 05536255 | isolated_calumet | 0.68 | 0.76 | -0.08 | 0.76 | 0.87 | 0.88 | 1.17 | 1.36 | pinned: parLP(high) |
| 03361850 | indiana | 0.75 | 0.75 | -0.00 | 0.81 | 0.88 | 0.98 | 1.14 | 1.45 | pinned: parLP(high) |
| 04087240 | root_river | 0.75 | 0.73 | 0.01 | 0.82 | 0.87 | 1.03 | 1.13 | 0.93 |  |
| 03362000 | indiana | 0.76 | 0.73 | 0.04 | 0.79 | 0.85 | 0.86 | 0.95 | 1.83 |  |
| 05528000 | des_plaines | 0.72 | 0.72 | 0.00 | 0.84 | 0.87 | 1.07 | 0.95 | 0.76 |  |
| 05528500 | des_plaines | 0.75 | 0.71 | 0.04 | 0.67 | 0.85 | 0.82 | 0.77 | 1.19 | volume bias -23%; pinned: parLP(high) |
| 05551200 | fox_river | 0.73 | 0.69 | 0.04 | 0.81 | 0.87 | 1.13 | 1.04 | 1.06 |  |
| 02334885 | atlanta | 0.63 | 0.69 | -0.06 | 0.83 | 0.84 | 0.94 | 1.02 | 1.68 |  |
| 05527800 | des_plaines | 0.73 | 0.67 | 0.05 | 0.74 | 0.85 | 1.04 | 1.21 | 0.92 | volume bias +21% |
| 05529000 | des_plaines | 0.65 | 0.60 | 0.06 | 0.76 | 0.84 | 1.16 | 0.94 | 0.91 |  |
| 02146600 | charlotte | 0.57 | 0.50 | 0.07 | 0.60 | 0.71 | 0.75 | 1.10 | 2.29 |  |
| 05551700 | fox_river | 0.77 | 0.49 | 0.28 | 0.67 | 0.83 | 1.26 | 1.10 | 0.91 | train-test NSE gap 0.28 |
| 02142900 | charlotte | 0.65 | 0.29 | 0.36 | 0.56 | 0.71 | 1.17 | 1.28 | 2.65 | volume bias +28%; train-test NSE gap 0.36 |

Training: 50 epochs, final loss 0.885 (min 0.884); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
