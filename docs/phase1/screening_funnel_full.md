# Screening funnel and selection history (complete)

Compiled 2026-12-02 by the status audit from committed files. Every number names its source. Nothing was re-run.

## 1. Pool construction: GAGES-II filters (9,067 → 186)

Source: `docs/phase1/pool_funnel.json` (written by `preprocessing/acquisition/screen_catchments.py`), described in
`docs/phase1/README.md` ("Candidate pool").

| Stage | Filter | Gauges remaining | Removed at this stage |
|---|---|---|---|
| 0 | GAGES-II Sept 2011, conterminous US | 9,067 | |
| 1 | `CLASS == Non-ref` (altered) | 7,120 | 1,947 |
| 2 | `NLCD01_06_DEV >= 1%` (developed-land change 2001-2006): **the only urbanization cutoff in the funnel** | 960 | 6,160 |
| 3 | `DRAIN_SQKM` 25-1,500 km² | 712 | 248 |
| 4 | `ACTIVE09 == yes` | 623 | 89 |
| 5 | `FLOWYRS_1990_2009 >= 18` | 288 | 335 |
| 6 | `MAJ_NDAMS_2009 == 0` (no major dams) | 194 | 94 |
| 7 | `STOR_NOR_2009 < 50` ML/km² (low reservoir storage) | **186** | 8 |

## 2. Screening of the 186-gauge pool

Source: `docs/phase1/screening_ranked.csv` (186 rows), `docs/phase1/README.md`.

| Stage | Count | Source |
|---|---|---|
| Pool | 186 | `screening_ranked.csv` |
| With an NLDI basin, so screened further (3 Florida gauges had none) | 183 | README ("Basins"); `area_ratio_nldi_gages` non-null in 183 rows |
| Overlap completeness ≥ 0.95 (NWIS, Annual NLCD and Daymet, 1985-2023) | 151 of 183 | README ("151 of 183 have overlap ≥ 0.95"); `overlap_completeness` column |
| NLDI basin area within 10% of GAGES-II `DRAIN_SQKM` | 142 of 183 | README ("41 of 183 differ by more than 10%"); `area_ratio_nldi_gages` column |
| Both of the above | **116** | **derived by the audit from `screening_ranked.csv`, not recorded in an earlier doc** |

**From here, selection was a ranked, partly manual choice, not a per-rule funnel.**

- **Ranking:** candidates are ranked by overlap completeness, then by developed-land change 1985-2023
  (`dev_change_1985_2023`). Urbanization during the record is a **ranking criterion with no cutoff**, so it removes
  no gauges by itself.
- **Selection rules** (`select_catchments.py`; README "Expansion round"):
  1. overlap completeness ≥ 0.95;
  2. NLDI or NHDPlus HR area within 10% of GAGES-II;
  3. wastewater effluent ≤ 15% of mean flow, with 10-15% disclosed;
  4. connectivity from the NHDPlus HR trace.
- **Effluent:** measured volumetrically for **30 gauges only** (`docs/phase1/effluent_fraction.csv`): 8 above 15%
  (rejected), 4 in the 10-15% band (disclosed). The rest of the pool was never measured volumetrically. Round 1 used
  the GAGES-II `NPDES_MAJ_DENS` proxy.
- **Plausibility check:** applied to *wastewater-plant attribution* (a plant whose output exceeds the gauge's
  low flow is flagged), not to gauges. No gauge count is attached to it (README, "Data-quality resolutions" §1).
- **Imported water:** applied to one gauge, Rowlett Cr 08061540, which was excluded from the main comparison
  (`7c7824b`).
- **Explicitly rejected candidates:** 17, each with a reason, in `docs/phase1/rejected_candidates.csv`.

**No "retained after initial screening" count exists in the repo.** The only recorded counts between 186 and the
final 21 are those in the table above (183, 151, 142, and the audit-derived 116) and the selection stages below.

## 3. Selection history

Sources: git history and `docs/phase1/README.md` ("Final as of 2026-11-15. History of the selection").

| Step | Selected | Main comparison | Commit |
|---|---|---|---|
| Round 1 | 8 | 8 | `3fb9f5a` and earlier |
| Expansion round (HR-verified topology) | **22** | 22 | `e839842` |
| Effluent resolution: 3 effluent-heavy Calumet gauges removed (Thorn Cr at Thornton, Little Calumet at South Holland and at Munster), Hickory Cr added | 20 | 20 | `3553b86` (Hickory data `d31791c`) |
| Kress Cr added | **21** | 21 | `8e5c763` |
| Rowlett Cr excluded from the main comparison (imported water) | 21 | 20 | `7c7824b` |
| McAlpine Cr below McMullen excluded (gauge step change) | 21 | 19 | `4638bb2` |
| Pheasant Branch excluded (water balance cannot close) | 21 | **18** | `9e1b413` |

**"22" was the expansion-round selection stage, not a screening result.** It was later reduced to 21 by the effluent
resolution (−3 Calumet, +Hickory, +Kress). The final state is 21 selected: 18 main plus 3 excluded and reported
separately.

**Correction to slide text:** "22 retained after initial screening" is not supported by the repo. Use "186-gauge
pool → 21 selected (18 main + 3 reported separately)", optionally with the 151 / 142 / 116 screening counts.
