# Phase 1: Catchment screening and data acquisition

Run date: 2026-11-13. Scripts: `preprocessing/acquisition/`. Raw data: `data/raw/<STAID>/` (gitignored; each
folder has a sha256 `manifest.json`, copied to `catchments/<STAID>_manifest.json`).

## Selected catchments (22)

The first round selected 8 catchments in 3 clusters; the expansion round (below) added 14. Connectivity is from the
NHDPlus HR trace (`topology_verification.md`), which agrees with the NLDI flags on all 53 pool gauges it covered.

### Five counts per cluster (`cluster_metrics.csv`)

| Cluster | 1. Catchments | 2. Directed edges | 3. Multi-level chain (counts as a cluster) | 4. Connected | 5. Nested pairs |
|---|---|---|---|---|---|
| des_plaines (IL/WI) | 4 | 3 | **yes**: 05527800 → 05528000 → 05529000 | 4 | 4 |
| calumet (IL/IN) | 4 | 3 | **yes**: 05536255 → 05536275 → 05536290 | 4 | 4 |
| indiana | 3 | 2 | no (two tributaries into one outlet) | 3 | 2 |
| charlotte | 3 | 1 | no | 2 | 1 |
| root_river (WI) | 2 | 1 | no | 2 | 1 |
| atlanta | 2 | 0 | no (shared network only) | 0 | 0 |
| fox_river (IL) | 2 | 0 | no (shared network only) | 0 | 0 |
| isolated_tx | 1 | 0 | no | 0 | 0 |
| isolated_wi | 1 | 0 | no | 0 | 0 |
| **Total** | **22** | **10** | **2 clusters** | **15** | **12** |

Every nested (upstream ⊂ downstream) pair, including transitive ones, is listed in `nested_pairs.csv`. Use it for
incremental drainage area, and never split a pair across train and test:

- des_plaines: 05527800⊂05528000, 05527800⊂05529000, 05528000⊂05529000, 05528500⊂05529000
- calumet: 05536255⊂05536275, 05536255⊂05536290, 05536275⊂05536290, 05536195⊂05536290
- indiana: 03361850⊂03362500, 03362000⊂03362500
- charlotte: 02146600⊂02146750
- root_river: 04087220⊂04087240

### Catchments

| Cluster | STAID | Name | km² | NWIS 1985-2023 (longest gap, % est.) | Developed 1985→2023 | Daymet points |
|---|---|---|---|---|---|---|
| charlotte | 02146750 | McAlpine Cr below McMullen | 238 | 1.000 (0 d, 2.0%) | +27.3 pp | 1 |
| charlotte | 02146600 | McAlpine Cr at Sardis Rd | 100 | 1.000 (0 d, 1.6%) | +20.8 | 1 |
| charlotte | 02142900 | Long Cr nr Paw Creek | 43 | 0.998 (30 d, 3.8%) | +43.8 | 1 |
| atlanta | 02334885 | Suwanee Cr | 122 | 1.000 (0 d, 1.4%) | +50.9 | 1 |
| atlanta | 02337000 | Sweetwater Cr | 618 | 1.000 (0 d, 1.3%) | +24.5 | 6 |
| indiana | 03362500 | Sugar Cr nr Edinburgh | 1222 | 1.000 (0 d, 5.9%) | +8.5 | 14 |
| indiana | 03361850 | Buck Cr at Acton | 204 | 1.000 (0 d, 8.1%) | +17.3 | 1 |
| indiana | 03362000 | Youngs Cr | 260 | 1.000 (0 d, 12.0%) | +14.4 | 1 |
| des_plaines | 05527800 | Des Plaines R at Russell | 318 | 1.000 (0 d, 12.5%) | +12.3 | 1 |
| des_plaines | 05528000 | Des Plaines R nr Gurnee | 604 | 1.000 (0 d, 2.3%) | +13.5 | 8 |
| des_plaines | 05529000 | Des Plaines R nr Des Plaines | 943 | 1.000 (0 d, 6.4%) | +14.9 | 12 |
| des_plaines | 05528500 | Buffalo Cr nr Wheeling | 58 | 1.000 (1 d, 11.9%) | +9.5 | 1 |
| calumet | 05536255 | Butterfield Cr at Flossmoor | 60 | 1.000 (0 d, 9.4%) | +15.6 | 1 |
| calumet | 05536275 | Thorn Cr at Thornton | 268 | 1.000 (0 d, 3.1%) | +10.1 | 1 |
| calumet | 05536290 | Little Calumet R at South Holland | 558 | 1.000 (0 d, 6.2%) | +8.5 | 6 |
| calumet | 05536195 | Little Calumet R at Munster | 254 | 1.000 (0 d, 16.1%) | +7.2 | 1 |
| root_river | 04087220 | Root R nr Franklin | 128 | 1.000 (0 d, 19.1%) | +11.0 | 1 |
| root_river | 04087240 | Root R at Racine | 491 | 1.000 (0 d, 7.8%) | +9.5 | 1 |
| fox_river | 05551200 | Ferson Cr nr St. Charles | 134 | 1.000 (0 d, 12.6%) | +27.8 | 1 |
| fox_river | 05551700 | Blackberry Cr nr Yorkville | 182 | 1.000 (0 d, 10.3%) | +23.8 | 1 |
| isolated_tx | 08061540 | Rowlett Cr nr Sachse | 311 | 1.000 (0 d, 0.7%) | +46.5 | 1 |
| isolated_wi | 05427948 | Pheasant Branch at Middleton | 47 | 1.000 (0 d, 1.6%) | +24.4 | 1 |

All 22 have 39 of 39 Annual NLCD years with full basin coverage, and complete 1980-2023 Daymet forcing.
Per-catchment detail is in `catchments/<STAID>.md`. Structured connectivity is in `selected_catchments.csv`
(`nested_upstream_selected`, `nested_downstream_selected`, `hr_downstream_selected`,
`shared_network_selected`).

## Expansion round (Part 2, 2026-11-13)

Every addition passed the same rules (encoded in `select_catchments.py`):

1. overlap completeness ≥ 0.95;
2. NLDI or NHDPlus HR basin area within 10% of GAGES-II (at least one independent delineation agrees);
3. major NPDES dischargers ≤ 1.0 per 100 km² (wastewater effluent grows with population and confounds land-use
   effects; 1.0 sits just above Suwanee Creek's 0.82, accepted in round 1);
4. connectivity from the HR trace.

Only 5 nested groups in the 186-gauge pool contain a chain of 3 or more levels: Upper Des Plaines, Calumet/Thorn,
North Branch Chicago, DuPage, and Reedy Creek FL. Only the first two keep a 3-level chain after the rules above.
None of the three round-1 clusters has a chain, and no pool gauge extends one: the HR trace over all pool gauges in
their HU4s found no further relations. They're kept for Models A/B/C but don't count toward the cluster total.

Connected additions came first (Des Plaines, Calumet, then the Root River pair). Four unconnected basins with strong
land-use signals and clean records were then added (Ferson and Blackberry Creeks, Rowlett Creek, Pheasant Branch).
Data quality had not dropped off by 22, but the remaining candidates were either effluent-affected, lower-signal,
or more isolated basins that wouldn't add connectivity, so I stopped there.

### Rejected in the expansion round (`rejected_candidates.csv`)

| Candidate | Reason |
|---|---|
| DuPage chain (05540060 → 05540095 → 05540130 → 05540500) | NPDES 2.0-2.95 on all but Kress Cr; Kress Cr alone would sit isolated inside rejected basins |
| North Branch Chicago chain (05535000 → 05535070 → 05536000 → 05536105) | Highland Park NPDES 1.94; Albany Ave 69% overlap; Lake Forest fails both area checks (NLDI 1.80, HR 1.63). The leftover Deerfield → Niles pair has little change (~82% developed by 1985) |
| Reedy Creek FL chain | No gauge passes both overlap and area checks |
| 05536215 Thorn Cr at Glenwood, 05536235 Deer Cr | NPDES 1.54 and 1.68 (they would otherwise extend the Calumet cluster) |
| 05527950 Mill Cr | 88% overlap (1,734-day gap); also fails both area checks |
| 04087030 / 04087120 Menomonee River pair | 17-21% estimated flows, modest change (7-11 pp); Root River pair preferred |
| 08181480 Leon Cr TX (rank 7) | crosses the Edwards Aquifer recharge zone (losing stream), poorly suited to HBV |
| 05539000 Hickory Cr IL, 06893300 Indian Cr KS | NPDES 1.43 and 1.46 |

### Compromises in the expansion

- **Chicago clusters were already heavily developed by 1985** (34-68% for Des Plaines and Calumet). Their 1985-2023
  change (7-16 pp) is smaller than Charlotte's or Atlanta's.
- **Several gauges have many estimated daily flows** (winter ice): Root R nr Franklin 19%, Little Calumet at
  Munster 16%, Des Plaines at Russell 12.5%, Ferson 12.6%, Buffalo 11.9%.
- **HR and NLDI disagree on some Chicago areas** (HR ratio 0.75-0.87 for Munster, South Holland and Buffalo; NLDI
  0.96-1.02). Flat urban drainage is hard to delineate. The NLDI basins we use agree with GAGES-II.
- **Rowlett Cr and Pheasant Branch weren't HR-traced.** Their HU4s (1203, 0709) contain no other selected gauge, so
  their isolation is from NLDI, which matched HR on every relation tested.
- **Daymet forcing for basins over 500 km² is a multi-point mean** (6-14 points). The grid yields at least
  ~1 point per 100 km², so Des Plaines (943 km²) got 12 and Sugar Cr (1,222 km²) got 14. The original 8 were
  re-pulled under the same rule; Sweetwater and Sugar Creek changed from a single centroid to 6- and 14-point means.

## Method

1. **Candidate pool (GAGES-II Sept 2011, conterminous US).** 9,067 gauges, filtered in this order (counts after
   each filter, from `pool_funnel.json`):

   | Filter | Remaining |
   |---|---|
   | `CLASS == Non-ref` (altered) | 7,120 |
   | `NLCD01_06_DEV >= 1%`: documented conversion to developed land 2001-2006 (top ~10% of non-ref) | 960 |
   | `DRAIN_SQKM` 25-1500 | 712 |
   | `ACTIVE09 == yes` | 623 |
   | `FLOWYRS_1990_2009 >= 18` | 288 |
   | `MAJ_NDAMS_2009 == 0` (no major dams) | 194 |
   | `STOR_NOR_2009 < 50` ML/km² (low reservoir storage) | **186** |

   The dam filters are there because HBV has no reservoir component, and regulation would otherwise be confounded
   with the land-use signal.

2. **Basins.** NLDI `/basin` polygons (NHDPlus-derived) were used, because the GAGES-II boundary zip on
   ScienceBase is truncated (always 142 of 205 MB). As a QA check, the NLDI/GAGES-II area ratio is reported;
   41 of 183 differ by more than 10%. All selected catchments are within 0.96-1.11. Three Florida candidates had
   no NLDI basin and were not screened further.
3. **Completeness, 1985-2023**, per candidate:
   - NWIS: daily mean discharge (00060/00003), fraction of days with a value, longest gap, % estimated.
   - Annual NLCD: windowed read of the 1985 and 2023 COGs, masked to the basin. This gives the valid-pixel
     fraction (1.0 everywhere) and % developed (classes 21-24) in both years. All 39 years are checked for each
     selected catchment after download.
   - Daymet: single-pixel API at a point inside the basin. Availability was 1.0 everywhere, as expected for CONUS.
   - `overlap_completeness` = min of the three. Candidates are ranked by it, then by developed change 1985-2023.
     151 of 183 have overlap ≥ 0.95, so in practice the NWIS record is what separates them.
4. **Connectivity** (NLDI navigation):
   - **Nested**: B's gauge is upstream of A's (`UT` navigation, `nwissite`). NLDI returns all sites on the same
     flowline in both directions, so those ties are broken by drainage area.
   - **Shared network**: not nested, but their downstream mainstems (`DM`, 100 km) share an NHDPlus flowline,
     i.e. both reach the same river within 100 km.
   - `nested_group` and `network_group` are connected components over those edges. The network relation is
     deliberately loose (one Chicago-area group has 26 members); `nested` is the strong one.
5. **Selection** (`select_catchments.py`, which also writes `rejected_candidates.csv` with reasons): nested sets
   were preferred where data were clean; the other criteria were strong 1985-2023 land-use change, minimal
   wastewater-effluent influence (GAGES-II `NPDES_MAJ_DENS`), and NLDI/GAGES-II area agreement.

## Trade-offs and compromises

- **Connectivity vs. data quality.** The largest nested sets were the Chicago-area DuPage, Des Plaines, Little
  Calumet and North Branch Chicago systems, plus Reedy Creek in Florida. They were rejected for wastewater
  effluent (DuPage), basins already heavily developed by 1985 (Chicago), or area mismatches and lake/wetland
  hydrology (Reedy Creek). The two nested sets selected (McAlpine pair; Sugar Creek with two tributaries) are
  clean but smaller.
- **Atlanta is connected only through the shared network, not nested.** Suwanee Creek has the strongest
  land-use signal in the whole pool (+51 pp). It and Sweetwater Creek both drain to the Chattahoochee, but
  neither lies inside the other.
- **Suwanee Creek has a major NPDES discharger in its basin** (density 0.82 per 100 km²). It was kept for its
  signal; it should be checked in Phase 6 if its results stand out.
- **Indiana cluster:** Sugar Creek (1222 km²) has the weakest change of the set (+8.5 pp) and is the largest
  basin. It's kept because it nests both tributaries. Youngs Creek has 12% estimated daily flows (winter ice).
  Small NPDES densities (0.16-0.49).
- **Long Creek (02142900)** has one 30-day NWIS gap.
- **Rowlett Creek TX (+46.5 pp)** was not selected. None of its network partners pass the data checks, so it
  would have been an unconnected singleton from a fourth region.
- **Regional bias:** all three clusters are humid, eastern/midwestern, suburbanizing basins. The study is a
  temporal case study of this setting, not a generalization across climates.

## Deviations from the plan

- **Basin polygons** come from NLDI, not the GAGES-II boundary shapefiles (truncated download, see above).
- **Annual NLCD** is read from the public Source Cooperative mirror of the USGS C1V1 COGs
  (`data.source.coop/kylebarron/usgs-landcover/annual-nlcd/c1/v1/cu/mosaic/`). The official
  `s3://usgs-landcover` bucket is requester-pays. These are byte copies of the USGS files; source URLs are in
  each manifest.
- **NWIS and Daymet start in 1980**, not 1985, to give HBV a warm-up period before the 1985-2023 analysis
  window. NLCD is 1985-2023 only.
- **Daymet is one single-pixel series per catchment, at the basin centroid,** not a gridded bounding-box subset.
  HBV is lumped per catchment, so one forcing series per basin is the intended level of detail. The
  single-pixel API (`daymet.ornl.gov/single-pixel/api`) needs no login. Every gridded route (THREDDS NCSS
  per-year files and the all-years dataset, OPeNDAP, and pydaymet `get_bygeom`, which uses the same server) now
  redirects to NASA Earthdata Login with a 401.
  - Each file is `daymet/daymet_v4_point_1980_2023.csv`: prcp, tmax, tmin and dayl (dayl is needed for Hamon
    PET), 16,060 daily rows with no missing values. Daymet omits Dec 31 in leap years; Phase 2 will need to
    fill that day when aligning with NWIS.
  - All 8 centroids fall inside their basins. Point coordinates, Daymet tile, cell elevation and Lambert
    conformal x/y are recorded under `steps.daymet` in each manifest.
  - One point represents larger basins less well than small ones, especially for convective summer rain in
    Sugar Creek (1222 km²) and Sweetwater Creek (618 km²).
  - Requests ran under `caffeinate -i`, spaced 5 s apart.

## Disk log

Expansion round: 16.1 GB free before, 15 GB after; NHDPlus HR peak transient use was one zip plus its flowline
table (0512: 2.4 + 0.9 GB). `data/raw` totals 554 MB: 246 MB for 22 catchments, 93 MB of NHDPlus HR caches, 88 MB
GAGES-II, 127 MB screening cache.


| Point | Free |
|---|---|
| Start of Phase 1 | 26 GB |
| After GAGES-II metadata (~60 MB) | 25 GB |
| After first catchment (10 MB) | 16 GB |
| Remaining 7 catchments (start → end) | 21 GB → 19 GB |

All 8 catchments together use **92 MB** in `data/raw/` (NLCD 3-31 MB per catchment, NWIS ~0.5 MB). The swings
in free space between steps (from −153 MB to +1.6 GB per step) are much larger than what was written.

The dip from 25 GB to about 13 GB, and the recovery to about 20 GB, is not from this project. iCloud sync processes (`fileproviderd`, `cloudd`, `bird`) were the busiest processes during the drop, and
iCloud Drive has "Optimize Mac Storage" on, so macOS most likely refilled the space freed earlier.
