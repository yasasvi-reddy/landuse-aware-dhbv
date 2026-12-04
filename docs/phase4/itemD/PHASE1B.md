# Model D, stage D1: feasibility (Phase 1b) and gate decision (2026-12-04)

**Read-only work:** no training, no downloads, no model results.

- **Scripts:** `experiments/itemD_phase1b.py` and `experiments/itemD_candidate_chains.py`.
- **Inputs:**
  - the NHDPlus HR tables cached in Phase 1 (`data/raw/_nhdplushr/{0305,0313,0404,0512,0712}`);
  - the basin outlines dataset-v2 was built from;
  - GAGES-II gauge coordinates;
  - measured daily flow in the fit period;
  - the Phase 1 screening tables.
- **Outputs:** `phase1b_trace.csv`, `phase1b_overlaps.csv`, `phase1b_incremental_areas.csv`,
  `phase1b_travel_time.csv`, `phase1b_summary.json`, `candidate_chains.csv`, `candidate_chains.json`.

## Phase 1b on the 18 catchments

- **Snapping:** all 18 snap to an HR flowline, within 225 m (Youngs Cr; median about 20 m). The HR/GAGES-II area
  ratio is 0.77-1.06; the two lowest are Kress Cr and Blackberry Cr, both unconnected. Nothing was missing on disk,
  so nothing needed downloading.
- **(a) Directed edges:** 6, the same as in Phase 1, re-derived independently by tracing downstream on the cached HR
  network.

  | Upstream | Downstream | River km |
  |---|---|---|
  | Buck Cr 03361850 | Sugar Cr 03362500 | 51.0 |
  | Youngs Cr 03362000 | Sugar Cr 03362500 | 10.4 |
  | Des Plaines at Russell 05527800 | Des Plaines nr Gurnee 05528000 | 24.1 |
  | Des Plaines nr Gurnee 05528000 | Des Plaines nr Des Plaines 05529000 | 40.3 |
  | Buffalo Cr 05528500 | Des Plaines nr Des Plaines 05529000 | 13.4 |
  | Root R nr Franklin 04087220 | Root R at Racine 04087240 | 39.8 |

- **(b) Nesting:** 7 nested pairs (≥ 99% of the smaller basin inside the larger). These are the 6 edges plus
  Russell ⊂ Des Plaines through Gurnee. There is one negligible partial overlap: Butterfield/Hickory share 0.06 km²,
  an outline artefact.

  Incremental-area correction each receiver needs (its area minus its directly nested upstream basins):

  | Receiver | Area | Direct upstream | Incremental area | Share |
  |---|---|---|---|---|
  | Sugar Cr | 1,229 km² | Buck, Youngs | 769 km² | 63% |
  | Root R at Racine | 498 km² | Franklin | 367 km² | 74% |
  | Des Plaines nr Gurnee | 607 km² | Russell | 288 km² | 47% |
  | Des Plaines nr Des Plaines | 949 km² | Gurnee, Buffalo | 292 km² | 31% |

- **(c) Clusters:** 3, namely Indiana (3 gauges), Des Plaines (4) and Root River (2). **One real three-level chain:**
  Russell → Gurnee → Des Plaines. Indiana and Root River are only pairs or a confluence.
- **(d) Connected:** 9 of 18 catchments. **Only 4 are receivers** (catchments with an upstream gauge): Sugar Cr,
  Gurnee, Des Plaines nr Des Plaines and Racine.
- **(e) Travel time** between connected outlets: river distance 10-51 km, about 3-47 h at 0.3-1.0 m/s.
  - The cached tables have no velocity attribute. The NHDPlus HR EROM velocities are not cached; they would need the
    HU4 geodatabases again.
  - **Empirical check:** the lag of maximum Spearman correlation of measured daily flow (fit period) is 0 days for 4
    edges and 1 day for 2 (Buck → Sugar, Franklin → Racine).
  - **Accuracy:** at daily time steps, travel time is resolvable only to 0 or 1 day. The velocity-based estimate is
    uncertain by about a factor of 3.
- **(f) Split constraints:**
  - The temporal split (the same years for all catchments) is unaffected by nesting.
  - Any catchment-held-out validation would have to keep each cluster together.
  - A message must carry **simulated** upstream flow (or states), never **observed** upstream flow. Otherwise the
    upstream target leaks into the downstream prediction, including in the test period.
  - Receivers must model the incremental area only, or account for the upstream area, to avoid counting it twice.

## Gate decision: STOP, Model D is untestable on the current 18 (no draft written)

- **The multi-level chain exists,** but **the number of edges is not meaningful for the pre-registered test.**
  - D's message can change only the 4 receivers. On the other 14 catchments, D differs from D-no-edges only through
    shared training, not through any edge.
  - On the 4 receivers, criterion (b) (two-sided Wilcoxon p < 0.05) can never pass: with n = 4 the smallest
    attainable p is 0.125.
  - Across all 18, any real receiver effect is diluted by 14 unaffected catchments, so criterion (a) (Δ median NSE ≥
    0.021) can hardly be reached.
- **A D vs A or D vs D-no-edges comparison under the existing rule would be uninformative** whatever D does. As
  instructed, no Model D draft was written.

## Scoping: could the 83 new candidates supply chains? (read-only)

- **Method:** nesting from the Phase 1 screening table (NLDI upstream navigation over the 186-gauge pool), reduced to
  direct edges.
- **No new three-level chain** in any candidate set; the Des Plaines chain stays the only one.

| Candidate set | Gauges | Direct edges | Receivers | Connected | Chains ≥ 3 |
|---|---|---|---|---|---|
| current 18 | 18 | 6 | 4 | 9 | 1 (Des Plaines) |
| 18 + all 83 new candidates | 101 | 10 | 8 | 17 | 1 (same) |
| 18 + core set minus effluent rejects | 67 | 8 | 6 | 13 | 1 (same) |

- **The 4 additional edges are isolated pairs,** none verified on NHDPlus HR yet:
  - Saddle R NJ (01390500 → 01391500);
  - Nimishillen Cr OH (03118000 → 03118500);
  - Charles R MA (01103500 → 01104200);
  - Rocky Cr FL (02306774 → 02307000).
- **Even with all 83,** D would have 8 receivers. A two-sided Wilcoxon could then reach p < 0.05 (the minimum at
  n = 8 is 0.008), but power for a moderate effect would be low, and there would still be only one multi-level
  chain.
- **Why the pool is sparse in chains:** its filters (25-1,500 km², no major dams, low storage, active gauges, ≥ 1%
  developed-land change 2001-06) remove most trunk rivers. Larger connected networks would need a differently
  screened pool (for example relaxing the area or dam filters). That is a design decision, not covered by this
  scoping.
