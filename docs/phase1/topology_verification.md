# NHDPlus HR topology verification (Phase 1, Part 1)

Run 2026-11-13. Script: `preprocessing/acquisition/nhdplushr_topology.py`. Output: `topology_hr_selected.csv`.

**Result: the NHDPlus HR trace confirms the earlier NLDI (NHDPlus V2) connectivity flags for all 8 catchments.
There are no contradictions.**

## Method

- **Data.** NHDPlus HR, only the three HU4s that contain the gauges:
  - 0305 Edisto-Santee, for Charlotte
  - 0313 Apalachicola, for Atlanta
  - 0512 Wabash, for Indiana

  Each HU4 is identified from the first 4 digits of the gauge's NHD reachcode (from NLDI), with the WBD HU4
  polygon as a fallback. HR uses `NHDPlusID` and `NHDPlusFlow(FromNHDPID, ToNHDPID)`, which are the HR
  counterparts of NHDPlus V2's `COMID` and `PlusFlow(FromComID, ToComID)`.
- **Snapping.** Each gauge is snapped to the HR flowline within 500 m of its GAGES-II coordinate whose
  `TotDASqKm` best matches GAGES-II `DRAIN_SQKM`.
- **Tracing.** From that flowline, follow `NHDPlusFlow` downstream; at divergences, take the main path (VAA
  `DnHydroSeq`). The first other selected gauge reached is the direct downstream neighbour.

## Results

| Gauge | HU4 | Snap dist (m) | HR TotDA / GAGES-II area | HR downstream gauge | Path (km) | Earlier flag (NLDI) | Agrees? |
|---|---|---|---|---|---|---|---|
| 02146600 McAlpine Cr at Sardis Rd | 0305 | 48.6 | 1.000 | **02146750** | 16.8 | nested inside 02146750 | yes |
| 02146750 McAlpine Cr below McMullen | 0305 | 28.7 | 1.002 | none | | contains 02146600 | yes |
| 02142900 Long Cr nr Paw Creek | 0305 | 6.2 | 0.995 | none | | shared network only | yes |
| 02334885 Suwanee Cr | 0313 | 35.3 | 1.000 | none | | shared network only | yes |
| 02337000 Sweetwater Cr | 0313 | 56.4 | 0.998 | none | | shared network only | yes |
| 03361850 Buck Cr at Acton | 0512 | 9.3 | 0.992 | **03362500** | 51.0 | nested inside 03362500 | yes |
| 03362000 Youngs Cr | 0512 | 225.4 | 0.989 | **03362500** | 10.4 | nested inside 03362500 | yes |
| 03362500 Sugar Cr nr Edinburgh | 0512 | 44.9 | 1.002 | none | | contains 03361850, 03362000 | yes |

- Every trace ran until the network ended (485-1,643 flowlines per gauge), so a "none" means no selected gauge
  lies anywhere downstream within the HU4, not that the trace stopped early.
- "Shared network" (downstream mainstems meet within 100 km) correctly produces no directed edge. It was never
  an upstream/downstream claim.
- Youngs Creek snapped 225 m from its GAGES-II coordinate, but the area match (0.989) and the trace result
  agree with NLDI, so the snap is accepted.

**Directed edges in the current selection: 3.** These are 02146600→02146750, 03361850→03362500 and
03362000→03362500. None of the three clusters contains a chain of three or more levels (A→B→C).

## Cost (for scaling)

| Step | 0305 (0.49 GB) | 0313 (0.24 GB) | 0512 (2.40 GB) |
|---|---|---|---|
| Download zip | ~2 min | 115 s | ~13 min |
| Extract flow/VAA + flowlines near pool gauges | 353 s (old single-pass method) | 62 s | 26 s (current method) |
| Cached result kept on disk | 13 MB | 5 MB | 61 MB |

- **Trace itself:** 45 s for all 8 gauges once the HU4 caches exist (snapping plus walking 0.1-1.5M-flowline
  networks).
- **Cost scales with the number of distinct HU4s, not catchments.** It's dominated by the one-time zip download
  (about 3 MB/s here). Each HU4 cache is clipped around every screening-pool gauge in that HU4, so adding more
  pool gauges from an already-cached HU4 is nearly free.
- **Disk:** the zip is deleted after extraction, so peak transient use is one zip plus its flowline table
  (0512: 2.4 + 0.9 GB).

## Failures on the way (fixed)

1. Reading the zips remotely via `/vsizip//vsicurl/` took more than 40 minutes for one HU4, because GDAL fetches
   the large tables in 16-64 KB ranges. Replaced with a single download per HU4.
2. `common.py` restricted `/vsicurl/` to `.tif` (set for the NLCD reads), which blocked `.zip`. It's now
   overridden in the topology script.
3. One pool gauge has no reachcode in NLDI. Added the WBD HU4 point-in-polygon fallback.
4. Spatial queries on the table inside the zip re-decompress the whole table each time, and one combined pass
   over 0512's 1.5M flowlines exhausted the 8.6 GB of RAM. The fix is to extract only `NHDFlowline`'s table and
   spatial index (its file id comes from the geodatabase catalog) and query it per gauge.
