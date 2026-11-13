# Phase 1: Catchment screening and data acquisition

Run date: 2026-11-13. Scripts: `preprocessing/acquisition/`. Raw data: `data/raw/<STAID>/` (gitignored; each
folder has a sha256 `manifest.json`, copied to `catchments/<STAID>_manifest.json`).

## Selected catchments (8, in 3 clusters)

| Cluster | STAID | Name | Area km² | NWIS 1985-2023 | Developed 1985→2023 | Connectivity (within selection) |
|---|---|---|---|---|---|---|
| Charlotte, NC | 02146750 | McAlpine Cr below McMullen Cr | 238 | 1.000 | 60→88% (+27.3) | contains 02146600; shared network with 02142900 |
| Charlotte, NC | 02146600 | McAlpine Cr at Sardis Rd | 100 | 1.000 | +20.8 | nested inside 02146750; shared network with 02142900 |
| Charlotte, NC | 02142900 | Long Cr nr Paw Creek | 43 | 0.998 | +43.8 | shared Catawba network with both McAlpine gauges |
| Atlanta, GA | 02334885 | Suwanee Cr at Suwanee | 122 | 1.000 | +50.9 | shared Chattahoochee network with 02337000 |
| Atlanta, GA | 02337000 | Sweetwater Cr nr Austell | 618 | 1.000 | +24.5 | shared Chattahoochee network with 02334885 |
| Indiana | 03362500 | Sugar Cr nr Edinburgh | 1222 | 1.000 | +8.5 | contains 03361850 and 03362000 |
| Indiana | 03361850 | Buck Cr at Acton | 204 | 1.000 | +17.3 | nested inside 03362500; shared network with 03362000 |
| Indiana | 03362000 | Youngs Cr nr Edinburgh | 260 | 1.000 | +14.4 | nested inside 03362500; shared network with 03361850 |

Developed change is from the screening reads (1985 and 2023, basin-masked). Per-catchment detail, including
NLCD for all 39 years, is in `catchments/<STAID>.md`. Structured connectivity is in `selected_catchments.csv`:
`nested_upstream_selected`, `nested_downstream_selected` and `shared_network_selected`, plus `nested_group` and
`network_group` across the whole pool in `screening_ranked.csv`.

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
