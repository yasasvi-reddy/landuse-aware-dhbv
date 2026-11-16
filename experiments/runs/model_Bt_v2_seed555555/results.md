# Model Bt results (model_Bt_v2_seed555555)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.75 | 0.74 | 0.03 | 0.77 | 0.87 | 0.84 | 1.00 | 1.12 |
| mean | 0.73 | 0.71 | 0.03 | 0.75 | 0.85 | 0.87 | 1.00 | 1.25 |
| p25 | 0.70 | 0.71 | -0.05 | 0.73 | 0.85 | 0.82 | 0.87 | 0.86 |
| p75 | 0.77 | 0.78 | 0.05 | 0.79 | 0.89 | 0.92 | 1.08 | 1.35 |
| min | 0.61 | 0.34 | -0.14 | 0.59 | 0.68 | 0.68 | 0.80 | 0.70 |
| max | 0.83 | 0.81 | 0.35 | 0.83 | 0.91 | 1.05 | 1.25 | 2.55 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 05540060 | isolated_kress | 0.76 | 0.81 | -0.05 | 0.73 | 0.91 | 0.84 | 0.80 | 0.77 |  |
| 05551200 | fox_river | 0.72 | 0.80 | -0.08 | 0.83 | 0.89 | 0.89 | 0.92 | 0.86 |  |
| 05539000 | isolated_hickory | 0.65 | 0.79 | -0.14 | 0.79 | 0.89 | 0.83 | 0.96 | 1.26 | pinned: parLP(high) |
| 02337000 | atlanta | 0.83 | 0.79 | 0.04 | 0.81 | 0.90 | 1.03 | 1.16 | 0.94 |  |
| 03361850 | indiana | 0.74 | 0.79 | -0.04 | 0.79 | 0.89 | 0.82 | 1.04 | 1.35 | pinned: parLP(high) |
| 03362500 | indiana | 0.81 | 0.78 | 0.03 | 0.79 | 0.88 | 0.82 | 1.01 | 1.12 |  |
| 05536255 | isolated_calumet | 0.69 | 0.76 | -0.07 | 0.73 | 0.88 | 0.85 | 1.18 | 1.35 | pinned: parLP(high) |
| 04087220 | root_river | 0.72 | 0.74 | -0.02 | 0.75 | 0.86 | 0.81 | 1.09 | 1.26 | pinned: parLP(high) |
| 05528500 | des_plaines | 0.79 | 0.74 | 0.05 | 0.70 | 0.87 | 0.79 | 0.82 | 1.11 | pinned: parLP(high) |
| 04087240 | root_river | 0.78 | 0.74 | 0.04 | 0.74 | 0.87 | 0.78 | 0.99 | 0.91 |  |
| 05528000 | des_plaines | 0.78 | 0.72 | 0.06 | 0.76 | 0.86 | 0.92 | 0.83 | 0.75 |  |
| 05529000 | des_plaines | 0.73 | 0.71 | 0.02 | 0.78 | 0.86 | 0.97 | 0.83 | 0.77 |  |
| 02334885 | atlanta | 0.63 | 0.71 | -0.08 | 0.82 | 0.85 | 0.91 | 1.02 | 1.62 |  |
| 03362000 | indiana | 0.76 | 0.71 | 0.05 | 0.62 | 0.86 | 0.68 | 0.86 | 1.90 |  |
| 05527800 | des_plaines | 0.75 | 0.71 | 0.04 | 0.77 | 0.84 | 0.83 | 1.02 | 0.87 |  |
| 05551700 | fox_river | 0.76 | 0.70 | 0.06 | 0.83 | 0.85 | 0.98 | 0.93 | 0.70 |  |
| 02146600 | charlotte | 0.61 | 0.41 | 0.20 | 0.59 | 0.68 | 0.90 | 1.24 | 2.48 | volume bias +24% |
| 02142900 | charlotte | 0.69 | 0.34 | 0.35 | 0.60 | 0.69 | 1.05 | 1.25 | 2.55 | volume bias +25%; train-test NSE gap 0.35 |

Training: 50 epochs, final loss 0.931 (min 0.877); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
