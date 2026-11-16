# Model Bt results (model_Bt_v2_seed444444)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.74 | 0.73 | 0.04 | 0.72 | 0.87 | 0.82 | 0.91 | 1.16 |
| mean | 0.73 | 0.69 | 0.04 | 0.71 | 0.84 | 0.84 | 0.95 | 1.30 |
| p25 | 0.69 | 0.65 | -0.05 | 0.69 | 0.83 | 0.77 | 0.84 | 0.91 |
| p75 | 0.75 | 0.77 | 0.10 | 0.74 | 0.88 | 0.89 | 1.03 | 1.40 |
| min | 0.61 | 0.30 | -0.14 | 0.56 | 0.68 | 0.63 | 0.75 | 0.78 |
| max | 0.83 | 0.79 | 0.38 | 0.85 | 0.90 | 1.11 | 1.26 | 2.62 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.83 | 0.79 | 0.04 | 0.85 | 0.89 | 0.96 | 1.10 | 0.93 | pinned: parLP(high) |
| 05540060 | isolated_kress | 0.75 | 0.79 | -0.04 | 0.74 | 0.90 | 0.86 | 0.81 | 0.82 | pinned: parLP(high) |
| 05539000 | isolated_hickory | 0.64 | 0.79 | -0.14 | 0.72 | 0.90 | 0.76 | 0.90 | 1.28 | pinned: parLP(high) |
| 03362500 | indiana | 0.82 | 0.77 | 0.05 | 0.73 | 0.89 | 0.75 | 0.97 | 1.15 | pinned: parLP(high) |
| 03361850 | indiana | 0.75 | 0.77 | -0.02 | 0.71 | 0.89 | 0.74 | 0.97 | 1.41 | pinned: parLP(high) |
| 05551200 | fox_river | 0.71 | 0.77 | -0.05 | 0.80 | 0.88 | 0.89 | 0.90 | 0.92 | pinned: parLP(high) |
| 04087220 | root_river | 0.72 | 0.76 | -0.05 | 0.77 | 0.88 | 0.81 | 1.05 | 1.21 | pinned: parLP(high) |
| 05536255 | isolated_calumet | 0.69 | 0.75 | -0.06 | 0.72 | 0.87 | 0.80 | 1.14 | 1.38 | pinned: parLP(high) |
| 04087240 | root_river | 0.76 | 0.74 | 0.02 | 0.72 | 0.87 | 0.77 | 0.90 | 0.91 | pinned: parLP(high) |
| 05528500 | des_plaines | 0.79 | 0.72 | 0.07 | 0.65 | 0.86 | 0.77 | 0.77 | 1.17 | volume bias -23%; pinned: parLP(high) |
| 02334885 | atlanta | 0.62 | 0.70 | -0.08 | 0.70 | 0.84 | 0.77 | 0.91 | 1.65 | pinned: parLP(high) |
| 05529000 | des_plaines | 0.73 | 0.69 | 0.04 | 0.72 | 0.86 | 0.93 | 0.77 | 0.80 | volume bias -23%; pinned: parLP(high) |
| 03362000 | indiana | 0.75 | 0.68 | 0.08 | 0.56 | 0.86 | 0.63 | 0.83 | 2.00 | pinned: parLP(high) |
| 05528000 | des_plaines | 0.75 | 0.64 | 0.10 | 0.68 | 0.83 | 0.89 | 0.75 | 0.85 | volume bias -25% |
| 05527800 | des_plaines | 0.74 | 0.63 | 0.11 | 0.73 | 0.80 | 0.84 | 0.94 | 0.97 |  |
| 05551700 | fox_river | 0.75 | 0.63 | 0.12 | 0.80 | 0.82 | 1.00 | 0.91 | 0.78 |  |
| 02146600 | charlotte | 0.61 | 0.42 | 0.19 | 0.61 | 0.68 | 0.89 | 1.20 | 2.47 | volume bias +20%; pinned: parLP(high) |
| 02142900 | charlotte | 0.69 | 0.30 | 0.38 | 0.58 | 0.70 | 1.11 | 1.26 | 2.62 | volume bias +26%; train-test NSE gap 0.38; pinned: parLP(high) |

Training: 50 epochs, final loss 0.887 (min 0.869); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
