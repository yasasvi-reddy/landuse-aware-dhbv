# Model Bt results (model_Bt_v2_seed222222)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.74 | 0.74 | 0.02 | 0.79 | 0.87 | 0.92 | 1.06 | 1.11 |
| mean | 0.74 | 0.70 | 0.03 | 0.76 | 0.86 | 0.95 | 1.04 | 1.25 |
| p25 | 0.71 | 0.66 | -0.06 | 0.72 | 0.85 | 0.85 | 0.95 | 0.87 |
| p75 | 0.78 | 0.79 | 0.12 | 0.82 | 0.89 | 1.06 | 1.11 | 1.36 |
| min | 0.63 | 0.41 | -0.16 | 0.60 | 0.70 | 0.75 | 0.78 | 0.76 |
| max | 0.82 | 0.82 | 0.30 | 0.85 | 0.91 | 1.18 | 1.29 | 2.42 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 05540060 | isolated_kress | 0.76 | 0.82 | -0.06 | 0.85 | 0.91 | 0.97 | 0.89 | 0.76 | pinned: parLP(high) |
| 05539000 | isolated_hickory | 0.65 | 0.82 | -0.16 | 0.82 | 0.90 | 0.85 | 0.98 | 1.18 | pinned: parLP(high) |
| 03362500 | indiana | 0.81 | 0.80 | 0.01 | 0.82 | 0.89 | 0.88 | 1.08 | 1.08 | pinned: parLP(high) |
| 03361850 | indiana | 0.74 | 0.79 | -0.06 | 0.81 | 0.89 | 0.87 | 1.10 | 1.32 | pinned: parLP(high) |
| 04087240 | root_river | 0.80 | 0.79 | 0.01 | 0.85 | 0.89 | 0.91 | 1.03 | 0.83 | pinned: parLP(high) |
| 04087220 | root_river | 0.72 | 0.79 | -0.07 | 0.80 | 0.89 | 0.84 | 1.05 | 1.15 | pinned: parLP(high) |
| 05536255 | isolated_calumet | 0.68 | 0.75 | -0.07 | 0.68 | 0.88 | 0.93 | 1.29 | 1.38 | volume bias +29%; pinned: parLP(high) |
| 05528500 | des_plaines | 0.78 | 0.74 | 0.04 | 0.68 | 0.87 | 0.80 | 0.78 | 1.12 | volume bias -22%; pinned: parLP(high) |
| 05551200 | fox_river | 0.72 | 0.74 | -0.02 | 0.85 | 0.88 | 1.07 | 1.06 | 0.97 | pinned: parLP(high) |
| 03362000 | indiana | 0.75 | 0.73 | 0.02 | 0.71 | 0.86 | 0.75 | 0.94 | 1.82 | pinned: parLP(high) |
| 02334885 | atlanta | 0.64 | 0.71 | -0.07 | 0.81 | 0.84 | 0.89 | 1.00 | 1.63 | pinned: parLP(high) |
| 02337000 | atlanta | 0.82 | 0.71 | 0.11 | 0.76 | 0.87 | 1.08 | 1.18 | 1.10 | pinned: parLP(high) |
| 05527800 | des_plaines | 0.78 | 0.66 | 0.12 | 0.80 | 0.84 | 1.01 | 1.11 | 0.93 |  |
| 05528000 | des_plaines | 0.78 | 0.65 | 0.13 | 0.79 | 0.85 | 1.07 | 0.87 | 0.84 |  |
| 05529000 | des_plaines | 0.72 | 0.65 | 0.07 | 0.77 | 0.85 | 1.09 | 0.85 | 0.85 |  |
| 05551700 | fox_river | 0.77 | 0.63 | 0.14 | 0.76 | 0.86 | 1.18 | 1.06 | 0.78 | pinned: parLP(high) |
| 02146600 | charlotte | 0.63 | 0.48 | 0.15 | 0.60 | 0.70 | 0.79 | 1.17 | 2.33 | pinned: parLP(high) |
| 02142900 | charlotte | 0.71 | 0.41 | 0.30 | 0.62 | 0.72 | 1.03 | 1.24 | 2.42 | volume bias +24%; train-test NSE gap 0.30; pinned: parLP(high) |

Training: 50 epochs, final loss 0.900 (min 0.857); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
