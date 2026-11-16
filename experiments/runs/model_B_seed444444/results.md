# Model B results (model_B_seed444444)

18 catchments; train 1985-10-01..2004-09-30, test 2004-10-01..2023-09-30; metrics on measured days only.

## Aggregate (across catchments)

| stat | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test |
|---|---|---|---|---|---|---|---|---|
| median | 0.75 | 0.73 | 0.03 | 0.79 | 0.87 | 1.00 | 1.10 | 1.22 |
| mean | 0.73 | 0.60 | 0.13 | 0.72 | 0.84 | 1.06 | 1.13 | 1.44 |
| p25 | 0.69 | 0.64 | 0.00 | 0.76 | 0.84 | 0.96 | 0.99 | 0.88 |
| p75 | 0.78 | 0.77 | 0.09 | 0.81 | 0.88 | 1.10 | 1.18 | 1.47 |
| min | 0.55 | -0.80 | -0.12 | -0.06 | 0.63 | 0.82 | 0.85 | 0.62 |
| max | 0.83 | 0.81 | 1.46 | 0.86 | 0.92 | 1.69 | 1.71 | 4.21 |

## Per catchment (sorted by test NSE)

| STAID | cluster | nse_train | nse_test | nse_gap | kge_test | r_test | alpha_test | beta_test | rmse_test | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 05528000 | des_plaines | 0.78 | 0.81 | -0.03 | 0.81 | 0.91 | 0.94 | 0.85 | 0.62 |  |
| 02337000 | atlanta | 0.83 | 0.81 | 0.02 | 0.77 | 0.92 | 1.04 | 1.21 | 0.88 | volume bias +21% |
| 03362500 | indiana | 0.83 | 0.79 | 0.04 | 0.81 | 0.89 | 0.90 | 1.11 | 1.09 |  |
| 05539000 | isolated_hickory | 0.66 | 0.77 | -0.12 | 0.86 | 0.88 | 0.96 | 1.06 | 1.31 |  |
| 05527800 | des_plaines | 0.78 | 0.77 | 0.01 | 0.83 | 0.88 | 0.94 | 1.10 | 0.77 |  |
| 04087240 | root_river | 0.79 | 0.76 | 0.03 | 0.84 | 0.88 | 0.97 | 1.09 | 0.88 |  |
| 05529000 | des_plaines | 0.73 | 0.75 | -0.02 | 0.81 | 0.88 | 1.00 | 0.85 | 0.72 |  |
| 03361850 | indiana | 0.75 | 0.75 | 0.00 | 0.79 | 0.88 | 0.97 | 1.17 | 1.46 |  |
| 05540060 | isolated_kress | 0.77 | 0.73 | 0.04 | 0.84 | 0.88 | 1.10 | 0.96 | 0.93 |  |
| 03362000 | indiana | 0.77 | 0.72 | 0.04 | 0.76 | 0.85 | 0.82 | 0.97 | 1.85 |  |
| 05536255 | isolated_calumet | 0.69 | 0.72 | -0.03 | 0.65 | 0.87 | 0.99 | 1.32 | 1.47 | volume bias +32%; pinned: parLP(high) |
| 04087220 | root_river | 0.70 | 0.68 | 0.02 | 0.76 | 0.85 | 1.05 | 1.19 | 1.41 | pinned: parLP(high) |
| 05528500 | des_plaines | 0.75 | 0.66 | 0.10 | 0.81 | 0.83 | 1.00 | 0.91 | 1.29 |  |
| 05551200 | fox_river | 0.73 | 0.64 | 0.09 | 0.76 | 0.86 | 1.17 | 1.10 | 1.15 |  |
| 05551700 | fox_river | 0.78 | 0.62 | 0.17 | 0.79 | 0.84 | 1.12 | 1.04 | 0.79 |  |
| 02334885 | atlanta | 0.64 | 0.58 | 0.06 | 0.75 | 0.81 | 1.08 | 1.13 | 1.97 |  |
| 02146600 | charlotte | 0.55 | 0.04 | 0.51 | 0.31 | 0.65 | 1.25 | 1.55 | 3.17 | volume bias +55%; train-test NSE gap 0.51 |
| 02142900 | charlotte | 0.66 | -0.80 | 1.46 | -0.06 | 0.63 | 1.69 | 1.71 | 4.21 | test NSE < 0; volume bias +71%; train-test NSE gap 1.46 |

Training: 50 epochs, final loss 0.894 (min 0.880); NaN batches: 0. See loss_curve.png, hydrographs.png, parameter_check.csv.
