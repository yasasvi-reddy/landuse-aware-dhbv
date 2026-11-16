# Model Bs results (model_Bs_seed222222)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.71 | 0.73 | -0.01 | 0.81 | 0.87 | 0.98 | 1.07 | 1.20 |
| mean | 0.70 | 0.67 | 0.03 | 0.76 | 0.85 | 1.00 | 1.08 | 1.34 |
| p25 | 0.66 | 0.70 | -0.03 | 0.75 | 0.85 | 0.97 | 0.93 | 0.86 |
| p75 | 0.74 | 0.76 | 0.02 | 0.83 | 0.88 | 1.03 | 1.19 | 1.52 |
| min | 0.48 | 0.05 | -0.19 | 0.41 | 0.66 | 0.77 | 0.87 | 0.67 |
| max | 0.80 | 0.80 | 0.62 | 0.86 | 0.91 | 1.34 | 1.45 | 3.07 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.80 | 0.80 | -0.00 | 0.82 | 0.91 | 1.01 | 1.15 | 0.90 |  |
| 05539000 | isolated_hickory | 0.60 | 0.80 | -0.19 | 0.85 | 0.89 | 0.89 | 0.97 | 1.24 | pinned: parLP(high) |
| 05528000 | des_plaines | 0.74 | 0.78 | -0.03 | 0.86 | 0.89 | 0.99 | 0.91 | 0.67 |  |
| 04087240 | root_river | 0.77 | 0.77 | -0.00 | 0.82 | 0.88 | 0.96 | 1.13 | 0.86 |  |
| 03362500 | indiana | 0.79 | 0.76 | 0.03 | 0.81 | 0.88 | 0.97 | 1.14 | 1.16 |  |
| 05540060 | isolated_kress | 0.74 | 0.76 | -0.02 | 0.83 | 0.89 | 1.02 | 0.87 | 0.87 |  |
| 05529000 | des_plaines | 0.70 | 0.74 | -0.04 | 0.83 | 0.88 | 0.99 | 0.88 | 0.73 |  |
| 05536255 | isolated_calumet | 0.67 | 0.74 | -0.08 | 0.74 | 0.87 | 0.97 | 1.23 | 1.41 | volume bias +23%; pinned: parLP(high) |
| 05527800 | des_plaines | 0.73 | 0.73 | -0.00 | 0.78 | 0.87 | 0.98 | 1.17 | 0.83 |  |
| 05551700 | fox_river | 0.77 | 0.72 | 0.05 | 0.85 | 0.86 | 0.98 | 0.96 | 0.68 |  |
| 03361850 | indiana | 0.69 | 0.72 | -0.02 | 0.76 | 0.87 | 1.05 | 1.19 | 1.55 |  |
| 05551200 | fox_river | 0.70 | 0.72 | -0.02 | 0.86 | 0.86 | 1.04 | 1.01 | 1.02 |  |
| 03362000 | indiana | 0.73 | 0.71 | 0.02 | 0.79 | 0.85 | 0.86 | 0.97 | 1.88 |  |
| 02334885 | atlanta | 0.62 | 0.70 | -0.09 | 0.70 | 0.84 | 0.77 | 0.90 | 1.65 |  |
| 05528500 | des_plaines | 0.73 | 0.69 | 0.04 | 0.81 | 0.84 | 0.98 | 0.89 | 1.24 | pinned: parLP(high) |
| 04087220 | root_river | 0.66 | 0.67 | -0.01 | 0.75 | 0.85 | 1.06 | 1.20 | 1.42 | pinned: parLP(high) |
| 02146600 | charlotte | 0.48 | 0.17 | 0.31 | 0.42 | 0.66 | 1.17 | 1.45 | 2.94 | volume bias +45%; train-test NSE gap 0.31 |
| 02142900 | charlotte | 0.66 | 0.05 | 0.62 | 0.41 | 0.69 | 1.34 | 1.37 | 3.07 | volume bias +37%; train-test NSE gap 0.62 |

Training: 50 epochs, final loss 0.901 (min 0.882); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
