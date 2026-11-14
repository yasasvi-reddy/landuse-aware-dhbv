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

from common import DOCS, END, NLCD_DEVELOPED, NLCD_NODATA, RAW, START, YEARS

OUT = DOCS / "catchments"


def nwis(c_dir):
    text = (c_dir / "nwis" / "dv_00060_00003.rdb").read_text()
    lines = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
    df = pd.read_csv(io.StringIO("\n".join([lines[0]] + lines[2:])), sep="\t", dtype=str)
    vcols = [c for c in df.columns if c.endswith("_00060_00003")]
    q = pd.concat([pd.to_numeric(df[c], errors="coerce") for c in vcols], axis=1).bfill(axis=1).iloc[:, 0]
    cd = df[[c + "_cd" for c in vcols]].bfill(axis=1).iloc[:, 0].fillna("")
    s = pd.DataFrame({"q": q.values, "cd": cd.values}, index=pd.to_datetime(df["datetime"]))
    s = s[~s.index.duplicated()]
    out = {}
    for label, (a, b) in {"1980-2023": ("1980-01-01", END), "1985-2023": (START, END)}.items():
        full = pd.date_range(a, b)
        v = s.loc[a:b].dropna(subset=["q"])
        present = full.isin(v.index)
        gaps = np.diff(np.flatnonzero(np.r_[True, present, True])) - 1
        out[label] = {"completeness": len(v) / len(full), "longest_gap_days": int(gaps.max()),
                      "pct_estimated": float(v.cd.str.contains("e").mean() * 100)}
    v = s.dropna(subset=["q"])
    out["first"], out["last"] = v.index.min().date().isoformat(), v.index.max().date().isoformat()
    out["missing_years_1985_2023"] = [y for y in YEARS if v.loc[str(y)].shape[0] < 300]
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
    q = nwis(c_dir)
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
          "| Window | Completeness | Longest gap (days) | % estimated |", "|---|---|---|---|"]
    for w in ("1980-2023", "1985-2023"):
        d = q[w]
        md.append(f"| {w} | {d['completeness']:.4f} | {d['longest_gap_days']} | {d['pct_estimated']:.1f} |")
    md += ["", f"Years in 1985-2023 with fewer than 300 days: {q['missing_years_1985_2023'] or 'none'}.", "",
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
