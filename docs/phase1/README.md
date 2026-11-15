# Phase 1: Catchment screening and data acquisition

Run date: 2026-11-13. Scripts: `preprocessing/acquisition/`. Raw data: `data/raw/<STAID>/` (gitignored; each
folder has a sha256 `manifest.json`, copied to `catchments/<STAID>_manifest.json`).

## Selected catchments (21; 18 in the main comparison)

Three catchments are kept as separately reported cases and excluded from the primary A/B/C comparison:

| Catchment | Reason | Details |
|---|---|---|
| **Rowlett Cr (08061540)** | imported-water confound | section 3 below |
| **McAlpine Cr below McMullen Cr (02146750)** | unexplained step change in the gauge record after WY1998 | decision 2026-11-15, evidence in `docs/phase3/charlotte/` |
| **Pheasant Branch (05427948)** | water balance cannot close: P − Q = 93% of PET after the contributing-area correction | decision 2026-11-15, `docs/phase3/pre_training_checks.md` |

McAlpine Cr at Sardis Rd (02146600) stays in, with a disclosed caveat (a smaller, non-significant decline).

Final as of 2026-11-15. History of the selection:
- The first round selected 8.
- The expansion round brought it to 22.
- The data-quality resolutions removed the 3 effluent-dominated Calumet gauges and added Hickory Creek and Kress
  Creek.

Connectivity is from the NHDPlus HR trace (`topology_verification.md`), which agrees with the NLDI flags on all 53
pool gauges it covered.

### Five counts per cluster, main comparison set (`cluster_metrics.csv`)

| Cluster | 1. Catchments | 2. Directed edges | 3. Multi-level chain (counts as a cluster) | 4. Connected | 5. Nested pairs |
|---|---|---|---|---|---|
| des_plaines (IL/WI) | 4 | 3 | **yes**: 05527800 → 05528000 → 05529000 | 4 | 4 |
| indiana | 3 | 2 | no (two tributaries into one outlet) | 3 | 2 |
| root_river (WI) | 2 | 1 | no | 2 | 1 |
| charlotte | 2 | 0 | no (its only edge went to the excluded 02146750) | 0 | 0 |
| atlanta | 2 | 0 | no (shared network only) | 0 | 0 |
| fox_river (IL) | 2 | 0 | no (shared network only) | 0 | 0 |
| isolated: calumet (Butterfield Cr), hickory, kress | 3 × 1 | 0 | no | 0 | 0 |
| **Total (main set)** | **18** | **6** | **1 cluster** | **9** | **7** |

Counts over all 21 selected catchments (including the three excluded) are in `cluster_metrics_all_selected.csv`
and `nested_pairs_all_selected.csv`.

Every nested (upstream ⊂ downstream) pair in the main set is in `nested_pairs.csv`. Use it for incremental
drainage area, and never split a pair across train and test:

- des_plaines: 05527800⊂05528000, 05527800⊂05529000, 05528000⊂05529000, 05528500⊂05529000
- indiana: 03361850⊂03362500, 03362000⊂03362500
- root_river: 04087220⊂04087240

### Catchments

| Cluster | STAID | Name | km² | NWIS any value / measured-only (1985-2023) | % estimated | Effluent % of mean flow | Developed 1985→2023 | Daymet pts |
|---|---|---|---|---|---|---|---|---|
| charlotte | 02146750 | Mcalpine Cr Below Mcmullen Cr Nr P **(excluded: gauge step change)** | 238 | 1.000 / **0.980** | 2.0 | 0.0 | +27.3 pp | 1 |
| charlotte | 02146600 | Mcalpine Cr At Sardis Road Near Ch | 100 | 1.000 / **0.984** | 1.6 | 0.0 | +20.8 pp | 1 |
| charlotte | 02142900 | Long Creek Near Paw Creek, Nc | 43 | 0.998 / **0.960** | 3.8 | 0.0 | +43.8 pp | 1 |
| atlanta | 02334885 | Suwanee Creek At Suwanee, Ga | 122 | 1.000 / **0.986** | 1.4 | 3.2 | +50.9 pp | 1 |
| atlanta | 02337000 | Sweetwater Creek Near Austell, Ga | 618 | 1.000 / **0.987** | 1.3 | 0.5 | +24.5 pp | 6 |
| indiana | 03362500 | Sugar Creek Near Edinburgh, In | 1222 | 1.000 / **0.941** | 5.9 | 3.5 | +8.5 pp | 14 |
| indiana | 03361850 | Buck Creek At Acton, Ind. | 204 | 1.000 / **0.919** | 8.1 | 2.3 | +17.3 pp | 1 |
| indiana | 03362000 | Youngs Creek Near Edinburgh Ind | 260 | 1.000 / **0.880** | 12.0 | 5.0 | +14.4 pp | 1 |
| des_plaines | 05527800 | Des Plaines River At Russell, Il | 318 | 1.000 / **0.875** | 12.5 | 0.0 | +12.3 pp | 1 |
| des_plaines | 05528000 | Des Plaines River Near Gurnee, Il | 604 | 1.000 / **0.977** | 2.3 | 9.1 | +13.5 pp | 8 |
| des_plaines | 05529000 | Des Plaines River Near Des Plaines | 943 | 1.000 / **0.936** | 6.4 | **11.8** (disclosed) | +14.9 pp | 12 |
| des_plaines | 05528500 | Buffalo Creek Near Wheeling, Il | 58 | 1.000 / **0.881** | 11.9 | 0.0 | +9.5 pp | 1 |
| isolated_calumet | 05536255 | Butterfield Creek At Flossmoor, Il | 60 | 1.000 / **0.906** | 9.4 | 0.0 | +15.6 pp | 1 |
| root_river | 04087220 | Root River Near Franklin, Wi | 128 | 1.000 / **0.809** | 19.1 | 0.0 | +11.0 pp | 1 |
| root_river | 04087240 | Root River At Racine, Wi | 491 | 1.000 / **0.922** | 7.8 | 0.0 | +9.5 pp | 1 |
| fox_river | 05551200 | Ferson Creek Near St. Charles, Il | 134 | 1.000 / **0.874** | 12.6 | 0.4 | +27.8 pp | 1 |
| fox_river | 05551700 | Blackberry Creek Near Yorkville, I | 182 | 1.000 / **0.897** | 10.3 | 5.3 | +23.8 pp | 1 |
| isolated_tx | 08061540 | Rowlett Ck Nr Sachse, Tx | 311 | 1.000 / **0.993** | 0.7 | **12.2** (disclosed) + ~1-11% irrigation return; **excluded from main comparison** | +46.5 pp | 1 |
| isolated_wi | 05427948 | Pheasant Branch At Middleton, Wi | 47 | 1.000 / **0.984** | 1.6 | 0.0 | +24.4 pp | 1 |
| isolated_hickory | 05539000 | Hickory Creek At Joliet, Il | 279 | 1.000 / **0.878** | 12.2 | **11.2** (disclosed) | +27.7 pp | 1 |
| isolated_kress | 05540060 | Kress Creek At West Chicago, Il | 49 | 0.978 / **0.894** | 8.6 | 0.0 | +23.9 pp | 1 |

- **"Measured-only"** excludes USGS-estimated days and is the figure that reflects real data availability. The
  "any value" figure is what earlier versions of this README reported as completeness.
- **Effluent** is wastewater as a share of mean streamflow, 2010-2023 (see the data-quality resolutions below).
- All 20 have 39 of 39 Annual NLCD years with full basin coverage, and complete 1980-2023 Daymet forcing.
- Per-catchment detail is in `catchments/<STAID>.md`, and all of these columns are in `selected_catchments.csv`.
- The removed Calumet catchments' docs are in `catchments/rejected/`, and their raw data in `data/raw/_rejected/`.

## Data-quality resolutions (2026-11-14)

### 1. Wastewater effluent, measured volumetrically

**Method.** The earlier screen used GAGES-II `NPDES_MAJ_DENS` (major dischargers per 100 km²). That counts
plants, not volume. It's replaced by effluent as a percentage of mean streamflow (`effluent_fraction.py`):

1. Find NPDES permits in each basin (EPA ECHO facility search, point-in-polygon).
2. Take each plant's monthly-average effluent flow (parameter 50050, "Effluent Gross", MO AVG) from its Discharge
   Monitoring Reports, 2010-2023. DMRs start around 2009.
3. Sum across plants (main outfall only) and divide by NWIS mean flow over the same years.

**Rule:**

- **> 15%**: rejected. Effluent is a first-order driver of flow.
- **10-15%**: accepted, with the share disclosed.
- **< 10%**: accepted.

**Attribution check.** Plants are located by facility address, which can differ from where they discharge. Every
material plant was checked against its permitted receiving water (ECHO Detailed Facility Report), and a basin
whose effluent would exceed measured flow in dry months is flagged automatically. Three misattributions were found
and are excluded in code (`MISATTRIBUTED`):

| Basin | Plant excluded | Reason |
|---|---|---|
| Suwanee Cr | Gwinnett County F. Wayne Hill WRC | discharges outside the basin; would have made effluent 70% of flow |
| Kress Cr | West Chicago, St. Charles Westside | discharge to the W Br DuPage and Mill Creek |
| Hickory Cr | Joliet Eastside STP | discharges to the Des Plaines R |

**Corrections after a second review (2026-11-14, prompted by the Rowlett Creek check).** Two more failure modes
were found and fixed, and every catchment was recomputed:

1. **Plants missed because their ECHO location is wrong.** `scan_missed_plants.py` now searches 0.1° around each
   basin for plants whose permitted receiving water names the gauge's stream. Every hit was reviewed; the reviews
   are recorded in `effluent_fraction.py`:
   - **Confirmed missed (added):** NTMWD Rowlett Creek Regional WWTP (TX0047911), ~18 MGD, inside the Rowlett basin
     upstream of the gauge (Census geocode of 1600 Los Rios Blvd, Plano). ECHO carries another plant's location
     for this permit. Rowlett Cr effluent goes from 0% to **12.2%**.
   - **Rejected:** NSWRD Waukegan WRF for Gurnee and Des Plaines. Its ~20 MGD outfall would exceed both gauges'
     low flows if it were upstream.
   - **Immaterial:** the remaining hits are downstream of the gauge, already counted, or under 1% of flow.
2. **Monthly-average flow reported under other labels.** Texas reports it as "DAILY AV" and North Carolina as
   "30DA AVG"; only "MO AVG" had been accepted, so those plants were silently counted as zero. All three labels
   are now accepted. This also surfaced Charlotte Water's McAlpine Creek WWMF (~42 MGD) inside the McAlpine
   below McMullen polygon. Its outfall must be downstream: gauge flow is below the plant's own output on most
   days (median flow 29 cfs vs 53+ cfs of effluent). It's excluded with that evidence, and McAlpine stays at ~0%.
3. **Automatic plausibility check.** Each plant whose median output exceeds the gauge's 25th-percentile flow is
   flagged, since it cannot be upstream. It flags Indian Cr KS's plant, which suggests that candidate's 35% may
   itself be a misattribution. Indian Cr is not in the selection and was not pursued.

**DuPage result: the rejection stands on the correct metric.**

| Gauge | Effluent % of mean flow | Median month | Driest 10% of months |
|---|---|---|---|
| DuPage R at Shorewood (17 plants) | **27.4%** | 32% | 76% |
| W Br DuPage nr Naperville | **25.5%** | 31% | 83% |
| W Br DuPage nr Warrenville | **33.3%** | 41% | 107% |
| Kress Cr | ~0% after attribution correction | | |

- **The main DuPage gauges are about double the 15% bound.** The largest plants (Naperville Springbrook, Glenbard,
  Woodridge-Greene Valley, Downers Grove) all discharge into the DuPage, so this doesn't hinge on attribution.
- **Warrenville's dry-month share above 100%** suggests one or two plants near it discharge just below the gauge.
  Even so, Naperville and Shorewood are well above 15% with or without them.
- **Kress Cr is now clean** and was added as an unconnected basin (2026-11-14). Compromises: a 311-day NWIS gap
  (97.8% overlap) and an HR area ratio of 0.77 (NLDI 1.01).

**Consequences for the rest of the selection:**

| Change | Gauges | Why |
|---|---|---|
| **Removed** | Calumet chain: Thorn Cr at Thornton 20.3%, Little Calumet at South Holland 21.3%, at Munster 26.6% | Thorn Creek Basin SD, Schererville and Dyer plants; also quarry dewatering at Thornton |
| Kept, now unconnected | Butterfield Cr (0%) | no effluent of its own |
| **Added** | Hickory Cr (11.2%, disclosed) | was rejected only on the density proxy; passes the volumetric rule |
| Disclosed | Des Plaines R nr Des Plaines (11.8%; 16% in the median month), Rowlett Cr (12.2%) | in the 10-15% band (Rowlett also has the open imported-water question) |
| Rejection confirmed | Thorn Cr at Glenwood 42.8%, Indian Cr KS 34.5% | over 15% |
| Not added | Deer Cr 11.9% | unconnected, +9.9 pp, 15% estimated flows |
| Still proxy-based | North Branch Chicago chain | not re-run volumetrically; it also fails on overlap and area |

**Limitations:**

- DMR history covers 2010-2023 only, so effluent shares in the 1980s-90s can't be measured this way. They were
  probably lower for growing suburbs, which means effluent also trends upward with development.
- Des Plaines R nr Des Plaines and Hickory Cr need this called out in the write-up.
- Three small Root River permits had no DMRs available from ECHO. Their last-year average flow (0.9 MGD
  combined) was used, which is under 1% of flow at Racine.

### 2. USGS-estimated daily flows

**The earlier completeness figures counted estimated days as present.** Any day with a numeric value counted,
including qualifier `A:e` (approved, estimated). Measured-only completeness is now reported next to it for every
catchment (table above):

| Gauge group | Measured-only completeness, 1985-2023 |
|---|---|
| Root R nr Franklin (lowest) | 0.809 |
| Ferson, Des Plaines at Russell, Hickory, Youngs, Buffalo, Blackberry | 0.87-0.90 |
| Charlotte, Atlanta, Rowlett, Pheasant Branch | 0.96-0.99 |

The estimated days are mostly December-March (up to 99% of a gauge's estimated days), i.e. ice-affected flow.

**Decision: mask estimated days.** They are treated as missing in both training and evaluation, never as ground
truth.

- **Why:** estimated values are USGS hydrographer reconstructions (interpolation, regression on nearby gauges),
  not measurements. Training on them would partly teach the model the USGS estimation method. That matters most
  in exactly the cold-season periods where HBV's snow and soil parameters are being identified.
- **Cost:**
  - Less winter data for the northern gauges (up to 19% of days at Root R nr Franklin). Winter performance will be
    evaluated on fewer days, which needs disclosing per catchment.
  - Masking can bias metrics toward non-winter conditions; Phase 6 should report seasonal metrics.
- **Implementation:**
  - `common.load_nwis()` returns `q_cfs`, the qualifier, an `estimated` flag and `q_cfs_measured` (NaN on
    estimated days). Phase 2 builds the training target from `q_cfs_measured`.
  - dMG's losses (`RmseCombLoss`, `NseBatchLoss`, `KgeBatchLoss`) already drop NaN targets
    (`mask = ~torch.isnan(target)`), so no model-side change is needed.
  - The raw estimated values stay on disk, flagged, for an optional sensitivity run.

### 3. Rowlett Creek: imported water (excluded from the main comparison)

**Treated as the same category of problem as wastewater effluent:** flow from outside the precipitation /
temperature / land-use mechanism the model represents.

- **Effluent (quantified): 12.2% of mean flow.** NTMWD Rowlett Creek Regional WWTP, upstream of the gauge.
  16.5% in the median month, 67% in the driest 10% of months.
- **Lawn-irrigation return flow from imported water (not quantifiable).** No published import, outdoor-use or
  return-flow volumes exist for this basin. NTMWD states only that ~50% of summer use is landscape watering.
  An order-of-magnitude bracket gives ~1-11% of mean flow, from:
  - a 2020 basin population of ~515,000 (area-weighted Census tracts);
  - 150-200 gal/person/day;
  - a 25-40% annual outdoor share;
  - 10-40% of outdoor water reaching the stream (Denver isotope studies suggest the upper end).
- **Combined: ~13-23% of mean flow**, straddling or exceeding the 15% rejection threshold. Both parts grew with
  population, alongside urbanization (urban 37% → 83%). The rising flow at this gauge cannot be cleanly attributed
  to land-use change.
- **Decision (2026-11-15): excluded from the primary Model A/B/C comparison and reported as a separate case.**
  Population growth drives both urbanization and imported-water inflow, so the catchment cannot separate "land
  use changed the hydrology" from "population growth added water". That is the same standard applied to DuPage
  and Calumet.
  - Its data remain built and kept.
  - `selected_catchments.csv` marks it `main_comparison = False`, with the reason.
  - **The main comparison set is 20 catchments.**

## Expansion round (Part 2, 2026-11-13)

Every addition passed the same rules (encoded in `select_catchments.py`):

1. overlap completeness ≥ 0.95;
2. NLDI or NHDPlus HR basin area within 10% of GAGES-II (at least one independent delineation agrees);
3. wastewater effluent ≤ 15% of mean flow, with 10-15% disclosed. This was originally a proxy of ≤ 1.0 major
   dischargers per 100 km², replaced on 2026-11-14 (see above);
4. connectivity from the HR trace.

**Chains.** Only 5 nested groups in the 186-gauge pool contain a chain of 3 or more levels: Upper Des Plaines,
Calumet/Thorn, North Branch Chicago, DuPage, and Reedy Creek FL. **Only Upper Des Plaines keeps a 3-level chain**
under the final rules:

| Chain | Result |
|---|---|
| Calumet | lost to effluent on 2026-11-14 |
| DuPage | effluent |
| North Branch Chicago | overlap, area and change |
| Reedy Creek FL | overlap and area |

None of the three round-1 clusters has a chain, and no pool gauge extends one: the HR trace over all pool gauges in
their HU4s found no further relations. They're kept for Models A/B/C but don't count toward the cluster total.

**Order of additions.** Connected additions came first (Des Plaines, then the Root River pair). Unconnected basins
with strong land-use signals and clean records were then added: Ferson and Blackberry Creeks, Rowlett Creek,
Pheasant Branch, Hickory Creek and Kress Creek (2026-11-14).

### Rejected candidates (`rejected_candidates.csv`)

| Candidate | Reason |
|---|---|
| DuPage chain (05540095 → 05540130 → 05540500) | effluent 25-33% of mean flow (Kress Cr, the clean head of the chain, is selected as an unconnected basin) |
| Calumet chain (05536275, 05536290, 05536195) | effluent 20-27% of mean flow (removed 2026-11-14) |
| 05536215 Thorn Cr at Glenwood | effluent 43% |
| 06893300 Indian Cr KS | effluent 35% |
| 05536235 Deer Cr | effluent 12% passes, but unconnected, weak signal (+9.9 pp), 15% estimated flows |
| North Branch Chicago chain (05535000 → 05535070 → 05536000 → 05536105) | Albany Ave 69% overlap; Lake Forest fails both area checks (NLDI 1.80, HR 1.63); ~82% developed by 1985; Highland Park NPDES density 1.94 (not re-run volumetrically) |
| Reedy Creek FL chain | no gauge passes both overlap and area checks |
| 05527950 Mill Cr | 88% overlap (1,734-day gap); also fails both area checks |
| 04087030 / 04087120 Menomonee River pair | 17-21% estimated flows, modest change (7-11 pp); Root River pair preferred |
| 08181480 Leon Cr TX (rank 7) | crosses the Edwards Aquifer recharge zone (losing stream), poorly suited to HBV |

### Compromises in the expansion

- **Chicago-area basins were already developed by 1985** (34-68% for Des Plaines). Their 1985-2023 change
  (9.5-15 pp) is smaller than Charlotte's or Atlanta's.
- **Several gauges have many estimated daily flows** (winter ice). These are masked in training; see the
  data-quality resolutions above.
- **HR and NLDI disagree on some flat Chicago areas** (Buffalo Cr: HR 0.87, NLDI 1.02). The NLDI basins we use
  agree with GAGES-II.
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
   wastewater-effluent influence (GAGES-II `NPDES_MAJ_DENS` in round 1, since replaced by volumetric effluent
   share; see the data-quality resolutions), and NLDI/GAGES-II area agreement.

## Trade-offs and compromises (round 1)

These are the round-1 notes. The effluent statements were revised on 2026-11-14 (see the data-quality resolutions).

- **Connectivity vs. data quality.** The largest nested sets were the Chicago-area DuPage, Des Plaines, Little
  Calumet and North Branch Chicago systems, plus Reedy Creek in Florida. They were rejected for wastewater
  effluent (DuPage), basins already heavily developed by 1985 (Chicago), or area mismatches and lake/wetland
  hydrology (Reedy Creek). The two nested sets selected (McAlpine pair; Sugar Creek with two tributaries) are
  clean but smaller.
- **Atlanta is connected only through the shared network, not nested.** Suwanee Creek has the strongest
  land-use signal in the whole pool (+51 pp). It and Sweetwater Creek both drain to the Chattahoochee, but
  neither lies inside the other.
- **Suwanee Creek's flagged NPDES discharger turned out to be misattributed.** The density was 0.82 per 100 km²,
  but the large Gwinnett County plant discharges outside the basin. Measured effluent from the plant that does
  discharge to the creek (Buford Southside) is 3.2% of mean flow.
- **Indiana cluster:** Sugar Creek (1222 km²) has the weakest change of the set (+8.5 pp) and is the largest
  basin. It's kept because it nests both tributaries. Youngs Creek has 12% estimated daily flows (winter ice).
  Effluent 2.3-5.0% of mean flow.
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
