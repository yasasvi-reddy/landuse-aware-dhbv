# Dataset freeze: `dataset-v2` (2026-11-16)

**`dataset-v2` replaces `dataset-v1` for every model from now on. A, B, B-shuffled, B-time, C, D and D-no-edges must
all use exactly this version.**

## Rules

1. **Any later change to a data file needs the user's explicit approval** and invalidates results from every model
   trained before the change.
2. **Training checks the freeze:** `experiments/train.py` verifies every file's whole-file SHA-256 against the
   manifest below before it trains (`models/data.py`, `DATASET_TAG = "dataset-v2"`). Each run records the tag in
   `config.json`.
3. **`dataset-v1` is kept, not deleted:**
   - its tag `dataset-v1`;
   - its manifest `docs/phase3/dataset_manifest.csv`;
   - its files, moved to `data/processed_v1/` and verified hash-identical to the v1 manifest.

## The one change from v1: land-use timing

- **The rule (user definition, 2026-11-16):** every day of calendar year *c* uses Annual NLCD year *c* − 1, for
  `/landuse` and `/landuse_lag`. There is no water-year logic and no mid-year switch. Code:
  `definitions.LANDUSE_TIMING_LAG = 1`, `landuse.lagged_rasters`, `build_dataset.build`.
- **Lag features are computed on the lagged series:**
  - 3-year change = NLCD(*c* − 1) − NLCD(*c* − 4);
  - 3-year gross pixel change over the same lagged window;
  - the major-transition clock (≥ 1 pp gross 1-year change) runs on the lagged series.
- **Backfill:** days with *c* − 1 < 1985 (calendar 1980-1985) use the NLCD 1985 backfill (`landuse_backfilled = 1`).
  - **Disclosure:** calendar 1985 cannot be lagged (there is no NLCD 1984), so it uses NLCD 1985 itself.
  - So the first three months of training water year 1986 (Oct-Dec 1985) see land cover one year earlier than
    the rule implies. That is mildly optimistic for those 92 days. All other training and test days follow the
    rule exactly.
- **In v1,** day *c* used NLCD(*c*), with no lag. See [../lag_audit.md](../lag_audit.md).

## What did not change

These are verified by `experiments/check_v1_v2.py`, which uses exact array equality, NaN = NaN
([v1_v2_block_equality.csv](v1_v2_block_equality.csv)), and by block hashes in both manifests.

- **Identical in all 21 files:** `/static` (including the 2006 static land-use snapshot used by Model A), `/weather`,
  `/target`, `/annual` (the unlagged NLCD-year table) and `/pet_calibration`.
- **`/landuse` and `/landuse_lag` differ on exactly 1986-01-01 .. 2023-12-31** (13,879 days per file).
  1980-1985 is the same backfill in both versions.
- **Added group `/annual_lagged`:** the lagged annual table the daily blocks are expanded from, kept for inspection.
- **Root attribute `landuse_timing`** states the rule.
- **The urban-change subset and post-change-years definitions** (`analysis_plan.md`) are computed from the unlagged
  `/annual` table and are unchanged.

## Identity and tests

- **Manifest:** [`dataset_manifest.csv`](dataset_manifest.csv) has the whole-file SHA-256 and a content hash per block
  (static, weather, landuse, landuse_lag, target, annual, annual_lagged, pet_calibration) for all 21 files.
  - The block hashes cover variable names, dtypes, shapes, values and coordinates, not file-format bytes.
  - v1's block hashes, computed from the preserved v1 files with the same code, are in
    [`dataset_v1_block_hashes.csv`](dataset_v1_block_hashes.csv).
- **Automated timing test:** `tests/test_landuse_timing.py`.
  - It prints the feeding NLCD year for two catchments and water years 2000, 2001 and 2010.
  - It asserts the *c* − 1 rule on every day of 1980-2023 in all 21 files, for land use and all lag features,
    recomputed independently from `/annual`.
  - It passes on v2 and fails on v1 (negative control).
- **Main comparison set:** the same 18 catchments as v1, plus the same 3 separately reported cases.
