# Model Bs results (model_Bs_v2_seed555555)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.72 | 0.74 | -0.02 | 0.70 | 0.87 | 0.78 | 0.91 | 1.15 |
| mean | 0.71 | 0.70 | 0.01 | 0.69 | 0.86 | 0.80 | 0.94 | 1.27 |
| p25 | 0.69 | 0.71 | -0.06 | 0.63 | 0.85 | 0.73 | 0.85 | 0.86 |
| p75 | 0.75 | 0.77 | 0.03 | 0.75 | 0.89 | 0.87 | 1.00 | 1.42 |
| min | 0.61 | 0.33 | -0.12 | 0.52 | 0.69 | 0.60 | 0.75 | 0.64 |
| max | 0.83 | 0.85 | 0.38 | 0.83 | 0.92 | 1.09 | 1.29 | 2.57 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 02337000 | atlanta | 0.83 | 0.85 | -0.02 | 0.83 | 0.92 | 0.90 | 1.12 | 0.80 |  |
| 05528000 | des_plaines | 0.76 | 0.79 | -0.03 | 0.82 | 0.90 | 0.90 | 0.90 | 0.64 |  |
| 03362500 | indiana | 0.79 | 0.78 | 0.01 | 0.71 | 0.90 | 0.74 | 0.94 | 1.13 |  |
| 04087240 | root_river | 0.76 | 0.77 | -0.02 | 0.76 | 0.88 | 0.79 | 0.95 | 0.86 |  |
| 04087220 | root_river | 0.70 | 0.77 | -0.07 | 0.78 | 0.88 | 0.82 | 1.00 | 1.19 | pinned: parLP(high) |
| 03361850 | indiana | 0.70 | 0.76 | -0.06 | 0.69 | 0.89 | 0.72 | 0.92 | 1.42 |  |
| 05529000 | des_plaines | 0.72 | 0.75 | -0.03 | 0.81 | 0.87 | 0.92 | 0.87 | 0.72 |  |
| 05540060 | isolated_kress | 0.74 | 0.74 | 0.00 | 0.64 | 0.88 | 0.77 | 0.75 | 0.90 | volume bias -25% |
| 05551200 | fox_river | 0.68 | 0.74 | -0.06 | 0.70 | 0.87 | 0.78 | 0.84 | 0.97 |  |
| 05536255 | isolated_calumet | 0.67 | 0.74 | -0.07 | 0.70 | 0.87 | 0.73 | 1.02 | 1.42 | pinned: parLP(high) |
| 05539000 | isolated_hickory | 0.61 | 0.73 | -0.12 | 0.58 | 0.90 | 0.66 | 0.78 | 1.42 | volume bias -22% |
| 05528500 | des_plaines | 0.77 | 0.72 | 0.05 | 0.63 | 0.87 | 0.74 | 0.77 | 1.17 | volume bias -23% |
| 05527800 | des_plaines | 0.71 | 0.71 | 0.00 | 0.73 | 0.84 | 0.78 | 1.00 | 0.87 |  |
| 05551700 | fox_river | 0.74 | 0.70 | 0.04 | 0.73 | 0.85 | 0.84 | 0.86 | 0.70 |  |
| 02334885 | atlanta | 0.62 | 0.69 | -0.06 | 0.63 | 0.85 | 0.68 | 0.90 | 1.70 | pinned: parFC(high) |
| 03362000 | indiana | 0.72 | 0.66 | 0.06 | 0.52 | 0.86 | 0.60 | 0.77 | 2.04 | volume bias -23% |
| 02146600 | charlotte | 0.61 | 0.44 | 0.18 | 0.57 | 0.69 | 0.88 | 1.27 | 2.43 | volume bias +27% |
| 02142900 | charlotte | 0.70 | 0.33 | 0.38 | 0.58 | 0.70 | 1.09 | 1.29 | 2.57 | volume bias +29%; train-test NSE gap 0.38 |

Training: 50 epochs, final loss 0.926 (min 0.890); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
