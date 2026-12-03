# Land-Use-Aware δHBV: Dynamic Land-Use History in Differentiable Hydrologic Modeling

**Current status and evidence for every claim below: [docs/STATUS.md](docs/STATUS.md)** (the single source of truth).

## Summary

This project extends the differentiable hydrology model δHBV so that it takes annual land-use history (Annual NLCD)
as dynamic input, through its existing LSTM parameterization network, instead of a static land-use attribute.

- **Core question:** does dynamic land use improve streamflow prediction over the standard static land-use
  attributes?
- **Follow-up:** do explicit land-use lag features help further?
- **Scope:** a multi-catchment temporal case study, not a claim that results generalize.

**Setup:**

- **Backend:** dMG (`dmg` 1.5.1 + `hydrodl2` 1.4.0), δHBV with an LSTM parameterization network.
- **Dynamic HBV parameters:** exactly FC and K0, identical in every model.
- **Catchments:** 21 selected GAGES-II catchments: **18 in the main comparison** and **3 excluded and reported
  separately**:
  - Rowlett Cr 08061540 (imported water);
  - McAlpine Cr below McMullen 02146750 (gauge step change);
  - Pheasant Branch 05427948 (water balance cannot close).
- **Connectivity:** 9 of the 18 are hydrologically connected, with 6 directed upstream → downstream edges.
- **Data:** frozen **`dataset-v2`** (tag `dataset-v2`, with hashes enforced before training). Land use and lag
  features use NLCD(*c* − 1). `dataset-v1` is kept but superseded for land-use models.
- **Split:** warm-up 1980-01-01..1985-09-30, train WY1986-2004, test WY2005-2023, with USGS-estimated days masked.

**Where things stand (details and numbers in [docs/STATUS.md](docs/STATUS.md)):**

| Model | Status |
|---|---|
| A: static land use (2006 NLCD) | done, 5 seeds (valid for v2, bit-identical rerun) |
| B: annual land use, NLCD(*c* − 1) | done on v2, 5 seeds. **Does not beat A** (pre-registered test) |
| B-shuffled, B-time (controls) | done on v2, 5 seeds |
| C: B + lag features | code and data wired, **never run** |
| D, D-no-edges: upstream message passing | **not specified** |
| Graph / GNN work | deferred |

## Repository structure

```
data/raw/          downloaded data (GAGES-II, NWIS, NLCD, Daymet, gridMET, NHDPlus HR, ECHO); not in git
data/processed/    frozen dataset-v2 NetCDF files, one per catchment (not in git; hashes in docs/phase4/dataset-v2/)
data/processed_v1/ superseded dataset-v1 files, kept (not in git; hashes in docs/phase3/)
preprocessing/     screening, acquisition, NLCD aggregation, PET, land-use features, dataset build and manifest
models/            data assembly (blocks, normalization, controls), δHBV wrapper, metrics
experiments/       training, evaluation, comparison, diagnostics and figure scripts; run outputs in runs/
tests/             land-use timing test for dataset-v2
docs/              STATUS.md, per-phase docs, pre-registered plans, slide figures
```

## Roadmap

- [x] **Phase 0: Architecture and code foundation.** dMG chosen; dynamic parameters FC and K0
  ([docs/phase0_code_foundation.md](docs/phase0_code_foundation.md)).
- [x] **Phase 1: Catchment screening and data acquisition.** 9,067 GAGES-II gauges → 186-gauge pool → 21 selected
  (18 main + 3 excluded) ([docs/phase1/](docs/phase1/),
  [screening_funnel_full.md](docs/phase1/screening_funnel_full.md)).
- [x] **Phase 2: Preprocessing pipeline.** Block-structured, aligned NetCDF per catchment; frozen as `dataset-v1`,
  then `dataset-v2` after the land-use timing fix ([docs/phase2/design.md](docs/phase2/design.md),
  [docs/phase4/dataset-v2/DATA_FREEZE.md](docs/phase4/dataset-v2/DATA_FREEZE.md)).
- [x] **Phase 3: Baseline model (Model A).** 5 seeds; pre-training checks; seed noise floor
  ([docs/phase3/README.md](docs/phase3/README.md)).
- [x] **Phase 4: Dynamic land-use model (Model B).** B, B-shuffled and B-time on `dataset-v2`, 5 seeds each,
  pre-registered comparison ([docs/phase4/README_v2.md](docs/phase4/README_v2.md)). B does not beat A.
- [ ] **Phase 5: Lag-feature model (Model C).** Wired (`/landuse_lag` block, `train.py --model C`), not run.
- [ ] **Phase 6: Evaluation and interpretation.** Partly done: exploratory diagnostics only. The confirmatory
  diagnosis of why B does not beat A is still open (draft:
  [docs/phase4/preregistration/](docs/phase4/preregistration/)).
- [ ] **Phase 7: Documentation and write-up.** Only on request; the submission document is not touched before then.
- [ ] **Phase 8: GNN groundwork.** Deferred. Models D and D-no-edges are not specified.
