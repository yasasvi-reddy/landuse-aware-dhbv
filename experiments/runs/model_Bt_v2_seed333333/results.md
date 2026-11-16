# Model Bt results (model_Bt_v2_seed333333)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.72 | 0.69 | 0.02 | 0.78 | 0.85 | 0.99 | 1.08 | 1.29 |
| mean | 0.71 | 0.63 | 0.08 | 0.75 | 0.83 | 1.03 | 1.10 | 1.40 |
| p25 | 0.68 | 0.57 | -0.02 | 0.74 | 0.83 | 0.96 | 1.01 | 0.97 |
| p75 | 0.75 | 0.73 | 0.17 | 0.82 | 0.87 | 1.12 | 1.17 | 1.53 |
| min | 0.59 | 0.13 | -0.12 | 0.46 | 0.66 | 0.84 | 0.88 | 0.74 |
| max | 0.82 | 0.80 | 0.56 | 0.87 | 0.90 | 1.27 | 1.35 | 2.93 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 05540060 | isolated_kress | 0.74 | 0.80 | -0.06 | 0.86 | 0.90 | 0.97 | 0.91 | 0.79 | pinned: parLP(high) |
| 05539000 | isolated_hickory | 0.64 | 0.75 | -0.12 | 0.85 | 0.87 | 0.97 | 1.07 | 1.37 | pinned: parLP(high) |
| 05551200 | fox_river | 0.72 | 0.74 | -0.02 | 0.87 | 0.88 | 1.04 | 1.04 | 0.96 | pinned: parLP(high) |
| 03361850 | indiana | 0.72 | 0.74 | -0.02 | 0.79 | 0.87 | 0.97 | 1.17 | 1.48 | pinned: parLP(high) |
| 04087240 | root_river | 0.74 | 0.73 | 0.01 | 0.83 | 0.86 | 0.95 | 1.08 | 0.93 | pinned: parLP(high) |
| 03362500 | indiana | 0.77 | 0.73 | 0.04 | 0.80 | 0.86 | 0.96 | 1.14 | 1.23 | pinned: parLP(high) |
| 04087220 | root_river | 0.70 | 0.72 | -0.02 | 0.78 | 0.86 | 0.96 | 1.16 | 1.32 | pinned: parLP(high) |
| 03362000 | indiana | 0.73 | 0.72 | 0.01 | 0.78 | 0.85 | 0.84 | 1.01 | 1.86 | pinned: parLP(high) |
| 05536255 | isolated_calumet | 0.68 | 0.69 | -0.01 | 0.64 | 0.85 | 1.01 | 1.33 | 1.55 | volume bias +33%; pinned: parLP(high) |
| 02334885 | atlanta | 0.63 | 0.68 | -0.05 | 0.83 | 0.84 | 0.97 | 1.03 | 1.70 | pinned: parLP(high) |
| 05528500 | des_plaines | 0.75 | 0.67 | 0.07 | 0.78 | 0.83 | 0.94 | 0.88 | 1.26 | pinned: parLP(high) |
| 05551700 | fox_river | 0.76 | 0.67 | 0.09 | 0.79 | 0.87 | 1.14 | 1.08 | 0.74 |  |
| 05529000 | des_plaines | 0.67 | 0.58 | 0.09 | 0.75 | 0.83 | 1.14 | 0.88 | 0.93 |  |
| 02337000 | atlanta | 0.82 | 0.57 | 0.25 | 0.63 | 0.85 | 1.22 | 1.27 | 1.33 | volume bias +27%; train-test NSE gap 0.25 |
| 05527800 | des_plaines | 0.76 | 0.55 | 0.21 | 0.74 | 0.80 | 1.06 | 1.15 | 1.07 | train-test NSE gap 0.21 |
| 05528000 | des_plaines | 0.72 | 0.53 | 0.19 | 0.74 | 0.81 | 1.13 | 0.90 | 0.97 |  |
| 02146600 | charlotte | 0.59 | 0.29 | 0.29 | 0.54 | 0.66 | 1.03 | 1.32 | 2.72 | volume bias +32%; train-test NSE gap 0.29; pinned: parLP(high) |
| 02142900 | charlotte | 0.69 | 0.13 | 0.56 | 0.46 | 0.69 | 1.27 | 1.35 | 2.93 | volume bias +35%; train-test NSE gap 0.56 |

Training: 50 epochs, final loss 0.887 (min 0.871); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
