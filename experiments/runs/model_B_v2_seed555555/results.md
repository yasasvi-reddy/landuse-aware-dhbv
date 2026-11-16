# Model B results (model_B_v2_seed555555)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.72 | 0.75 | -0.02 | 0.77 | 0.87 | 0.87 | 0.99 | 1.13 |
| mean | 0.71 | 0.69 | 0.03 | 0.74 | 0.85 | 0.90 | 1.00 | 1.30 |
| p25 | 0.68 | 0.68 | -0.05 | 0.75 | 0.84 | 0.81 | 0.89 | 0.88 |
| p75 | 0.74 | 0.78 | 0.03 | 0.81 | 0.89 | 0.96 | 1.05 | 1.36 |
| min | 0.61 | 0.03 | -0.17 | 0.36 | 0.68 | 0.67 | 0.77 | 0.66 |
| max | 0.83 | 0.80 | 0.67 | 0.86 | 0.91 | 1.31 | 1.45 | 3.10 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.83 | 0.80 | 0.02 | 0.81 | 0.91 | 1.01 | 1.16 | 0.90 |  |
| 05528000 | des_plaines | 0.76 | 0.79 | -0.03 | 0.84 | 0.89 | 0.95 | 0.90 | 0.66 |  |
| 03362500 | indiana | 0.80 | 0.79 | 0.02 | 0.77 | 0.89 | 0.80 | 0.99 | 1.10 |  |
| 03361850 | indiana | 0.72 | 0.78 | -0.06 | 0.77 | 0.89 | 0.80 | 1.00 | 1.36 | pinned: parLP(high) |
| 05539000 | isolated_hickory | 0.61 | 0.78 | -0.17 | 0.75 | 0.89 | 0.81 | 0.88 | 1.28 | pinned: parLP(high) |
| 05540060 | isolated_kress | 0.74 | 0.77 | -0.03 | 0.77 | 0.88 | 0.90 | 0.82 | 0.86 |  |
| 04087220 | root_river | 0.69 | 0.76 | -0.07 | 0.81 | 0.87 | 0.85 | 1.03 | 1.21 | pinned: parLP(high) |
| 04087240 | root_river | 0.73 | 0.76 | -0.03 | 0.79 | 0.87 | 0.83 | 0.98 | 0.88 |  |
| 05536255 | isolated_calumet | 0.65 | 0.76 | -0.11 | 0.75 | 0.87 | 0.82 | 1.11 | 1.36 | pinned: parLP(high) |
| 05551200 | fox_river | 0.70 | 0.74 | -0.05 | 0.86 | 0.87 | 0.97 | 0.97 | 0.97 |  |
| 05529000 | des_plaines | 0.72 | 0.73 | -0.01 | 0.82 | 0.87 | 0.98 | 0.87 | 0.75 |  |
| 05528500 | des_plaines | 0.76 | 0.72 | 0.04 | 0.64 | 0.87 | 0.76 | 0.77 | 1.17 | volume bias -23%; pinned: parLP(high) |
| 03362000 | indiana | 0.74 | 0.71 | 0.03 | 0.61 | 0.87 | 0.67 | 0.83 | 1.91 |  |
| 02334885 | atlanta | 0.63 | 0.68 | -0.04 | 0.80 | 0.83 | 0.91 | 1.03 | 1.72 |  |
| 05527800 | des_plaines | 0.68 | 0.67 | 0.01 | 0.75 | 0.82 | 0.84 | 1.05 | 0.93 |  |
| 05551700 | fox_river | 0.74 | 0.63 | 0.10 | 0.82 | 0.83 | 1.05 | 0.97 | 0.78 |  |
| 02146600 | charlotte | 0.62 | 0.43 | 0.19 | 0.57 | 0.69 | 0.88 | 1.27 | 2.44 | volume bias +27% |
| 02142900 | charlotte | 0.70 | 0.03 | 0.67 | 0.36 | 0.68 | 1.31 | 1.45 | 3.10 | volume bias +45%; train-test NSE gap 0.67 |

Training: 50 epochs, final loss 0.926 (min 0.887); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
