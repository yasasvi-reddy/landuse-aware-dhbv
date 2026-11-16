# Model B results (model_B_seed333333)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.73 | 0.72 | 0.03 | 0.78 | 0.87 | 1.03 | 1.10 | 1.18 |
| mean | 0.73 | 0.66 | 0.07 | 0.76 | 0.85 | 1.05 | 1.10 | 1.34 |
| p25 | 0.69 | 0.66 | -0.01 | 0.74 | 0.85 | 0.97 | 1.01 | 0.92 |
| p75 | 0.76 | 0.74 | 0.07 | 0.82 | 0.87 | 1.11 | 1.20 | 1.49 |
| min | 0.61 | 0.13 | -0.10 | 0.43 | 0.70 | 0.88 | 0.82 | 0.71 |
| max | 0.81 | 0.76 | 0.57 | 0.86 | 0.90 | 1.29 | 1.39 | 2.93 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 05539000 | isolated_hickory | 0.66 | 0.76 | -0.10 | 0.86 | 0.89 | 1.05 | 1.07 | 1.35 | pinned: parLP(high) |
| 04087220 | root_river | 0.70 | 0.75 | -0.05 | 0.84 | 0.87 | 0.97 | 1.09 | 1.23 | pinned: parLP(high) |
| 05528000 | des_plaines | 0.74 | 0.75 | -0.02 | 0.86 | 0.88 | 1.04 | 0.94 | 0.71 |  |
| 03362500 | indiana | 0.81 | 0.75 | 0.06 | 0.80 | 0.87 | 0.97 | 1.16 | 1.19 |  |
| 02337000 | atlanta | 0.81 | 0.74 | 0.07 | 0.74 | 0.90 | 1.11 | 1.21 | 1.03 | volume bias +21% |
| 05540060 | isolated_kress | 0.76 | 0.74 | 0.02 | 0.83 | 0.89 | 1.11 | 0.93 | 0.90 |  |
| 05536255 | isolated_calumet | 0.69 | 0.74 | -0.05 | 0.72 | 0.87 | 0.98 | 1.25 | 1.41 | volume bias +25%; pinned: parLP(high) |
| 03361850 | indiana | 0.75 | 0.73 | 0.02 | 0.78 | 0.87 | 1.02 | 1.18 | 1.52 | pinned: parLP(high) |
| 05528500 | des_plaines | 0.77 | 0.72 | 0.05 | 0.75 | 0.86 | 0.90 | 0.82 | 1.17 | pinned: parLP(high) |
| 04087240 | root_river | 0.74 | 0.72 | 0.03 | 0.78 | 0.87 | 1.05 | 1.18 | 0.96 |  |
| 03362000 | indiana | 0.76 | 0.72 | 0.04 | 0.81 | 0.85 | 0.88 | 0.99 | 1.87 |  |
| 05527800 | des_plaines | 0.73 | 0.70 | 0.03 | 0.74 | 0.86 | 1.02 | 1.22 | 0.89 | volume bias +22% |
| 02334885 | atlanta | 0.64 | 0.67 | -0.04 | 0.83 | 0.84 | 1.01 | 1.05 | 1.73 |  |
| 05529000 | des_plaines | 0.69 | 0.65 | 0.03 | 0.80 | 0.85 | 1.11 | 0.91 | 0.85 |  |
| 05551200 | fox_river | 0.73 | 0.64 | 0.09 | 0.75 | 0.87 | 1.19 | 1.09 | 1.14 |  |
| 05551700 | fox_river | 0.79 | 0.50 | 0.29 | 0.67 | 0.83 | 1.27 | 1.11 | 0.91 | train-test NSE gap 0.29 |
| 02146600 | charlotte | 0.61 | 0.44 | 0.17 | 0.62 | 0.70 | 0.90 | 1.21 | 2.41 | volume bias +21% |
| 02142900 | charlotte | 0.69 | 0.13 | 0.57 | 0.43 | 0.70 | 1.29 | 1.39 | 2.93 | volume bias +39%; train-test NSE gap 0.57 |

Training: 50 epochs, final loss 0.893 (min 0.884); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
