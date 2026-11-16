# Model Bt results (model_Bt_v2_seed111111)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.76 | 0.76 | 0.02 | 0.76 | 0.88 | 0.84 | 1.01 | 1.13 |
| mean | 0.74 | 0.73 | 0.01 | 0.74 | 0.86 | 0.84 | 1.00 | 1.22 |
| p25 | 0.71 | 0.73 | -0.05 | 0.72 | 0.87 | 0.78 | 0.91 | 0.83 |
| p75 | 0.79 | 0.78 | 0.03 | 0.80 | 0.89 | 0.88 | 1.07 | 1.36 |
| min | 0.61 | 0.47 | -0.11 | 0.58 | 0.69 | 0.70 | 0.76 | 0.62 |
| max | 0.83 | 0.81 | 0.23 | 0.88 | 0.91 | 1.05 | 1.19 | 2.35 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 05540060 | isolated_kress | 0.76 | 0.81 | -0.06 | 0.74 | 0.91 | 0.82 | 0.84 | 0.77 | pinned: parLP(high) |
| 02337000 | atlanta | 0.83 | 0.81 | 0.02 | 0.81 | 0.91 | 1.00 | 1.16 | 0.88 | pinned: parLP(high) |
| 03362500 | indiana | 0.82 | 0.79 | 0.03 | 0.80 | 0.89 | 0.84 | 1.06 | 1.09 | pinned: parLP(high) |
| 03361850 | indiana | 0.75 | 0.79 | -0.04 | 0.80 | 0.89 | 0.85 | 1.07 | 1.34 | pinned: parLP(high) |
| 05551200 | fox_river | 0.72 | 0.78 | -0.06 | 0.82 | 0.88 | 0.87 | 0.95 | 0.89 | pinned: parLP(high) |
| 04087240 | root_river | 0.79 | 0.77 | 0.02 | 0.76 | 0.88 | 0.80 | 1.00 | 0.86 | pinned: parLP(high) |
| 05528000 | des_plaines | 0.79 | 0.77 | 0.02 | 0.79 | 0.89 | 0.93 | 0.84 | 0.69 |  |
| 05551700 | fox_river | 0.78 | 0.77 | 0.01 | 0.88 | 0.89 | 1.05 | 1.02 | 0.62 | pinned: parLP(high) |
| 05539000 | isolated_hickory | 0.66 | 0.76 | -0.11 | 0.73 | 0.88 | 0.76 | 0.95 | 1.35 | pinned: parLP(high) |
| 05536255 | isolated_calumet | 0.69 | 0.76 | -0.06 | 0.72 | 0.87 | 0.84 | 1.19 | 1.37 | pinned: parLP(high) |
| 05529000 | des_plaines | 0.73 | 0.76 | -0.02 | 0.77 | 0.89 | 0.93 | 0.81 | 0.71 | pinned: parLP(high) |
| 05527800 | des_plaines | 0.76 | 0.74 | 0.02 | 0.80 | 0.86 | 0.88 | 1.08 | 0.82 |  |
| 04087220 | root_river | 0.72 | 0.74 | -0.01 | 0.72 | 0.87 | 0.76 | 1.03 | 1.27 | pinned: parLP(high) |
| 03362000 | indiana | 0.77 | 0.72 | 0.04 | 0.67 | 0.87 | 0.71 | 0.90 | 1.85 | pinned: parLP(high) |
| 02334885 | atlanta | 0.64 | 0.72 | -0.08 | 0.75 | 0.85 | 0.81 | 0.95 | 1.60 | pinned: parLP(high) |
| 05528500 | des_plaines | 0.79 | 0.72 | 0.07 | 0.60 | 0.88 | 0.70 | 0.76 | 1.17 | volume bias -24%; pinned: parLP(high) |
| 02142900 | charlotte | 0.70 | 0.48 | 0.23 | 0.65 | 0.71 | 0.89 | 1.17 | 2.27 | train-test NSE gap 0.23; pinned: parLP(high) |
| 02146600 | charlotte | 0.61 | 0.47 | 0.14 | 0.58 | 0.69 | 0.77 | 1.17 | 2.35 | pinned: parLP(high) |

Training: 50 epochs, final loss 0.886 (min 0.852); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
