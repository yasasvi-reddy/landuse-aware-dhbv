# Pre-training checks for multi-seed Model A (2026-11-15)

Main comparison set: 19 catchments. Scripts: `experiments/step_change_screen.py`; record ratings from USGS
Water-Data Reports (2005; `record_ratings.csv`). Tables: `step_change_screen.csv`, `water_balance_train.csv`,
`parameter_bounds_longcr_suwanee.csv`.

**Outcome: neither check was clean. Decisions were taken on 2026-11-15 (end of this page). Pheasant Branch still
fails to close after the contributing-area correction, so multi-seed training is on hold.**

## 1. Uniform step-change screen

### Rule (applied identically to every catchment)

Annual runoff ratio RR = Q/P, water years 1986-2023 (years with ≥ 350 days of NWIS values).

| Criterion | Test | Threshold |
|---|---|---|
| S1 material step | Pettitt change point on RR | p < 0.05 **and** \|RR after − RR before\| ≥ 0.05 |
| S2 not explained by precipitation | Pettitt and Mann-Kendall on annual P | both p ≥ 0.05 |
| S3 not shared regionally | Pettitt on RR(catchment) − RR(neighbour) | p < 0.05 |

- **Neighbour:** the nearest gauge in the 186-gauge screening pool that is not nested with the catchment and has
  ≥ 30 complete water years. Distances range from 2.7 to 107 km.
- **S1 + S2 + S3 → statistical flag.** What happens next depends on the direction:
  - Every selected catchment urbanized over the record, so a land-use effect predicts an RR *increase*.
  - **Exclusion candidate:** all three criteria, **and** either a direction opposite to the land-use expectation
    (a decrease) or independent evidence of a non-land-use cause (gauge history, infrastructure). 02146750 met
    both before it was excluded.
  - **Flag for review:** all three criteria, but the direction is consistent with urbanization and there is no
    independent artefact evidence. The step could be the land-use signal itself, so it is not excluded on
    statistics alone.
- **Caveat:** S1 met but the change is shared regionally or coincides with a precipitation change; or a
  significant RR trend (Mann-Kendall p < 0.05, ≥ 0.02 per decade).
- **A weak USGS record rating** (fair/poor) is reported alongside, but never decides a verdict by itself.
- **No catchment is excluded by this rule automatically; flags go to the user.**

### Results

| STAID | Cluster | RR mean | Change after WY | Pettitt p | RR before → after | P trend p (MK / Pettitt) | Neighbour (km) | Difference Pettitt p | USGS rating | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 02146600 | charlotte | 0.324 | 1998 | 0.052 | 0.358 → 0.307 | 0.47 / 0.35 | 02142900 (25) | 0.340 | fair | normal |
| 02142900 | charlotte | 0.324 | 1998 | 0.786 | 0.352 → 0.311 | 0.11 / 0.21 | 02146600 (24) | 0.380 | fair (estimated days poor) | normal |
| 02334885 | atlanta | 0.375 | 2002 | 0.110 | 0.335 → 0.407 | 0.30 / 0.75 | 02335870 (34) | 0.000 | not retrieved | **caveat** |
| 02337000 | atlanta | 0.337 | 1998 | 0.765 | 0.365 → 0.323 | 0.36 / 0.83 | 02335870 (25) | 0.604 | not retrieved | normal |
| 03362500 | indiana | 0.369 | 2003 | 0.719 | 0.351 → 0.385 | 0.07 / 0.06 | 03353637 (38) | 0.756 | fair (estimated days poor) | normal |
| 03361850 | indiana | 0.393 | 2006 | 0.399 | 0.372 → 0.418 | 0.06 / 0.10 | 03353620 (14) | 0.074 | fair (estimated days poor) | normal |
| 03362000 | indiana | 0.422 | 2001 | 0.003 | 0.359 → 0.467 | 0.24 / 0.17 | 03361850 (27) | 0.002 | good (estimated days poor) | **FLAG: review (could be the land-use signal itself)** |
| 05527800 | des_plaines | 0.310 | 2006 | 1.000 | 0.288 → 0.338 | 0.17 / 0.21 | 05527950 (8) | 0.026 | not stated | normal |
| 05528000 | des_plaines | 0.398 | 2006 | 0.321 | 0.368 → 0.435 | 0.23 / 0.29 | 05535000 (15) | 0.083 | not stated | normal |
| 05529000 | des_plaines | 0.412 | 2006 | 0.165 | 0.380 → 0.451 | 0.10 / 0.12 | 05534500 (10) | 0.220 | good (estimated days poor) | normal |
| 05528500 | des_plaines | 0.360 | 2006 | 0.023 | 0.327 → 0.400 | 0.23 / 0.29 | 05534500 (11) | 0.248 | fair (estimated days poor) | **caveat** |
| 05536255 | isolated_calumet | 0.316 | 2004 | 0.027 | 0.280 → 0.351 | 0.27 / 0.06 | 05536215 (3) | 0.126 | good (estimated days poor) | **caveat** |
| 04087220 | root_river | 0.332 | 2006 | 1.000 | 0.316 → 0.351 | 0.27 / 0.63 | 04087204 (12) | 0.005 | not retrieved | normal |
| 04087240 | root_river | 0.322 | 2006 | 0.591 | 0.300 → 0.349 | 0.26 / 0.55 | 04087257 (12) | 0.564 | not retrieved | normal |
| 05551200 | fox_river | 0.322 | 2006 | 0.023 | 0.281 → 0.373 | 0.26 / 0.14 | 05550500 (13) | 0.844 | not stated | **caveat** |
| 05551700 | fox_river | 0.296 | 2006 | 0.379 | 0.271 → 0.327 | 0.48 / 0.18 | 05540130 (26) | 0.061 | not stated | normal |
| 05427948 | isolated_wi | 0.134 | 2006 | 0.000 | 0.103 → 0.173 | 0.08 / 0.41 | 05438500 (108) | 0.321 | not retrieved | **caveat** |
| 05539000 | isolated_hickory | 0.366 | 2006 | 0.001 | 0.314 → 0.430 | 0.14 / 0.04 | 05540500 (10) | 0.321 | good (estimated days poor) | **caveat** |
| 05540060 | isolated_kress | 0.333 | 2006 | 0.006 | 0.289 → 0.386 | 0.44 / 0.30 | 05551200 (14) | 0.992 | not stated | **caveat** |

**Reading:**

- **Youngs Cr (03362000): FLAG for review.** RR rises from 0.36 to 0.47 after WY2001 (Pettitt p = 0.003; Mann-Kendall
  p = 0.001). Precipitation is flat, and the rise is not shared by Buck Cr, 27 km away (difference p = 0.002).
  - The direction is an increase, consistent with urbanization (urban 11.6% → 25.9%).
  - Its wastewater plant (Franklin WWTP, 5.0% of mean flow in 2010-2023) likely grew over the period and
    contributes part of the rise.
  - Records are rated "good".
  - There is no independent artefact evidence, so this may be the signal under test, or a mix of land use and
    growing effluent. **Decision needed.**
- **Chicago-area and Wisconsin caveats** (Buffalo, Butterfield, Ferson, Hickory, Kress, Pheasant Branch): RR
  rises around WY2006 by 0.06-0.12, but the rise is shared with each neighbour (difference p ≥ 0.12). That
  points to the wetter post-2006 Midwest climate.
- **Suwanee Cr caveat:** a local upward RR trend (MK p = 0.016; difference vs Sope Cr p = 0.0002), in the
  urbanization direction (+43 pp urban). No significant step (Pettitt p = 0.11).
- **McAlpine at Sardis (02146600):** borderline (Pettitt p = 0.052), not shared with Long Cr (difference
  p = 0.34). It keeps its existing disclosed caveat. **Correction:** its records are rated "fair" in WDR 2005
  ("good" in WDR 2002); earlier notes said only "good".
- **Record ratings:** retrieved for 12 of 19. Five Illinois station pages state none, and no per-station report
  is available online for the GA and WI gauges. 7 of the retrieved ratings are "fair".

## 2. Water-balance diagnostic (training period, WY1986-2004)

| STAID | Cluster | P | PET (calibrated) | Q | RR | P − Q | (P − Q)/PET | PET/P | Fu ω | Flag |
|---|---|---|---|---|---|---|---|---|---|---|
| 02146600 | charlotte | 1203 | 1292 | 419 | 0.348 | 785 | 0.61 | 1.07 | 2.20 |  |
| 02142900 | charlotte | 1186 | 1265 | 394 | 0.332 | 792 | 0.63 | 1.07 | 2.29 |  |
| 02334885 | atlanta | 1421 | 1263 | 510 | 0.359 | 911 | 0.72 | 0.89 | 2.51 |  |
| 02337000 | atlanta | 1383 | 1222 | 497 | 0.360 | 885 | 0.72 | 0.88 | 2.52 |  |
| 03362500 | indiana | 1124 | 1053 | 400 | 0.356 | 724 | 0.69 | 0.94 | 2.41 |  |
| 03361850 | indiana | 1119 | 1047 | 419 | 0.375 | 700 | 0.67 | 0.94 | 2.29 |  |
| 03362000 | indiana | 1124 | 1056 | 423 | 0.376 | 701 | 0.66 | 0.94 | 2.28 |  |
| 05527800 | des_plaines | 921 | 969 | 281 | 0.305 | 640 | 0.66 | 1.05 | 2.48 |  |
| 05528000 | des_plaines | 923 | 986 | 353 | 0.382 | 570 | 0.58 | 1.07 | 2.05 |  |
| 05529000 | des_plaines | 930 | 1008 | 364 | 0.391 | 566 | 0.56 | 1.08 | 2.00 |  |
| 05528500 | des_plaines | 954 | 1025 | 320 | 0.336 | 634 | 0.62 | 1.07 | 2.26 |  |
| 05536255 | isolated_calumet | 1025 | 990 | 291 | 0.284 | 734 | 0.74 | 0.97 | 2.89 |  |
| 04087220 | root_river | 929 | 990 | 303 | 0.326 | 626 | 0.63 | 1.07 | 2.33 |  |
| 04087240 | root_river | 911 | 978 | 285 | 0.313 | 626 | 0.64 | 1.07 | 2.39 |  |
| 05551200 | fox_river | 980 | 996 | 289 | 0.295 | 692 | 0.69 | 1.02 | 2.64 |  |
| 05551700 | fox_river | 947 | 1010 | 269 | 0.284 | 678 | 0.67 | 1.07 | 2.59 |  |
| 05427948 | isolated_wi | 963 | 922 | 101 | 0.105 | 862 | 0.94 | 0.96 | 8.64 |  |
| 05539000 | isolated_hickory | 1022 | 1008 | 321 | 0.314 | 701 | 0.70 | 0.99 | 2.57 |  |
| 05540060 | isolated_kress | 978 | 1026 | 290 | 0.297 | 688 | 0.67 | 1.05 | 2.55 |  |

Units are mm/yr. Q is all NWIS days, including estimated (a volume estimate); the measured-days-only Q is in
the CSV. The flag tests were P − Q > PET, Q > P, and E/P outside the Fu envelope for ω 1.5-4.

- **18 of 19 close comfortably:** Fu ω 2.0-2.9, (P − Q)/PET 0.56-0.74, and no P − Q > PET.
- **Pheasant Branch (05427948): hard to close.** P − Q = 862 mm against PET = 922 mm. Actual ET would have to be
  93% of potential in a humid, partly urban basin (Fu ω = 8.6, far outside the usual range). That's not strictly
  impossible, but implausible. The likely cause is that part of the published 46.9 km² drainage area doesn't
  contribute (glacial, internally drained depressions), so mm-runoff is understated. Not verified against USGS
  contributing-area data. **Decision needed.**

## 3. Parameters at their bounds: Long Cr and Suwanee Cr

From the single-seed run1 model (trained on the 20-catchment set that still included 02146750), WY1986-2023.
Share of component-days within 2% of a bound, and share of days on which the mean over the 16 components is within
2% of a bound. Only parameters with more than 5% of component-days at a bound are listed.

| STAID | Parameter | Bounds | Mean | Share of component-days at lower / upper bound | Share of days (component mean) at lower / upper bound |
|---|---|---|---|---|---|
| 02142900 | parBETA | [1, 6] | 3.236 | 0% / 6% | 0% / 0% |
| 02142900 | parFC | [50, 1000] | 915.503 | 0% / 25% | 0% / 0% |
| 02142900 | parK0 | [0.05, 0.9] | 0.731 | 0% / 6% | 0% / 0% |
| 02142900 | parK1 | [0.01, 0.5] | 0.472 | 0% / 19% | 0% / 0% |
| 02142900 | parK2 | [0.001, 0.2] | 0.053 | 12% / 0% | 0% / 0% |
| 02142900 | parLP | [0.2, 1] | 0.935 | 0% / 19% | 0% / 0% |
| 02142900 | parUZL | [0, 100] | 22.597 | 6% / 0% | 0% / 0% |
| 02334885 | parBETA | [1, 6] | 3.254 | 0% / 12% | 0% / 0% |
| 02334885 | parFC | [50, 1000] | 975.422 | 0% / 72% | 0% / 68% |
| 02334885 | parK1 | [0.01, 0.5] | 0.465 | 0% / 6% | 0% / 0% |
| 02334885 | parK2 | [0.001, 0.2] | 0.032 | 19% / 0% | 0% / 0% |
| 02334885 | parLP | [0.2, 1] | 0.906 | 0% / 19% | 0% / 0% |
| 02334885 | parUZL | [0, 100] | 19.282 | 38% / 0% | 0% / 0% |

- **Suwanee Cr: FC is effectively pinned at its upper bound** (1,000 mm). 72% of component-days are at the bound,
  and the component mean is at the bound on 68% of days. UZL is at 0 for 38% of component-days.
- **Long Cr:** FC is near the upper bound for 25% of component-days, K1 and LP for 19%. The component mean is
  never pinned.

**On the bounds** (none changed):

- **The FC upper bound of 1,000 mm is the binding one,** and only for Suwanee. It's the standard HBV-light /
  dPLHBV range. A deep-saprolite Piedmont basin may want more soil storage than that, but FC also trades off
  against LP, K1 and K2. A pinned FC in one catchment is more likely structural compensation (for example, for
  deep groundwater storage the model lacks) than a reason to widen the range.
- **Any change to a bound would have to apply to every catchment and every model (A, B, C),** and would change
  the published parameterization Model A is meant to reproduce.
- **Recommendation: keep the bounds.** Report Suwanee's pinned FC as a known limitation, and check whether it
  persists across seeds.

## Decisions needed before training

1. **Youngs Cr (03362000):** statistical step-change flag, but in the direction of the land-use effect, with growing
   effluent as a possible contributor. Keep as a normal member, keep with a caveat, or exclude?
2. **Pheasant Branch (05427948):** water balance hard to close (likely non-contributing drainage area). Keep with a
   caveat, or exclude?
3. **FC bound:** keep at [50, 1000] (recommended), or revise for every catchment and model?

## Decisions (2026-11-15) and follow-up

| # | Item | Decision |
|---|---|---|
| 1 | **Youngs Cr** | **Kept with a caveat.** Excluding a catchment because its runoff rose with urbanization would select against the hypothesis. The step may be partly growth in wastewater effluent (5% of flow); the two cannot be separated. |
| 2 | **FC bound** | **Kept at [50, 1000] everywhere.** Baseline recorded: Suwanee's FC sits at the ceiling on 68% of days under Model A. |
| 3 | **Pheasant Branch** | USGS contributing area 17.08 mi² (44.2 km²) vs GAGES-II 46.9 km². Now used for runoff depth and the area attribute; dataset rebuilt. Corrected: Q 107 mm/yr, RR 0.111, (P − Q)/PET 0.928, **Fu ω 8.0**. **Still fails to close** (ω = 4 would need ~24 km² effective area). Decision pending. |

**Other drainage-area discrepancies (flagged, not acted on):** NWIS total area vs GAGES-II differs for Youngs Cr
(277.1 km² vs 260.4 km², +6%) and Buffalo Cr (50.8 km² vs 58.1 km², -13%; NHDPlus HR agrees with NWIS). Their mm-runoff may be biased by the
same percentage.

### Pheasant Branch: decision (2026-11-15)

**Excluded from the main comparison; reported separately.**

- **Rule, applied to all catchments:** a catchment is excluded if, after any verifiable drainage-area correction,
  its training-period P − Q exceeds ~90% of PET. Its streamflow target is then not reconcilable with the forcing.
- **Pheasant Branch:** 93% of PET (Fu ω 8.0). Every other main-set catchment is at 56-74%.
- **Main comparison set: 18 catchments.**

## Drainage-area check: Youngs Cr and Buffalo Cr (2026-11-15)

**Decision rule (set by the user):**
- If NHDPlus HR agrees with GAGES-II, keep GAGES-II and disclose the mismatch.
- If NHDPlus HR agrees with USGS, stop and report. Switching would require rederiving land-use fractions and
  nested-pair areas, which is an explicit decision.

Table: `area_check_youngs_buffalo.csv`. All areas in km².

| Gauge | GAGES-II | USGS NWIS total (c. 1970 / 1975) | NHDPlus HR snapped | NLDI polygon (used for land use and Daymet) | Runoff-depth change if switched to USGS | Fu ω under GAGES-II / USGS / HR |
|---|---|---|---|---|---|---|
| **Youngs Cr 03362000** | 260.4 | 277.1 (+6.4%) | **257.6 (−1.1%)** | 281.5 (+8.1%) | −6.0% | 2.28 / 2.42 / 2.25 |
| **Buffalo Cr 05528500** | 58.1 | 50.8 (−12.6%) | **50.5 (−13.1%)** | 59.1 (+1.7%) | +14.5% | 2.26 / 2.04 / 2.03 |

**USGS metadata:**

- **Both USGS figures are *total* drainage areas.** NWIS lists no contributing area for either gauge.
- **There is no delineation date** in the NWIS / Water Data API metadata. The water-data reports date the last
  revisions:

  | Gauge | Area in WDR 2005 | Last drainage-area revision |
  |---|---|---|
  | Youngs Cr | 107 mi² | WSP 2109, c. 1970 |
  | Buffalo Cr | 19.6 mi² | WDR IL-75-1, 1975 |

  Both are older, map-based delineations than GAGES-II (2011).

**Outcome:**

- **Youngs Cr: keep GAGES-II, with a disclosed caveat.** NHDPlus HR (257.6) agrees with GAGES-II (260.4) within
  1.1%. The water balance closes under every area. Note also that the NLDI polygon used for land use and Daymet is
  8% larger than the GAGES-II area.
- **Buffalo Cr: STOP. NHDPlus HR (50.5) agrees with USGS (50.8), not with GAGES-II (58.1).**
  - The water balance closes under either area: ω 2.26 with GAGES-II, 2.04 with USGS.
  - Switching to ~50.6 km² would raise runoff depth by about 15%.
  - The NLDI polygon (59.1 km²) that land-use fractions and Daymet use agrees with the *larger* figure. Switching
    would therefore also mean rederiving the polygon and land use, and checking nested-pair areas (Buffalo Cr is
    nested in 05529000).
  - **Not switched; decision pending. Multi-seed training is on hold.**

## Buffalo Cr rebuilt on NHDPlus HR (2026-11-15)

**Outline:** `preprocessing/acquisition/hr_basin.py`. The union of NHDPlus HR `NHDPlusCatchment` polygons upstream
of the Phase 1 snapped outlet (NHDPlusID 22000800016551), found by walking `NHDPlusFlow` in reverse:

- 100 catchments, 50.5 km². That equals both the sum of catchment `AreaSqKm` and VAA `TotDASqKm` at the outlet.
- The method and source are recorded in the dataset file (`basin_outline_source`, `basin_outline_method`,
  `runoff_area_source`).
- The previous NLDI outline is kept as `basin_nldi.geojson`.

**Recomputed:**

- Annual NLCD (re-clipped to the new bounding box), land-use fractions and lag features.
- The Daymet centroid series.
- The gridMET-calibrated PET, using the training period only.
- Training-period climate attributes, `log_area_km2`, and runoff depth (new area 50.5 km²).
- Land-use definitions are unchanged.

**Not recomputable:** GAGES-II soil and topography attributes remain averages over the GAGES-II polygon.

| Buffalo Cr (05528500) | Old (GAGES-II area / NLDI outline) | New (NHDPlus HR) |
|---|---|---|
| Area for runoff / outline (km²) | 58.1 / 59.1 | 50.5 / 50.5 |
| Urban 1985 → 2023 (%) | 42.7 → 54.7 | 47.2 → 60.5 |
| Major-transition years | 8 | 7 |
| Calibrated PET, train (mm/yr) | 1,025 | 1,055 |
| Training water balance: Q, RR, (P − Q)/PET, Fu ω | 320 mm, 0.336, 0.62, 2.26 | 369 mm, 0.386, 0.56, 2.00 |
| Step screen: change point, Pettitt p, RR before → after, difference p vs neighbour, verdict | WY2006, 0.023, 0.327 → 0.400, 0.25, caveat | WY2006, 0.023, 0.376 → 0.459, 0.15, **caveat** (regional post-2006 rise) |
| Effluent share | 0% | 0% (no plants in either outline) |

**Nesting check** (Des Plaines cluster): the new outline lies 99.9% inside the 05529000 outline (old 100%).

- The incremental Des Plaines area beyond Buffalo goes from 890.3 to 898.9 km².
- Cluster edges and `nested_pairs.csv` are **unchanged**: edges come from the HR flow trace, which is unaffected.
- **The cluster structure is intact.**

**Re-evaluated caveat:** a regional post-2006 runoff-ratio rise. The drainage-area caveat is resolved.

## Outline consistency check, all 18 main-set catchments (2026-11-15)

The outline used for land use and weather is compared with the NHDPlus HR snapped area; flagged if they differ by
more than 5%. Table: `outline_consistency.csv`. Land-use sensitivity: `outline_landuse_sensitivity.csv`. Areas in
km².

| STAID | Cluster | GAGES-II | NHDPlus HR | USGS total | Outline used (source) | Outline vs HR | Flag |
|---|---|---|---|---|---|---|---|
| 02146600 | charlotte | 100.2 | 100.2 | 100.0 | 111.4 (nldi) | +11.2% | **yes** |
| 02142900 | charlotte | 42.6 | 42.4 | 42.5 | 44.5 (nldi) | +5.0% |  |
| 02334885 | atlanta | 122.1 | 122.1 | 122.0 | 122.0 (nldi) | -0.1% |  |
| 02337000 | atlanta | 617.6 | 616.2 | 616.4 | 628.0 (nldi) | +1.9% |  |
| 03362500 | indiana | 1221.9 | 1224.9 | 1227.7 | 1228.9 (nldi) | +0.3% |  |
| 03361850 | indiana | 204.0 | 202.3 | 204.1 | 214.4 (nldi) | +6.0% | **yes** |
| 03362000 | indiana | 260.4 | 257.6 | 277.1 | 281.5 (nldi) | +9.3% | **yes** |
| 05527800 | des_plaines | 317.7 | 311.2 | 318.6 | 318.4 (nldi) | +2.3% |  |
| 05528000 | des_plaines | 603.8 | 569.7 | 600.9 | 606.5 (nldi) | +6.5% | **yes** |
| 05529000 | des_plaines | 943.1 | 890.6 | 932.4 | 949.4 (nldi) | +6.6% | **yes** |
| 05528500 | des_plaines | 58.1 | 50.5 | 50.8 | 50.5 (nhdplushr) | +0.0% |  |
| 05536255 | isolated_calumet | 60.3 | 63.8 | 60.9 | 65.9 (nldi) | +3.3% |  |
| 04087220 | root_river | 128.1 | 125.7 | 127.4 | 130.9 (nldi) | +4.1% |  |
| 04087240 | root_river | 491.4 | 476.8 | 492.1 | 498.1 (nldi) | +4.5% |  |
| 05551200 | fox_river | 134.0 | 132.9 | 133.9 | 136.3 (nldi) | +2.5% |  |
| 05551700 | fox_river | 182.2 | 143.5 | 181.8 | 190.1 (nldi) | +32.5% | **yes** |
| 05539000 | isolated_hickory | 278.9 | 281.4 | 278.4 | 282.4 (nldi) | +0.4% |  |
| 05540060 | isolated_kress | 48.6 | 37.4 | 46.9 | 49.0 (nldi) | +30.9% | **yes** |

**Flagged catchments: how the land-use fractions would change under an outline matching NHDPlus HR**

Built with the same HR method as Buffalo (`data/raw/_nhdplushr/<hu4>/basins/`), applied to the same NLCD rasters.

| STAID | Which source disagrees | Urban 1985: current → HR | Urban 2023: current → HR | Urban change 1985-2023: current → HR | Max abs. difference, any category, any year |
|---|---|---|---|---|---|
| 02146600 | outline is the outlier (GAGES-II, HR, USGS agree at ~100) | 33.9 → 33.7 | 52.6 → 53.0 | +18.6 → +19.4 pp | 2.1 pp |
| 03361850 | outline is the outlier (GAGES-II, HR, USGS agree at ~203) | 16.4 → 16.9 | 32.5 → 33.6 | +16.1 → +16.8 pp | 1.1 pp |
| 03362000 | outline and USGS (c. 1970) vs GAGES-II and HR | 11.6 → 11.8 | 25.9 → 26.7 | +14.4 → +14.9 pp | 0.9 pp |
| 05528000 | HR is the low outlier (GAGES-II, USGS, outline agree) | 13.0 → 12.7 | 25.7 → 25.0 | +12.7 → +12.3 pp | 0.9 pp |
| 05529000 | HR is the low outlier (GAGES-II, USGS, outline agree) | 21.0 → 21.0 | 36.0 → 35.9 | +15.1 → +14.8 pp | 0.7 pp |
| 05551700 | HR is the low outlier (GAGES-II 182, USGS 182, outline 190 vs HR 143) | 11.3 → 11.7 | 30.9 → 29.6 | +19.6 → +17.9 pp | 2.2 pp |
| 05540060 | HR is the low outlier (GAGES-II 49, USGS 47, outline 49 vs HR 37) | 29.7 → 32.9 | 55.0 → 52.6 | +25.3 → +19.8 pp | 4.5 pp |

**Reading:**

- **Land-use fractions are insensitive to the outline for 6 of the 7 flagged catchments.** The largest difference
  in any category and year is 0.7-2.2 pp, and the 1985-2023 urban change moves by 0.4-1.7 pp.
- **Kress Cr is the exception:** up to 4.5 pp, and its urban change would drop from +25.3 to +19.8 pp. But for
  Kress the HR area (37.4 km²) is itself the outlier against GAGES-II (48.6), USGS (46.9) and the outline (49.0).
- **The flags fall into two groups:**
  - the outline is larger than three agreeing sources: Sardis +11%, Buck +6% (and Youngs, where USGS's old value
    sides with the outline);
  - NHDPlus HR is the low outlier against GAGES-II, USGS and the outline: Gurnee and Des Plaines −6%, Blackberry
    −21%, Kress −23%. That is likely HR network topology in flat, ditched terrain.
- **Nothing was changed for these 7. The decision is per catchment; multi-seed training is on hold.**

## Outline-consistency rule and decisions (2026-11-15)

**Rule.**
- **Rebuild** a catchment on the NHDPlus HR outline only if its outline disagrees by more than 5% with the area
  that the majority of the other independent sources (GAGES-II, USGS total, NHDPlus HR) agree on.
- **Keep** the current outline when it agrees with at least two of the other three, and disclose the mismatch.
- **Residual clause** (added 2026-11-15): where the HR outline itself sits within about 6% of the GAGES-II/USGS pair
  after a rebuild, HR is used and the residual is disclosed.

**Applied:**

| Catchment | Decision | Outcome |
|---|---|---|
| **McAlpine at Sardis (02146600)** | rebuilt on NHDPlus HR | 111.4 → 100.2 km² |
| **Buck Cr (03361850)** | rebuilt on NHDPlus HR | 214.4 → 202.3 km² |
| Des Plaines nr Gurnee, Des Plaines nr Des Plaines, Blackberry Cr, Kress Cr | outline kept, mismatch disclosed | each outline agrees with GAGES-II and USGS |
| **Youngs Cr** | outline kept per the explicit decision | **conflicts with the rule** (see below) |

**Sardis and Buck rebuilds** use the same method as Buffalo Cr. Old vs new:

| | Sardis 02146600 | Buck 03361850 |
|---|---|---|
| Urban 1985 → 2023 (%) | 33.9 → 52.6 became 33.7 → 53.0 | 16.4 → 32.5 became 16.9 → 33.6 |
| Major-transition years | 16 → 17 | 11 → 11 |
| Runoff area (km²) | 100.2 → 100.2 | 204.0 → 202.3 |
| Training runoff ratio | 0.348 → 0.348 | 0.375 → 0.378 |
| Fu ω | 2.20 → 2.20 | 2.29 → 2.28 |
| Step-change verdict | normal → normal | normal → normal |
| Effluent | 0% → 0% | 2.3% → 2.3% |

- **Indiana cluster:** Buck's new outline lies 99.0% inside Sugar Cr's outline (the remainder is a boundary sliver
  between the HR and NLDI delineations). Edges and `nested_pairs.csv` are **unchanged**; the cluster structure is
  intact.
- **No step-change verdict changed** across the 18.

**Youngs Cr: rule vs decision conflict.** GAGES-II (260.4) and NHDPlus HR (257.6) agree. The outline (281.5) differs
from them by ~8% and agrees only with the c. 1970 USGS figure (277.1), i.e. one of the three other sources. Under the
written rule, Youngs Cr would be rebuilt. The decision list says keep. Its land use is insensitive either way (max
0.9 pp; urban change +14.4 vs +14.9 pp). **Pending confirmation before the dataset is frozen.**

**Registered sensitivity check, for final evaluation (not run now):** rerun Kress Cr (05540060) under its NHDPlus HR
outline and report whether the model ranking changes. Kress's urban change is outline-sensitive: +25.3 pp under the
current outline vs +19.8 pp under HR.

## Youngs Cr rebuilt; rule applied to all 18 (2026-11-15)

**Youngs Cr (03362000)** was rebuilt on its NHDPlus HR outline under the rule (281.5 → 257.6 km²). The earlier
"keep" listing was corrected by the user. Old vs new:

| Measure | Old | New |
|---|---|---|
| Urban 1985 → 2023 (%) | 11.6 → 25.9 | 11.8 → 26.7 |
| Major-transition years | 4 | 5 |
| Training runoff ratio | 0.376 | 0.380 |
| Fu ω | 2.28 | 2.26 |
| Step screen | change after WY2001, Pettitt p = 0.003, RR 0.359 → 0.467, difference p = 0.002 | change after WY2001, p = 0.004, RR 0.363 → 0.470, difference p = 0.003 |
| Step-change verdict | flag for review | flag for review (kept with its caveat, as decided) |
| Effluent | 5.0% | 5.0% |

- **Nesting:** 99.3% inside Sugar Cr's outline. Edges and `nested_pairs.csv` are unchanged.
- **No other verdict changed.**

### Rule application, all 18 main-set catchments (`outline_rule_application.csv`)

A source "agrees" if the original outline is within 5% of its area. Areas in km².

| STAID | Cluster | Original outline | GAGES-II | USGS | NHDPlus HR | Sources agreeing with outline | Outcome | Consistent with rule |
|---|---|---|---|---|---|---|---|---|
| 02146600 | charlotte | 111.4 | 100.2 | 100.0 | 100.2 | none | rebuilt on NHDPlus HR | yes |
| 02142900 | charlotte | 44.5 | 42.6 | 42.5 | 42.4 | GAGES-II, USGS, HR | kept | yes |
| 02334885 | atlanta | 122.0 | 122.1 | 122.0 | 122.1 | GAGES-II, USGS, HR | kept | yes |
| 02337000 | atlanta | 628.0 | 617.6 | 616.4 | 616.2 | GAGES-II, USGS, HR | kept | yes |
| 03362500 | indiana | 1228.9 | 1221.9 | 1227.7 | 1224.9 | GAGES-II, USGS, HR | kept | yes |
| 03361850 | indiana | 214.4 | 204.0 | 204.1 | 202.3 | none | rebuilt on NHDPlus HR | yes |
| 03362000 | indiana | 281.5 | 260.4 | 277.1 | 257.6 | USGS | rebuilt on NHDPlus HR | yes |
| 05527800 | des_plaines | 318.4 | 317.7 | 318.6 | 311.2 | GAGES-II, USGS, HR | kept | yes |
| 05528000 | des_plaines | 606.5 | 603.8 | 600.9 | 569.7 | GAGES-II, USGS | kept | yes |
| 05529000 | des_plaines | 949.4 | 943.1 | 932.4 | 890.6 | GAGES-II, USGS | kept | yes |
| 05528500 | des_plaines | 59.1 | 58.1 | 50.8 | 50.5 | GAGES-II | rebuilt on NHDPlus HR | yes |
| 05536255 | isolated_calumet | 65.9 | 60.3 | 60.9 | 63.8 | HR | kept | **NO** |
| 04087220 | root_river | 130.9 | 128.1 | 127.4 | 125.7 | GAGES-II, USGS, HR | kept | yes |
| 04087240 | root_river | 498.1 | 491.4 | 492.1 | 476.8 | GAGES-II, USGS, HR | kept | yes |
| 05551200 | fox_river | 136.3 | 134.0 | 133.9 | 132.9 | GAGES-II, USGS, HR | kept | yes |
| 05551700 | fox_river | 190.1 | 182.2 | 181.8 | 143.5 | GAGES-II, USGS | kept | yes |
| 05539000 | isolated_hickory | 282.4 | 278.9 | 278.4 | 281.4 | GAGES-II, USGS, HR | kept | yes |
| 05540060 | isolated_kress | 49.0 | 48.6 | 46.9 | 37.4 | GAGES-II, USGS | kept | yes |

- **Kress, Blackberry, Gurnee and Des Plaines nr Des Plaines** are kept: each outline agrees with GAGES-II and USGS.
- **Butterfield Cr (05536255) is not yet consistent with the rule.**
  - Its outline (65.9 km²) agrees only with NHDPlus HR (63.8, +3.3%).
  - GAGES-II (60.3) and USGS (60.9) agree on about 60.6 km², and the outline differs from that by about 8.7%.
  - Under the written rule it should be rebuilt on NHDPlus HR. The earlier check (outline vs HR only) didn't flag
    it.
  - **Caveat:** the HR outline is itself ~5.3% above the GAGES-II/USGS majority, so a rebuild would narrow the gap
    but not close it.
  - **Pending decision; the freeze is on hold.**
