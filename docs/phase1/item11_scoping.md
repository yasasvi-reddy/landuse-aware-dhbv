# Item 11 scoping: a larger, more varied catchment pool (dataset-v3)

**Scoping only, 2026-12-03:** no downloads, no runs. Counts come from `docs/phase1/screening_ranked.csv`,
`selected_catchments.csv`, `rejected_candidates.csv` and `effluent_fraction.csv`.

## Candidates

| Step | Count |
|---|---|
| Pool gauges passing overlap completeness ≥ 0.95 *and* NLDI area within 10% | 116 |
| already selected | 20 |
| explicitly rejected, with reasons | 13 |
| **new candidates** | **83** |
| … with volumetric effluent already measured | **0** (the 30 measured gauges were all Phase 1 picks or rejects) |
| … passing the round-1 effluent proxy `NPDES_MAJ_DENS` ≤ 1.0 | 71 (47 with zero major dischargers) |

**Urbanization during the record.** The selection rule ranks by developed-land change 1985-2023 but has no cutoff.
For reference, the main-set catchments range from 8.5 pp (Sugar Cr) upward, with a median of 16.4 pp.

| Developed-land change 1985-2023 | New candidates | … and NPDES ≤ 1.0 |
|---|---|---|
| ≥ 5 pp | 77 | 66 |
| **≥ 8.5 pp (the main set's minimum)** | **62** | **55** |
| ≥ 10 pp | 54 | 47 |
| ≥ 15 pp | 38 | 31 |
| ≥ 20 pp | 20 | 16 |

**The 55-gauge core set (≥ 8.5 pp, NPDES ≤ 1.0) is much more varied than the current 18:**

- **States:** 23, led by FL 7, NJ 6, TX 5.
- **Hydrologic regions (HUC02):** 11. The current set covers 3 (Southeast, Ohio, Upper Mississippi / Great Lakes);
  the core set adds Mid-Atlantic, New England, Texas-Gulf, Lower Colorado, California and others.
- **Size:** median area 197 km² (32-839 km²), 5 above 500 km².
- **Record quality:** median 3.6% estimated flow days, 4 above 15%.
- **Topology:** only 7 have an existing NHDPlus HR trace.

**Expected attrition.**

- The proxy is not the selection rule; volumetric effluent is. Among the 30 gauges measured volumetrically in
  Phase 1, 8 were above 15% and 4 in the 10-15% band.
- The pre-training checks (step change, water balance, outline consistency) removed 3 of 21 before.
- **Planning figure:** process about 15-18 candidates to keep 10, and about 30-35 to keep 20.

## What would have to be downloaded or built per new catchment

The scripts all exist (`preprocessing/acquisition/`, `experiments/step_change_screen.py`,
`experiments/water_balance.py`, `experiments/outline_rule_check.py`).

| Step | Needed | Rough machine and analyst time per catchment |
|---|---|---|
| NWIS daily flow with qualifiers | download | ~1 min |
| NLDI basin outline | download | ~1 min |
| **NHDPlus HR topology and outline** (VAA area for the outline rule; HR outline if rebuilt) | HU4 download (0.4-3.3 GB each) unless already cached; only 7 of 55 have a trace | 5-30 min **per HU4**, shared by catchments in the same HU4 |
| Annual NLCD clips, 39 years | windowed COG reads | ~5 min |
| Daymet (single pixel, or a multi-point grid above 500 km²) | paced API requests | 5-15 min |
| gridMET ETo, for Hamon calibration | THREDDS subset | ~2 min |
| Volumetric effluent (EPA ECHO facilities + DMRs + attribution review) | API (rate-limited) plus manual review | 15-30 min |
| USGS drainage area, outline-rule check, step-change screen, water balance | scripts + review | ~15 min |
| Summary page, risk notes, decision record | analyst | ~20 min |

## Effort and time (rough)

| Target | Candidates processed | Data work | NHDPlus HR | Transient disk |
|---|---|---|---|---|
| **+10 catchments** | 15-18 | ~1-1.5 working days | ~8-12 HU4 downloads | ~3-4 GB per HU4 at peak, one at a time |
| **+20 catchments** | 30-35 | ~2-3 working days | ~15-25 HU4 downloads | same |

**Retraining on dataset-v3 (10 seeds; A, B, B-shuffled and B-time = 40 runs, M1 CPU, two at a time).** With more
catchments, hydroDL's rule needs more iterations per epoch:

| Catchments | Iterations per epoch, full training period | Per run, elapsed | 40 runs | Fit-period runs |
|---|---|---|---|---|
| 18 (now) | 14 | ~23 min | ~15 h | ~15 min each |
| 28 | 23 | ~38 min | ~25 h | ~25 min each |
| 38 | 32 | ~53 min | ~35 h | ~35 min each |

## Would dataset-v3 keep the existing 18 unchanged?

- **The files, yes.** The 21 `dataset-v2` files can be carried into v3 byte for byte, and checked against the v2
  manifest's per-block and whole-file hashes. New catchments are built with the same code and rules. v3 gets its own
  manifest and tag; v2 stays frozen.
- **The trained models and results, no.** Models train on all catchments together:
  - static-attribute normalization is computed across the training catchments;
  - minibatches are drawn from all of them;
  - iterations per epoch depend on the catchment count.
- **So on v3, A, B, B-shuffled and B-time must be retrained** (10 seeds) for a fair comparison.
- **What stays comparable:** v2 results remain the valid record for the 18-catchment study. v3 results should be
  reported separately for the original 18 and for the new catchments. A v3-vs-v2 comparison on the 18 is descriptive
  only.
- **This needs a new pre-registration:** main set, subset definition, margin and seed noise.
