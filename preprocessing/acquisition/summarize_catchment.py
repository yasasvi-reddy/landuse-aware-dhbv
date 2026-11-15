"""Write docs/phase1/catchments/<STAID>.md (and a copy of the raw-data manifest) from what's in data/raw/<STAID>/.

    python summarize_catchment.py STAID [STAID ...]

Everything is computed from the downloaded files, not the screening cache, so the summary reflects the data on disk.
"""
import io
import json
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask

from common import DOCS, END, NLCD_DEVELOPED, NLCD_NODATA, RAW, START, YEARS, load_nwis

OUT = DOCS / "catchments"

# Confounds that could not be quantified and are a real risk to land-use attribution for that catchment.
# Rendered as a prominent section of the catchment summary; see docs/phase1/README.md for the analysis.
RISK_NOTES = {
    "05536255": ["**Outline rebuilt under the outline-consistency rule (2026-11-15), residual disclosed.** The NLDI outline (65.9 km2) disagreed by >5% with the area GAGES-II (60.3) and USGS (60.9) agree on. The outline is now the union of NHDPlus HR catchments upstream of the snapped outlet (63.8 km2, 34 catchments); the old one is kept as basin_nldi.geojson. **Residual: the HR outline is still +5.3% above the GAGES-II/USGS pair** (within the rule's ~6% tolerance; disclosed). Runoff depth uses the outline area (63.8 km2). Recomputed: land use (urban 46.2 -> 63.0% became 46.8 -> 63.4%), lag features, Daymet centroid, PET calibration, climate attributes and runoff depth (training runoff ratio 0.284 -> 0.269, Fu omega 2.89 -> 3.05). Step-change verdict unchanged: caveat (regional post-WY2004 rise, shared with its neighbour). Unconnected, so no cluster effect."],
    "03361850": ["**Rebuilt on an NHDPlus HR outline (outline-consistency rule, 2026-11-15).** The NLDI outline (214.4 km2) disagreed by >5% with GAGES-II 204.0, USGS 204.1 and NHDPlus HR 202.3 km2. The new outline is the union of NHDPlus HR catchments upstream of the snapped outlet (202.3 km2); the old one is kept as basin_nldi.geojson. Recomputed as for Buffalo Cr. Small changes: urban 16.4 -> 32.5% became 16.9 -> 33.6%; runoff ratio 0.375 -> 0.378; Fu omega 2.28; step-change verdict unchanged. Nesting in 03362500 unchanged (99.0% inside its outline); edges and nested pairs unchanged."],
    "05540060": ["**Outline caveat (outline-consistency rule, 2026-11-15).** The outline used for land use and weather is 49.0 km2; NHDPlus HR gives 37.4 km2 (+30.9%), GAGES-II 48.6 km2, USGS total 46.9 km2. Kept: the outline agrees with GAGES-II and USGS; NHDPlus HR is the low outlier. **Its urban change is outline-sensitive: +25.3 pp under the current outline vs +19.8 pp under HR** (max 4.5 pp in any category and year). Registered sensitivity check for final evaluation: rerun Kress under the HR outline and report whether the model ranking changes (not run yet; docs/phase3/pre_training_checks.md)."],
    "05551700": ["**Outline caveat (outline-consistency rule, 2026-11-15).** The outline used for land use and weather is 190.1 km2; NHDPlus HR gives 143.5 km2 (+32.5%), GAGES-II 182.2 km2, USGS total 181.8 km2. Kept: the outline agrees with GAGES-II and USGS; NHDPlus HR is the low outlier. Land use differs by up to 2.2 pp (urban change +19.6 vs +17.9 pp)."],
    "05529000": ["**Outline caveat (outline-consistency rule, 2026-11-15).** The outline used for land use and weather is 949.4 km2; NHDPlus HR gives 890.6 km2 (+6.6%), GAGES-II 943.1 km2, USGS total 932.4 km2. Kept: the outline agrees with GAGES-II and USGS; NHDPlus HR is the low outlier. Land use is insensitive to it (max 0.7 pp; urban change +15.1 vs +14.8 pp)."],
    "05528000": ["**Outline caveat (outline-consistency rule, 2026-11-15).** The outline used for land use and weather is 606.5 km2; NHDPlus HR gives 569.7 km2 (+6.5%), GAGES-II 603.8 km2, USGS total 600.9 km2. Kept: the outline agrees with GAGES-II and USGS; NHDPlus HR is the low outlier. Land use is insensitive to it (max 0.9 pp; urban change +12.7 vs +12.3 pp)."],
    "05528500": [
        "**Rebuilt on an NHDPlus HR outline (decision 2026-11-15).** USGS (50.8 km2) and NHDPlus HR (50.5 km2) "
        "agree against GAGES-II (58.1 km2) and the NLDI outline (59.1 km2). The outline is now the union of NHDPlus "
        "HR catchments upstream of the snapped outlet (50.5 km2, 100 catchments); the old NLDI outline is kept as "
        "basin_nldi.geojson. Land use, lag features, the Daymet centroid, the PET calibration, training-period "
        "climate attributes and runoff depth (now 50.5 km2, +15%) were recomputed. GAGES-II soil and topography "
        "attributes remain averages over the GAGES-II polygon.",
        "",
        "**Re-evaluated caveat.** Runoff-ratio step after WY2006 (0.376 -> 0.459, Pettitt p = 0.023), shared with "
        "its neighbour (difference p = 0.15): the regional post-2006 rise, so a caveat, not a flag. The water "
        "balance closes (Fu omega 2.00, (P - Q)/PET 0.56). Effluent 0%. The drainage-area caveat is resolved by the "
        "rebuild. Nesting in 05529000 is unchanged (99.9% inside its outline; edges and nested pairs unchanged).",
    ],
    "03362000": [
        "**Outline rebuilt under the outline-consistency rule (2026-11-15).** The NLDI outline (281.5 km2) disagreed "
        "by >5% with the area GAGES-II (260.4) and NHDPlus HR (257.6) agree on (USGS 277.1). The outline is now the "
        "union of NHDPlus HR catchments upstream of the snapped outlet (257.6 km2); the old one is kept as "
        "basin_nldi.geojson. Land use, lag features, the Daymet centroid, the PET calibration, climate attributes "
        "and runoff depth were recomputed (urban 11.6 -> 25.9% became 11.8 -> 26.7%; runoff ratio 0.376 -> 0.380). "
        "Nesting in 03362500 unchanged (99.3% inside); edges and nested pairs unchanged.",
        "",
        "**Disclosed caveat (decision 2026-11-15).** Its annual runoff ratio steps up after WY2001 (0.36 -> 0.47, "
        "Pettitt p = 0.004) at flat precipitation, and the step is not shared by neighbouring Buck Cr (difference "
        "p = 0.003). This meets the statistical criteria of the uniform step-change screen "
        "(docs/phase3/pre_training_checks.md). It is kept because the rise is in the direction urbanization predicts: "
        "excluding a catchment because its runoff rose with urbanization would select against the hypothesis itself. "
        "Part of the rise may be growth in wastewater effluent (Franklin WWTP, 5.0% of mean flow in 2010-2023), and "
        "land-use and effluent contributions cannot be fully separated.",
    ],
    "02334885": [
        "**Baseline note for Models B-D (2026-11-15).** Under Model A (run1), FC sits at its upper bound "
        "(1,000 mm): 72% of component-days, and the component mean is at the bound on 68% of days. The bound is "
        "kept at [50, 1000] for every catchment and model. Any FC movement here under the land-use models must be "
        "read knowing that FC is already saturated at the ceiling in the static baseline.",
    ],
    "05427948": [
        "**Water balance does not close plausibly (open decision 2026-11-15).** Runoff depth now uses the USGS "
        "contributing drainage area (17.08 mi2 = 44.2 km2; total 18.3 mi2, GAGES-II 46.9 km2). Corrected training "
        "period: P 963, PET 922, Q 107 mm/yr, RR 0.111, P - Q = 856 mm = 93% of PET, Fu omega 8.0, outside the "
        "usual 1.5-4. Reaching omega = 4 would need an effective contributing area of about 24 km2, roughly half the "
        "published one. Likely causes: glacial, internally drained depressions beyond the published non-contributing "
        "area, and/or groundwater leaving the basin. Not verified.",
        "",
        "**Decision (2026-11-15): excluded from the primary Model A/B/C comparison and reported separately.** Rule: "
        "excluded if training-period P - Q exceeds ~90% of PET after any verifiable area correction.",
    ],
    "02146750": [
        "**Excluded from the primary Model A/B/C comparison (decision 2026-11-15); reported separately.** The annual "
        "runoff ratio steps from 0.43 to 0.32 after WY1998 (Pettitt p < 0.001) at flat precipitation. The step is "
        "confined to the 138 km2 incremental area below 02146600, is uniform across flow quantiles, and is not "
        "shared by the nested (02146600) or neighbouring (02142900) gauges, which agree with this one after 1999. "
        "USGS rates the records 'fair', and the stage-discharge relation was unstable before 1999. No dam, "
        "transfer, withdrawal or stormwater program found fits the timing or magnitude, so the cause is unidentified "
        "(probably a measurement or local-infrastructure artefact). It falls inside the training period during the "
        "fastest urbanization, so models with dynamic land use could attribute it to land use. Evidence: "
        "docs/phase3/charlotte/.",
    ],
    "02146600": [
        "**Rebuilt on an NHDPlus HR outline (outline-consistency rule, 2026-11-15).** The NLDI outline (111.4 km2) disagreed by >5% with GAGES-II 100.2, USGS 100.0 and NHDPlus HR 100.2 km2. The new outline is the union of NHDPlus HR catchments upstream of the snapped outlet (100.2 km2); the old one is kept as basin_nldi.geojson. Land use, lag features, the Daymet centroid, the PET calibration, climate attributes and runoff depth were recomputed. Changes are small: urban 1985 -> 2023 from 33.9 -> 52.6 to 33.7 -> 53.0%; runoff ratio 0.348 unchanged; step-change verdict unchanged.",
        "",
        "**Disclosed caveat.** A smaller runoff-ratio decline after WY1998 (0.34 -> 0.31), not statistically "
        "significant (Pettitt p = 0.11, Mann-Kendall p = 0.19). Records rated 'good' in WDR 2002 but 'fair' in "
        "WDR 2005; the stage-discharge relation is stable. Kept in the main comparison. See docs/phase3/charlotte/.",
    ],
    "08061540": [
        "**Unverified assumption, real risk to land-use attribution.** Rowlett Creek's flow includes water imported "
        "into the basin by the North Texas Municipal Water District (Lavon, Texoma and other reservoirs), entering "
        "the creek in two ways:",
        "",
        "1. **Treated wastewater (quantified).** NTMWD's Rowlett Creek Regional WWTP (TX0047911, 1600 Los Rios Blvd, "
        "Plano) sits inside the basin, upstream of the gauge. Its effluent is **12.2% of mean flow** (2010-2023 "
        "DMRs; 16.5% in the median month, 67% in the driest 10% of months). The 10-15% band means it would be "
        "disclosed on its own.",
        "2. **Lawn-irrigation return flow (not quantifiable with public data).** No published import, outdoor-use or "
        "return-flow volumes exist for this basin. An order-of-magnitude bracket, from a 2020 basin population of "
        "~515,000 (Census tracts), 150-200 gal/person/day, a 25-40% annual outdoor share (NTMWD: ~50% of summer "
        "use) and 10-40% of outdoor water reaching the stream, gives **~1-11% of mean flow**. Every one of those "
        "inputs is assumed, not measured for this basin.",
        "",
        "**Combined, imported-origin water is roughly 13-23% of mean flow.** That straddles or exceeds the 15% "
        "rejection threshold, and both parts grew with the basin's population, which is the same trend as "
        "urbanization (urban 37% → 83%). The rising flow at this gauge therefore cannot be cleanly attributed to "
        "urbanization's hydrologic effect.",
        "",
        "**Decision (2026-11-15): excluded from the primary Model A/B/C comparison**, and reported separately. "
        "Population growth drives both urbanization and imported-water inflow, so this catchment cannot separate "
        "\"land use changed the hydrology\" from \"population growth added water\". That is the same standard "
        "applied to DuPage and Calumet. Its data are still built and kept for the separate report.",
    ],
}


def nwis(staid):
    s = load_nwis(staid)
    out = {}
    for label, (a, b) in {"1980-2023": ("1980-01-01", END), "1985-2023": (START, END)}.items():
        full = pd.date_range(a, b)
        w = s.loc[a:b]
        present = full.isin(w.index[w.q_cfs.notna()])
        gaps = np.diff(np.flatnonzero(np.r_[True, present, True])) - 1
        out[label] = {"completeness": present.mean(),
                      "measured_completeness": full.isin(w.index[w.q_cfs_measured.notna()]).mean(),
                      "longest_gap_days": int(gaps.max()),
                      "pct_estimated": float(w.estimated[w.q_cfs.notna()].mean() * 100)}
    v = s.dropna(subset=["q_cfs"])
    out["first"], out["last"] = v.index.min().date().isoformat(), v.index.max().date().isoformat()
    out["missing_years_1985_2023"] = [y for y in YEARS if v.loc[str(y)].shape[0] < 300]
    est = s[s.estimated].index
    out["estimated_months"] = (pd.Series(est.month).value_counts(normalize=True).sort_index() * 100).round(0)
    return out


def nlcd(c_dir, basin):
    rows = []
    for year in YEARS:
        path = c_dir / "nlcd" / f"Annual_NLCD_LndCov_{year}.tif"
        if not path.exists():
            continue
        with rasterio.open(path) as src:
            g = gpd.GeoSeries([basin], crs="EPSG:4326").to_crs(src.crs).iloc[0]
            arr = src.read(1)
            inside = ~geometry_mask([g], out_shape=arr.shape, transform=src.transform)
        vals = arr[inside]
        valid = vals != NLCD_NODATA
        rows.append({"year": year, "valid_frac": valid.mean(),
                     "developed_pct": np.isin(vals[valid], NLCD_DEVELOPED).mean() * 100})
    return pd.DataFrame(rows).set_index("year")


def summarize(staid):
    c_dir = RAW / staid
    man = json.loads((c_dir / "manifest.json").read_text())
    sel = pd.read_csv(DOCS / "selected_catchments.csv", dtype={"STAID": str}).set_index("STAID").loc[staid]
    basin = gpd.read_file(c_dir / "basin.geojson").to_crs("EPSG:4326").geometry.iloc[0]
    q = nwis(staid)
    lc = nlcd(c_dir, basin)
    daymet_files = sorted(k for k in man["files"] if k.startswith("daymet/"))
    sizes = {}
    for k, v in man["files"].items():
        part = k.split("/")[0] if "/" in k else "metadata"
        sizes[part] = sizes.get(part, 0) + v["bytes"]

    def lst(v):
        return ", ".join(str(v).split(";")) if isinstance(v, str) and v else "none"

    md = [f"# {staid}: {sel.STANAME}", "",
          f"Cluster **{sel.cluster}**, {sel.STATE}. GAGES-II drainage area {sel.DRAIN_SQKM:.1f} km²; NLDI basin "
          f"{sel.nldi_area_km2:.1f} km² (ratio {sel.area_ratio_nldi_gages:.3f}). "
          f"Bounding box (W, S, E, N, incl. ~2 km buffer): {man['bbox_wsen']}.", "",
          "## Connectivity (within the selected set)", "",
          (f"Nested relations from the NHDPlus HR trace (HU4 {sel.hu4}, snapped {sel.snap_dist_m} m from the gauge, "
           f"HR/GAGES-II area ratio {sel.hr_area_ratio}). See docs/phase1/topology_verification.md."
           if isinstance(sel.hu4, str) else
           "Not traced with NHDPlus HR (its HU4 holds no other selected gauge); isolation is from NLDI."), "",
          "| Relationship | Catchments |", "|---|---|",
          f"| Nested: contains (upstream) | {lst(sel.nested_upstream_selected)} |",
          f"| Nested: lies inside (downstream) | {lst(sel.nested_downstream_selected)} |",
          f"| Shared river network (≤100 km downstream) | {lst(sel.shared_network_selected)} |",
          f"| NHDPlus HR: next selected gauge downstream | {lst(sel.hr_downstream_selected)} |",
          f"| nested_group / network_group (screening ids) | {sel.nested_group} / {sel.network_group} |", "",
          "## Streamflow (USGS NWIS daily mean discharge, 00060)", "",
          f"Record on disk: {q['first']} to {q['last']}.", "",
          "`Completeness` counts every day with a value; `Measured` excludes USGS-estimated days (qualifier `e`), "
          "which are treated as missing in training and evaluation.", "",
          "| Window | Completeness (any value) | Measured-only completeness | Longest gap (days) | % estimated |",
          "|---|---|---|---|---|"]
    for w in ("1980-2023", "1985-2023"):
        d = q[w]
        md.append(f"| {w} | {d['completeness']:.4f} | {d['measured_completeness']:.4f} | "
                  f"{d['longest_gap_days']} | {d['pct_estimated']:.1f} |")
    if len(q["estimated_months"]):
        md += ["", "Estimated days by month (% of all estimated days): " + ", ".join(
            f"{pd.Timestamp(2000, m, 1):%b} {v:.0f}" for m, v in q["estimated_months"].items() if v >= 1) + "."]
    eff = sel.effluent_pct_of_mean_flow
    eff_note = ("none reported by plants in the basin" if eff == 0 else
                f"{eff:.1f}% of mean flow (median month {sel.effluent_median_monthly_pct:.1f}%, driest 10% of months "
                f"{sel.effluent_dry_month_pct:.1f}%)" + (" — disclosed (10-15% band)" if eff >= 10 else ""))
    md += ["", f"Years in 1985-2023 with fewer than 300 days: {q['missing_years_1985_2023'] or 'none'}.", "",
           f"Wastewater effluent, 2010-2023 plant DMRs: {eff_note}. See docs/phase1/effluent_fraction.csv.", "",
           "## Land cover (Annual NLCD C1V1, basin-masked)", "",
           f"Years on disk: {len(lc)} of {len(YEARS)} ({lc.index.min()}-{lc.index.max()}). "
           f"Minimum valid-pixel fraction inside basin: {lc.valid_frac.min():.4f}.", "",
           "| Year | % developed (classes 21-24) |", "|---|---|"]
    for y in (1985, 1995, 2005, 2015, 2023):
        if y in lc.index:
            md.append(f"| {y} | {lc.loc[y, 'developed_pct']:.1f} |")
    md += ["", f"Change 1985→2023: {lc.developed_pct.iloc[-1] - lc.developed_pct.iloc[0]:+.1f} percentage points.", "",
           "## Forcing (Daymet V4R1)", ""]
    if daymet_files:
        st = man["steps"]["daymet"]
        d = pd.read_csv(c_dir / st["forcing_file"])
        tmean = (d["tmax (deg c)"] + d["tmin (deg c)"]) / 2
        pts = "; ".join(f"({p['lat']}, {p['lon']})" for p in st["points"])
        md += [f"Forcing: {st['method']}. Point(s): {pts}. "
               f"{st['rows']} daily rows, {d.year.min()}-{d.year.max()}, no missing values "
               "(Daymet omits Dec 31 in leap years).", "",
               f"Mean annual precipitation {d['prcp (mm/day)'].sum() / d.year.nunique():.0f} mm; "
               f"mean daily temperature {tmean.mean():.1f} °C; variables: prcp, tmax, tmin, dayl."]
    else:
        md.append("**Not downloaded yet.** ORNL THREDDS subsetting requires NASA Earthdata Login. "
                  f"Single-pixel availability check over 1985-2023: {sel.daymet_completeness:.4f}.")
    if staid in RISK_NOTES:
        md += ["", "## Confound risk", ""] + RISK_NOTES[staid]
    md += ["", "## Selection note", "", sel.selection_note, "",
           "## Files", "", "| Folder | Files | Size |", "|---|---|---|"]
    for part in sorted(sizes):
        n = sum(1 for k in man["files"] if (k.split("/")[0] if "/" in k else "metadata") == part)
        md.append(f"| {part} | {n} | {sizes[part] / 1e6:.1f} MB |")
    md += ["", f"Full file list with sha256 and source URLs: [{staid}_manifest.json]({staid}_manifest.json)."]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{staid}.md").write_text("\n".join(md) + "\n")
    (OUT / f"{staid}_manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True))
    lc.round(4).to_csv(OUT / f"{staid}_nlcd_developed.csv")
    print(f"wrote {OUT / (staid + '.md')}")


if __name__ == "__main__":
    for s in sys.argv[1:]:
        summarize(s)
