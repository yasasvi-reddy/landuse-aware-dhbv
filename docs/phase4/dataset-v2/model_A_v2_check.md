# Model A on dataset-v2: reproduction check (Step 2)

Seed 111111 rerun on `dataset-v2` (`experiments/runs/model_A_v2check_seed111111`) vs the v1 run (`experiments/runs/model_A_seed111111`),
same settings, OMP_NUM_THREADS=4. Exact comparison, no tolerance (`experiments/check_A_v2.py`).

| Output | Identical |
|---|---|
| train_log loss and nan_batches, 50 epochs | yes |
| model.pt: all 8 tensors bit-identical | yes |
| norm_stats.json | yes |
| simulated_q_mm.csv (file bytes) | yes |
| metrics.csv (file bytes) | yes |
| config.json differs only in dataset tag (differing keys: ['dataset']) | yes |

Inputs: `/static`, `/weather` and `/target` are array-identical between v1 and v2 in all 21 files
(`experiments/check_v1_v2.py`, [v1_v2_block_equality.csv](v1_v2_block_equality.csv)).

**Result: MATCH.** The Model A 5-seed results (`experiments/runs/model_A_seed*`,
`docs/phase3/multiseed/`) are valid for `dataset-v2`.
- Model A consumes no land-use-timing block, and this rerun reproduces the v1 run bit for bit.
- The v1 runs' `config.json` still says `dataset-v1`. That records where they ran, and is
  correct.
- They are used as the A baseline on v2 without retraining.
