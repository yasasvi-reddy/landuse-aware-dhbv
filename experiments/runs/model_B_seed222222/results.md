# Model B results (model_B_seed222222)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.70 | 0.61 | 0.08 | 0.68 | 0.85 | 1.15 | 1.15 | 1.38 |
| mean | 0.70 | 0.54 | 0.16 | 0.67 | 0.83 | 1.16 | 1.17 | 1.57 |
| p25 | 0.68 | 0.49 | 0.03 | 0.63 | 0.82 | 1.06 | 1.07 | 1.00 |
| p75 | 0.74 | 0.69 | 0.20 | 0.80 | 0.87 | 1.21 | 1.26 | 1.79 |
| min | 0.59 | -0.35 | -0.02 | 0.14 | 0.68 | 0.96 | 0.90 | 0.70 |
| max | 0.79 | 0.76 | 1.05 | 0.85 | 0.89 | 1.57 | 1.56 | 3.65 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 05528000 | des_plaines | 0.74 | 0.76 | -0.02 | 0.85 | 0.89 | 1.05 | 0.91 | 0.70 |  |
| 05527800 | des_plaines | 0.75 | 0.73 | 0.02 | 0.80 | 0.87 | 1.04 | 1.14 | 0.84 |  |
| 03362500 | indiana | 0.77 | 0.72 | 0.05 | 0.76 | 0.87 | 1.01 | 1.20 | 1.26 | volume bias +20% |
| 04087240 | root_river | 0.73 | 0.72 | 0.01 | 0.79 | 0.87 | 1.05 | 1.16 | 0.95 |  |
| 05529000 | des_plaines | 0.68 | 0.69 | -0.01 | 0.81 | 0.87 | 1.10 | 0.90 | 0.80 |  |
| 03362000 | indiana | 0.71 | 0.68 | 0.03 | 0.82 | 0.83 | 0.96 | 1.06 | 1.99 | pinned: parLP(high) |
| 02337000 | atlanta | 0.79 | 0.68 | 0.11 | 0.68 | 0.89 | 1.19 | 1.24 | 1.16 | volume bias +24% |
| 03361850 | indiana | 0.68 | 0.62 | 0.06 | 0.66 | 0.85 | 1.13 | 1.27 | 1.79 | volume bias +27%; pinned: parLP(high) |
| 05528500 | des_plaines | 0.69 | 0.61 | 0.08 | 0.80 | 0.82 | 1.07 | 0.94 | 1.37 | pinned: parLP(high) |
| 05536255 | isolated_calumet | 0.69 | 0.61 | 0.08 | 0.54 | 0.86 | 1.18 | 1.40 | 1.74 | volume bias +40%; pinned: parLP(high) |
| 05539000 | isolated_hickory | 0.62 | 0.58 | 0.04 | 0.69 | 0.85 | 1.22 | 1.17 | 1.79 | pinned: parLP(high) |
| 04087220 | root_river | 0.65 | 0.56 | 0.09 | 0.62 | 0.83 | 1.18 | 1.29 | 1.65 | volume bias +29%; pinned: parLP(high) |
| 02334885 | atlanta | 0.63 | 0.53 | 0.10 | 0.71 | 0.81 | 1.15 | 1.15 | 2.08 |  |
| 05551700 | fox_river | 0.75 | 0.48 | 0.27 | 0.68 | 0.82 | 1.25 | 1.09 | 0.93 | train-test NSE gap 0.27 |
| 05551200 | fox_river | 0.71 | 0.47 | 0.23 | 0.63 | 0.83 | 1.29 | 1.15 | 1.38 | train-test NSE gap 0.23 |
| 05540060 | isolated_kress | 0.71 | 0.47 | 0.24 | 0.61 | 0.85 | 1.36 | 1.07 | 1.30 | train-test NSE gap 0.24 |
| 02146600 | charlotte | 0.59 | 0.21 | 0.38 | 0.42 | 0.68 | 1.15 | 1.45 | 2.87 | volume bias +45%; train-test NSE gap 0.38 |
| 02142900 | charlotte | 0.70 | -0.35 | 1.05 | 0.14 | 0.69 | 1.57 | 1.56 | 3.65 | test NSE < 0; volume bias +56%; train-test NSE gap 1.05 |

Training: 50 epochs, final loss 0.896 (min 0.864); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
