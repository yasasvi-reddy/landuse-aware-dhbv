# Dataset freeze: `dataset-v1` (2026-11-15)

**All models (A, B, C, D and D-no-edges) must use exactly this frozen dataset version.**

## What is frozen

- **Files:** the 21 processed NetCDF files in `data/processed/`.
  - 18 are in the main comparison.
  - 3 are separately reported cases: Rowlett Cr 08061540, McAlpine Cr below McMullen 02146750, Pheasant Branch
    05427948.
- **Identity:** each file's SHA-256 is in [`dataset_manifest.csv`](dataset_manifest.csv).
- **Git tag:** `dataset-v1`, on the commit that contains the manifest, the code that built the files, and all
  selection/caveat documents.
- **Main comparison set:** the 18 catchments with `main_comparison = 1` (`docs/phase1/selected_catchments.csv`).

## Rules

1. **Any later change to a data file needs the user's explicit approval** and **invalidates results from every
   model trained before the change.** This covers any rebuild, re-download, definition change or selection change
   that alters a processed file.
2. **Training checks the freeze:** `experiments/train.py` verifies every processed file's SHA-256 against this
   manifest before training and refuses to run on a mismatch. Each run records the dataset tag in its
   `config.json`.
3. **The hashes identify these exact files.** Rebuilding them, even with unchanged code and inputs, is treated as a
   change unless the new hashes match.

> **Superseded for land-use models by `dataset-v2`** (2026-11-16): see `docs/phase4/dataset-v2/DATA_FREEZE.md`.
> Model A results on this version remain valid for v2 (`docs/phase4/dataset-v2/model_A_v2_check.md`).

## Final state at freeze

- **Selection:** 18 main-set catchments; 6 directed edges; 9 connected; 7 nested pairs; 1 multi-level chain (Des
  Plaines).
- **Outlines:** five rebuilt on NHDPlus HR (Buffalo, Sardis, Buck, Youngs, Butterfield), the rest NLDI.
  - The outline-consistency rule is asserted by `experiments/outline_rule_check.py` (passes for all 18).
- **Pre-training checks:** `pre_training_checks.md` (step-change screen, water balance, drainage areas,
  outlines).
- **Registered for final evaluation, not run:** the Kress Cr outline-sensitivity check.
