# Phase 2: Preprocessing pipeline

Run 2026-11-14 on all 21 selected catchments. The definitions were fixed before computing, in
[`design.md`](design.md), and are encoded in `preprocessing/definitions.py`.

## Outputs

- **Datasets:** `data/processed/<STAID>.nc`, one per catchment, 3.4 MB each, 69 MB total. Gitignored; rebuild
  with `python preprocessing/build_dataset.py`.
  - Daily axis 1980-01-01..2023-12-31 (16,071 days).
  - Named groups `static` (24 attributes), `weather`, `landuse`, `landuse_lag`, `target`, plus `annual` for
    inspection.
  - Catchment metadata (cluster, nested pairs, effluent share, Daymet method) is stored as root attributes.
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
| `landuse.py` | Annual NLCD → 5 functional categories (basin-masked, % of valid pixels), lag features, 1980-84 backfill |
| `pet.py` | Hamon PET (Lu et al. 2005, KPEC = 1.2) |
| `build_dataset.py` | assembles the blocks and writes the NetCDF and the summary |
| `blocks.py` | loads blocks by name |
| `plot_catchment.py` | sanity figures |

## Sanity checks (all 21 catchments)

| Check | Result |
|---|---|
| Missing weather values | 0 everywhere |
| Leap-day fills (Daymet's missing Dec 31) | 11 per catchment (1980, 1984, ..., 2020), as expected |
| Category percentages sum to 100 | max deviation 0.0 |
| NLCD valid-pixel fraction inside basin | 1.0 everywhere |
| Unmapped NLCD classes | none (the code raises an error if one appears) |
| Hamon PET, mean | 2.2-2.6 mm/day Midwest, 3.1-3.2 Charlotte and Atlanta, 3.65 Texas, a sensible climatic gradient |
| Runoff ratio (Q/P) | 0.30-0.42 for 19 catchments; see the two outliers below |
| Major-transition years (≥ 1 pp gross 1-yr change) | 0-28 per catchment; censored clock for Sugar Cr, Des Plaines at Russell and Root R at Racine (0 transitions) |

**Eye-checked figures** (McAlpine Cr, Pheasant Branch, Rowlett Cr): physically reasonable.

- **Charlotte (McAlpine Cr):** urban rises from 60% to 88%, mostly 1986-2000, then levels off. Forest and
  agriculture decline correspondingly. The transition clock restarts through the 1990s and then climbs once
  change drops below 1%/yr after about 2001.
- **Pheasant Branch:** agriculture is converted to urban. Rowlett Cr: grassland and agriculture are converted to
  urban (43% → 89%).

**Two hydrologic outliers to watch in Phase 3.** Neither is a data error:

- **Pheasant Branch WI, runoff ratio 0.13.** Glacial terrain with high infiltration and internally drained
  depressions. Runoff rises after about 2007. HBV may fit it poorly.
- **Rowlett Cr TX, runoff ratio 0.49.** Highly urban, with likely return flow from lawn irrigation using imported
  water (DMR effluent is 0%). Flow also trends upward with urbanization.

## Notes for Phase 3

- **Training target is `target/q_mm_measured`.** Estimated days are NaN, and dMG's losses skip them.
- **1980-1984 are warm-up only.** Land use is backfilled there (`landuse_backfilled = 1`).
- **Normalization is not applied in these files.** Compute it from training-period statistics only.
- **The static climate attributes span 1980-2023.** That's the CAMELS convention, but includes test years.
- **Nested pairs** (`docs/phase1/nested_pairs.csv`) must stay in the same split.
