# Model B results (model_B_seed555555)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.72 | 0.75 | -0.02 | 0.78 | 0.87 | 0.86 | 0.98 | 1.14 |
| mean | 0.71 | 0.70 | 0.02 | 0.74 | 0.85 | 0.88 | 0.99 | 1.28 |
| p25 | 0.69 | 0.70 | -0.07 | 0.73 | 0.86 | 0.80 | 0.88 | 0.83 |
| p75 | 0.76 | 0.78 | 0.02 | 0.81 | 0.89 | 0.94 | 1.04 | 1.40 |
| min | 0.61 | 0.09 | -0.16 | 0.42 | 0.69 | 0.63 | 0.77 | 0.63 |
| max | 0.82 | 0.81 | 0.60 | 0.84 | 0.90 | 1.30 | 1.39 | 3.00 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.82 | 0.81 | 0.01 | 0.83 | 0.90 | 0.97 | 1.14 | 0.89 |  |
| 05528000 | des_plaines | 0.78 | 0.81 | -0.03 | 0.83 | 0.90 | 0.94 | 0.88 | 0.63 |  |
| 04087240 | root_river | 0.77 | 0.79 | -0.02 | 0.80 | 0.89 | 0.83 | 0.99 | 0.83 |  |
| 03362500 | indiana | 0.80 | 0.78 | 0.01 | 0.76 | 0.89 | 0.79 | 0.98 | 1.11 |  |
| 05539000 | isolated_hickory | 0.62 | 0.78 | -0.16 | 0.75 | 0.89 | 0.80 | 0.89 | 1.30 | pinned: parLP(high) |
| 03361850 | indiana | 0.69 | 0.77 | -0.08 | 0.73 | 0.89 | 0.76 | 0.96 | 1.40 |  |
| 05540060 | isolated_kress | 0.73 | 0.77 | -0.03 | 0.76 | 0.88 | 0.89 | 0.82 | 0.86 |  |
| 04087220 | root_river | 0.69 | 0.76 | -0.08 | 0.80 | 0.87 | 0.85 | 1.03 | 1.21 | pinned: parLP(high) |
| 05536255 | isolated_calumet | 0.64 | 0.75 | -0.11 | 0.74 | 0.87 | 0.79 | 1.08 | 1.38 | pinned: parLP(high) |
| 05527800 | des_plaines | 0.75 | 0.75 | 0.00 | 0.80 | 0.87 | 0.86 | 1.05 | 0.81 |  |
| 05529000 | des_plaines | 0.73 | 0.74 | -0.01 | 0.82 | 0.87 | 0.98 | 0.88 | 0.73 |  |
| 05551200 | fox_river | 0.68 | 0.74 | -0.06 | 0.84 | 0.87 | 0.94 | 0.94 | 0.97 |  |
| 05528500 | des_plaines | 0.76 | 0.72 | 0.04 | 0.64 | 0.87 | 0.75 | 0.77 | 1.17 | volume bias -23% |
| 02334885 | atlanta | 0.63 | 0.70 | -0.07 | 0.80 | 0.84 | 0.88 | 1.01 | 1.67 | pinned: parFC(high) |
| 03362000 | indiana | 0.71 | 0.68 | 0.03 | 0.55 | 0.86 | 0.63 | 0.80 | 1.98 | volume bias -20% |
| 05551700 | fox_river | 0.74 | 0.63 | 0.11 | 0.81 | 0.82 | 1.05 | 0.97 | 0.78 |  |
| 02146600 | charlotte | 0.61 | 0.46 | 0.14 | 0.61 | 0.70 | 0.85 | 1.21 | 2.37 | volume bias +21% |
| 02142900 | charlotte | 0.69 | 0.09 | 0.60 | 0.42 | 0.69 | 1.30 | 1.39 | 3.00 | volume bias +39%; train-test NSE gap 0.60 |

Training: 50 epochs, final loss 0.932 (min 0.885); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
