# Phase 2: Preprocessing pipeline

Run 2026-11-14 on all 21 selected catchments; rebuilt the same day after the four review fixes below. The
definitions were fixed before computing, in [`design.md`](design.md), and are encoded in
`preprocessing/definitions.py`.

## Revisions (2026-11-14 review)

| # | Change | Details |
|---|---|---|
| 1 | **Urban category split** | `urban` is now NLCD 22-24 (≥ 20% impervious). Developed open space (21) is its own category, `developed_open`. There are 6 categories, and they still sum to 100%. |
| 2 | **Hamon PET recalibrated** | Monthly coefficients per catchment, calibrated to gridMET reference ET over the training period, following McCabe et al. (2015)'s method; their own coefficients are not released. Calibrated PET is 8-13% above the fixed-1.2 version in the Southeast and 11-21% above in the Midwest. See design.md section 4. |
| 3 | **Train-only climate attributes** | Computed over the training period only (WY1986-2004), using a common temporal split defined for the first time here: design.md section 9. |
| 4 | **Rowlett Cr effluent and imported water** | Effluent was found and corrected (12.2%). Irrigation return flow from imported water is unquantifiable (~1-11% bracket, ~13-23% combined). **Excluded from the main comparison on 2026-11-15** and reported separately: `main_comparison = 0` in its file and in `dataset_summary.csv`. |

## Outputs

- **Datasets:** `data/processed/<STAID>.nc`, one per catchment, 3.7 MB each, 74 MB total. Gitignored; rebuild
  with `python preprocessing/build_dataset.py`.
  - Daily axis 1980-01-01..2023-12-31 (16,071 days).
  - Named groups `static` (25 attributes), `weather`, `landuse`, `landuse_lag`, `target`, plus `annual` and
    `pet_calibration` for inspection.
  - Catchment metadata (cluster, nested pairs, effluent share, Daymet method, train/test dates) is stored as root
    attributes.
- **Loader:** `preprocessing/blocks.py`. `model_inputs(staid, "A" | "B" | "C")` returns an ordered dict of named
  blocks; blocks are never flattened. A new block, such as a spatial embedding, is one more group plus one entry
  in `definitions.MODEL_BLOCKS`.
- **Sanity table:** `dataset_summary.csv`.
- **Eye-check figures:** `figures/<STAID>.png`. Each has four panels: functional-category stack; 3-year change
  per category; gross 1- and 3-year change with the transition clock; annual P, PET, Q and % days measured.

## Pipeline

| Script | Does |
|---|---|
| `definitions.py` | the fixed constants from design.md |
| `landuse.py` | Annual NLCD → 6 functional categories (basin-masked, % of valid pixels), lag features, 1980-84 backfill |
| `pet.py`, `pet_calibration.py` | Hamon PET (Lu et al. 2005 form) with monthly coefficients calibrated to gridMET reference ET over the training period |
| `build_dataset.py` | assembles the blocks and writes the NetCDF and the summary |
| `blocks.py` | loads blocks by name |
| `plot_catchment.py` | sanity figures |

## Sanity checks (all 21 catchments, after the rebuild)

| Check | Result |
|---|---|
| Missing weather values | 0 everywhere |
| Leap-day fills (Daymet's missing Dec 31) | 11 per catchment (1980, 1984, ..., 2020), as expected |
| Category percentages (6 categories) sum to 100 | max deviation 0.0 |
| NLCD valid-pixel fraction inside basin | 1.0 everywhere |
| Unmapped NLCD classes | none (the code raises an error if one appears) |
| Calibrated PET, training-period mean | 922-1,056 mm/yr Midwest, 1,222-1,292 Southeast, 1,484 Texas |
| Hamon coefficients | 1.09-1.19 in summer, 1.79-2.04 in late winter/spring, consistent with McCabe et al. (2015) |
| Runoff ratio (Q/P, training period) | 0.28-0.40 for 19 catchments; outliers below |
| Major-transition years (≥ 1 pp gross 1-yr change) | 0-29 per catchment; only Sugar Cr (03362500) has none (censored clock) |

**Eye-checked figures:**

- **McAlpine Cr (rebuilt):** urban (≥ 20% impervious) rises from 30% to 54%, while developed open space holds at
  ~30-34%. Forest is converted to open space first, then densifies. Change is concentrated in 1986-2000.
- **Pheasant Branch and Rowlett Cr** (first build, land-use panel since split into urban / developed open):
  physically reasonable.

**Two hydrologic outliers to watch in Phase 3:**

- **Pheasant Branch WI, runoff ratio 0.11.** Glacial terrain with high infiltration and internally drained
  depressions. Not a data error; HBV may fit it poorly.
- **Rowlett Cr TX, runoff ratio 0.46.** Imported water: 12.2% of flow is effluent, plus unquantified irrigation
  return flow. Excluded from the main comparison and reported separately (docs/phase1/README.md section 3).

## Notes for Phase 3

- **Training target is `target/q_mm_measured`.** Estimated days are NaN, and dMG's losses skip them.
- **1980-1984 are warm-up only.** Land use is backfilled there (`landuse_backfilled = 1`).
- **Normalization is not applied in these files.** Compute it from training-period statistics only.
- **Train / test split:** WY1986-2004 / WY2005-2023, with 1980 to Sept 1985 as warm-up (design.md section 9).
  Static climate attributes and the PET calibration use the training period only.
- **Nested pairs** (`docs/phase1/nested_pairs.csv`) must stay in the same split.
- **Main comparison set: the 20 catchments with `main_comparison = 1`.** Rowlett Cr is excluded.
