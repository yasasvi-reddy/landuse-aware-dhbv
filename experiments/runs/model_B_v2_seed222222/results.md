# Model B results (model_B_v2_seed222222)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.73 | 0.70 | 0.03 | 0.78 | 0.87 | 1.05 | 1.10 | 1.22 |
| mean | 0.73 | 0.64 | 0.09 | 0.75 | 0.85 | 1.07 | 1.11 | 1.39 |
| p25 | 0.70 | 0.64 | 0.00 | 0.73 | 0.85 | 1.01 | 1.00 | 0.90 |
| p75 | 0.77 | 0.73 | 0.09 | 0.81 | 0.88 | 1.12 | 1.19 | 1.54 |
| min | 0.62 | -0.05 | -0.09 | 0.31 | 0.69 | 0.86 | 0.88 | 0.69 |
| max | 0.79 | 0.78 | 0.76 | 0.85 | 0.89 | 1.42 | 1.46 | 3.22 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 04087240 | root_river | 0.79 | 0.78 | 0.01 | 0.84 | 0.89 | 0.97 | 1.10 | 0.85 |  |
| 05528000 | des_plaines | 0.76 | 0.77 | -0.00 | 0.85 | 0.89 | 1.05 | 0.91 | 0.69 |  |
| 05527800 | des_plaines | 0.77 | 0.75 | 0.02 | 0.83 | 0.88 | 1.00 | 1.12 | 0.81 |  |
| 03362500 | indiana | 0.79 | 0.74 | 0.05 | 0.79 | 0.87 | 0.97 | 1.16 | 1.21 |  |
| 05539000 | isolated_hickory | 0.64 | 0.74 | -0.09 | 0.85 | 0.88 | 1.05 | 1.08 | 1.41 | pinned: parLP(high) |
| 03362000 | indiana | 0.75 | 0.72 | 0.03 | 0.79 | 0.85 | 0.86 | 0.98 | 1.86 |  |
| 03361850 | indiana | 0.72 | 0.72 | 0.01 | 0.77 | 0.87 | 1.03 | 1.19 | 1.55 | pinned: parLP(high) |
| 05529000 | des_plaines | 0.71 | 0.72 | -0.00 | 0.82 | 0.88 | 1.07 | 0.89 | 0.77 |  |
| 05536255 | isolated_calumet | 0.70 | 0.71 | -0.01 | 0.66 | 0.87 | 1.05 | 1.31 | 1.50 | volume bias +31%; pinned: parLP(high) |
| 02337000 | atlanta | 0.79 | 0.70 | 0.09 | 0.73 | 0.88 | 1.13 | 1.21 | 1.11 | volume bias +21% |
| 04087220 | root_river | 0.70 | 0.69 | 0.00 | 0.76 | 0.86 | 1.03 | 1.18 | 1.38 | pinned: parLP(high) |
| 05528500 | des_plaines | 0.76 | 0.69 | 0.07 | 0.80 | 0.84 | 0.96 | 0.88 | 1.22 | pinned: parLP(high) |
| 05540060 | isolated_kress | 0.75 | 0.67 | 0.08 | 0.77 | 0.88 | 1.19 | 0.98 | 1.02 |  |
| 02334885 | atlanta | 0.63 | 0.63 | 0.01 | 0.81 | 0.82 | 1.04 | 1.06 | 1.85 |  |
| 05551200 | fox_river | 0.72 | 0.59 | 0.13 | 0.73 | 0.85 | 1.20 | 1.10 | 1.21 |  |
| 05551700 | fox_river | 0.77 | 0.58 | 0.19 | 0.75 | 0.84 | 1.18 | 1.06 | 0.83 |  |
| 02146600 | charlotte | 0.62 | 0.36 | 0.26 | 0.56 | 0.69 | 1.02 | 1.32 | 2.59 | volume bias +32%; train-test NSE gap 0.26 |
| 02142900 | charlotte | 0.70 | -0.05 | 0.76 | 0.31 | 0.70 | 1.42 | 1.46 | 3.22 | test NSE < 0; volume bias +46%; train-test NSE gap 0.76 |

Training: 50 epochs, final loss 0.901 (min 0.863); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
