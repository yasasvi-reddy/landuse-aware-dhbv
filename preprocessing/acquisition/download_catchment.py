"""Phase 1 acquisition: download raw data for one selected catchment, clipped to its bounding box.

    python download_catchment.py STAID [--steps basin,nwis,nlcd,daymet]

Writes to data/raw/<STAID>/:
  basin.geojson                     NLDI basin polygon (NHDPlus-derived)
  gagesii_attributes.json           GAGES-II attributes used in screening
  nwis/dv_00060_00003.rdb           USGS NWIS daily mean discharge (cfs), DAYMET_START..END, as served
  nlcd/Annual_NLCD_LndCov_<yr>.tif  Annual NLCD C1V1 land cover, 1985-2023, windowed COG read of the basin bbox
  daymet/points/point_NN.csv        Daymet V4R1 single-pixel series (no login needed), as served
  daymet/daymet_v4_basin_forcing_1980_2023.csv  centroid series (<=500 km2) or mean of grid points inside the basin
  manifest.json                     file list, sizes, sha256, source URLs, bbox

Forcing and streamflow start in 1980 (Daymet's first year) so the model has a warm-up period before 1985.
Daymet: HBV is lumped, so each basin gets one forcing series: the centroid cell for basins <= 500 km2, otherwise the
mean of a regular grid of points inside the basin, at least ~1 per 100 km2 (target 5-12; the grid can yield a
few more), requests spaced 5 s apart.
Free disk space is checked before each step against a conservative size estimate; the step aborts if it won't fit.
"""
import argparse
import hashlib
import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds
from shapely.geometry import Point

from common import (DAYMET_PIXEL, DOCS, END, NLCD_COG, NLCD_NODATA, NLDI, NWIS_DV, RAW, YEARS, free_bytes, get, load_gagesii,
                    require_space)

DAYMET_START = "1980-01-01"
DAYMET_YEARS = list(range(1980, 2024))
DAYMET_VARS = ["prcp", "tmax", "tmin", "dayl"]  # dayl is needed for Hamon PET
BBOX_BUFFER_DEG = 0.02  # ~2 km, so edge Daymet cells (1 km) and NLCD pixels touching the boundary are kept


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Catchment:
    def __init__(self, staid):
        self.staid = staid
        self.dir = RAW / staid
        self.dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.dir / "manifest.json"
        self.manifest = json.loads(self.manifest_path.read_text()) if self.manifest_path.exists() else {
            "staid": staid, "files": {}, "steps": {}}

    def record(self, path, source):
        path = Path(path)
        self.manifest["files"][str(path.relative_to(self.dir))] = {
            "bytes": path.stat().st_size, "sha256": sha256(path), "source": source}

    def save(self):
        self.manifest_path.write_text(json.dumps(self.manifest, indent=1, sort_keys=True))

    def step_done(self, name, **info):
        self.manifest["steps"][name] = {"completed_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                        "free_gb_after": round(free_bytes() / 1e9, 2), **info}
        self.save()

    @property
    def basin(self):
        return gpd.read_file(self.dir / "basin.geojson").to_crs("EPSG:4326").geometry.iloc[0]

    @property
    def bbox(self):
        w, s, e, n = self.basin.bounds
        b = BBOX_BUFFER_DEG
        return [round(w - b, 4), round(s - b, 4), round(e + b, 4), round(n + b, 4)]


BASIN_SOURCE = {}  # set from --basin-source; "nldi" (default) or "nhdplushr"


def step_basin(c):
    out = c.dir / "basin.geojson"
    if BASIN_SOURCE.get("source") == "nhdplushr":
        # Outline from NHDPlus HR catchments upstream of the snapped outlet (hr_basin.py). The previous outline is
        # kept as basin_nldi.geojson for reference.
        from nhdplushr_topology import HR_DIR
        hr = next(HR_DIR.glob(f"*/basins/{c.staid}.geojson"))
        if out.exists() and not (c.dir / "basin_nldi.geojson").exists():
            out.rename(c.dir / "basin_nldi.geojson")
            c.record(c.dir / "basin_nldi.geojson", "NLDI basin (previous outline, kept for reference)")
        out.write_text(hr.read_text())
        c.record(out, f"NHDPlus HR upstream-catchment union ({hr.relative_to(RAW)})")
        c.manifest["basin_source"] = "nhdplushr"
    else:
        url = f"{NLDI}/USGS-{c.staid}/basin"
        out.write_text(get(url, params={"simplified": "false"}).text)
        c.record(out, url)
        c.manifest["basin_source"] = "nldi"
    attrs = load_gagesii().loc[c.staid].to_dict()
    (c.dir / "gagesii_attributes.json").write_text(json.dumps(attrs, indent=1, default=str))
    c.record(c.dir / "gagesii_attributes.json", "GAGES-II Sept 2011 conterm tables (data/raw/gagesii)")
    c.manifest["bbox_wsen"] = c.bbox
    c.step_done("basin")


def step_nwis(c):
    require_space(20e6, f"{c.staid} NWIS")
    params = {"format": "rdb", "sites": c.staid, "parameterCd": "00060", "statCd": "00003",
              "startDT": DAYMET_START, "endDT": END, "siteStatus": "all"}
    out = c.dir / "nwis" / "dv_00060_00003.rdb"
    out.parent.mkdir(exist_ok=True)
    r = get(NWIS_DV, params=params)
    out.write_text(r.text)
    c.record(out, r.url)
    c.step_done("nwis")


def step_nlcd(c):
    w, s, e, n = c.bbox
    if c.manifest.get("nlcd_bbox_wsen") != [w, s, e, n]:  # outline changed: re-clip every year
        for k in [k for k in c.manifest["files"] if k.startswith("nlcd/")]:
            (c.dir / k).unlink(missing_ok=True)
            del c.manifest["files"][k]
    c.manifest["nlcd_bbox_wsen"] = [w, s, e, n]
    with rasterio.open(NLCD_COG.format(year=YEARS[0])) as src:
        win = from_bounds(*rasterio.warp.transform_bounds("EPSG:4326", src.crs, w, s, e, n), src.transform)
        win = win.round_offsets().round_lengths()
    # uint8, uncompressed upper bound; the written GeoTIFFs are deflate-compressed and much smaller
    require_space(int(win.width * win.height) * len(YEARS), f"{c.staid} NLCD ({win.width}x{win.height} px x "
                                                            f"{len(YEARS)} yrs)")
    (c.dir / "nlcd").mkdir(exist_ok=True)
    for year in YEARS:
        out = c.dir / "nlcd" / f"Annual_NLCD_LndCov_{year}.tif"
        if out.name in {Path(k).name for k in c.manifest["files"]}:
            continue
        url = NLCD_COG.format(year=year)
        with rasterio.open(url) as src:
            win = from_bounds(*rasterio.warp.transform_bounds("EPSG:4326", src.crs, w, s, e, n), src.transform)
            win = win.round_offsets().round_lengths()
            arr = src.read(1, window=win, boundless=True, fill_value=NLCD_NODATA)
            prof = src.profile | {"driver": "GTiff", "width": arr.shape[1], "height": arr.shape[0],
                                  "transform": src.window_transform(win), "compress": "deflate", "tiled": True,
                                  "blockxsize": 256, "blockysize": 256, "nodata": NLCD_NODATA}
            prof.pop("interleave", None)
            with rasterio.open(out, "w", **prof) as dst:
                dst.write(arr, 1)
                if src.colormap(1):
                    dst.write_colormap(1, src.colormap(1))
        c.record(out, url.removeprefix("/vsicurl/"))
        c.save()
        print(f"  NLCD {year}: {arr.shape}, nodata frac {np.mean(arr == NLCD_NODATA):.3f}")
    c.step_done("nlcd", years=f"{YEARS[0]}-{YEARS[-1]}")


MULTIPOINT_AREA_KM2 = 500  # above this, average several Daymet cells instead of using the centroid alone
KM2_PER_POINT = 100
# target = clip(area / 100 km2, 5, 12); the regular grid is shrunk until at least `target` points fall inside the
# basin, so the realized count can exceed the target (e.g. 14 for a 1222 km2 basin, 12 for 943 km2).
MIN_POINTS, MAX_POINTS = 5, 12
REQUEST_SPACING_S = 5


def daymet_points(basin):
    """(points, how): the centroid for small basins; for large ones a regular grid of points inside the basin."""
    b = gpd.GeoSeries([basin], crs="EPSG:4326").to_crs("EPSG:5070")
    area = b.area.iloc[0] / 1e6
    if area <= MULTIPOINT_AREA_KM2:
        pt = b.centroid.to_crs("EPSG:4326").iloc[0]
        if basin.contains(pt):
            return [pt], "basin centroid"
        return [basin.representative_point()], "representative point (centroid outside basin)"
    target = int(np.clip(round(area / KM2_PER_POINT), MIN_POINTS, MAX_POINTS))
    poly = b.iloc[0]
    spacing = np.sqrt(area * 1e6 / target)
    while True:  # shrink the grid until enough points fall inside the basin
        x0, y0, x1, y1 = poly.bounds
        xs = np.arange(x0 + spacing / 2, x1, spacing)
        ys = np.arange(y0 + spacing / 2, y1, spacing)
        pts = [Point(x, y) for x in xs for y in ys if poly.contains(Point(x, y))]
        if len(pts) >= target:
            break
        spacing *= 0.9
    pts = gpd.GeoSeries(pts, crs="EPSG:5070").to_crs("EPSG:4326").tolist()
    return pts, f"mean of {len(pts)} points on a {spacing / 1000:.1f} km grid inside the basin"


def fetch_daymet_point(pt):
    params = {"lat": round(pt.y, 5), "lon": round(pt.x, 5), "vars": ",".join(DAYMET_VARS),
              "start": DAYMET_START, "end": END}
    r = get(DAYMET_PIXEL, params=params, timeout=300)
    lines = r.text.splitlines()
    hdr = next((i for i, ln in enumerate(lines) if ln.startswith("year,yday")), None)
    if hdr is None:
        raise SystemExit(f"Daymet single-pixel: unexpected response {r.text[:300]!r}")
    d = pd.read_csv(io.StringIO("\n".join(lines[hdr:])))
    expected = 365 * len(DAYMET_YEARS)  # Daymet drops Dec 31 in leap years
    if len(d) != expected or d.isna().any().any():
        raise SystemExit(f"Daymet single-pixel: {len(d)} rows (expected {expected}), {int(d.isna().sum().sum())} NaN")
    meta = {ln.split(":")[0].strip(): ln.split(":", 1)[1].strip() for ln in lines[:hdr] if ":" in ln}
    return r, d, {"lat": params["lat"], "lon": params["lon"], "tile": meta.get("Tile"),
                  "elevation": meta.get("Elevation"), "xy_lcc": meta.get("X & Y on Lambert Conformal Conic")}


def step_daymet(c):
    """Daymet single-pixel series: centroid for basins <= 500 km2, else the mean of several points inside."""
    require_space(5e6 * 2 * MAX_POINTS, f"{c.staid} Daymet point series")
    ddir = c.dir / "daymet"
    for k in [k for k in c.manifest["files"] if k.startswith("daymet/")]:  # replace any earlier Daymet pull
        (c.dir / k).unlink(missing_ok=True)
        del c.manifest["files"][k]
    (ddir / "points").mkdir(parents=True, exist_ok=True)
    pts, how = daymet_points(c.basin)
    frames, meta = [], []
    for i, pt in enumerate(pts):
        if i:
            time.sleep(REQUEST_SPACING_S)
        r, d, m = fetch_daymet_point(pt)
        out = ddir / "points" / f"point_{i:02d}.csv"
        out.write_text(r.text)
        c.record(out, r.url)
        frames.append(d.set_index(["year", "yday"]))
        meta.append(m)
        print(f"  Daymet point {i + 1}/{len(pts)} ({m['lat']}, {m['lon']}): {len(d)} rows")
    mean = pd.concat(frames).groupby(level=["year", "yday"]).mean().reset_index()
    forcing = ddir / "daymet_v4_basin_forcing_1980_2023.csv"
    mean.to_csv(forcing, index=False, float_format="%.3f")
    c.record(forcing, f"derived: {how} (points/*.csv)")
    c.step_done("daymet", method=how, n_points=len(pts), points=meta, rows=len(mean),
                forcing_file=str(forcing.relative_to(c.dir)))
    print(f"  Daymet forcing: {how}, {len(mean)} rows")


STEPS = {"basin": step_basin, "nwis": step_nwis, "nlcd": step_nlcd, "daymet": step_daymet}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("staid")
    ap.add_argument("--steps", default="basin,nwis,nlcd,daymet")
    ap.add_argument("--basin-source", default="nldi", choices=["nldi", "nhdplushr"])
    a = ap.parse_args()
    BASIN_SOURCE["source"] = a.basin_source
    c = Catchment(a.staid)
    for name in a.steps.split(","):
        before = free_bytes()
        print(f"[{a.staid}] {name}: {before / 1e9:.2f} GB free before")
        STEPS[name](c)
        print(f"[{a.staid}] {name}: done, {free_bytes() / 1e9:.2f} GB free after "
              f"({(before - free_bytes()) / 1e6:+.1f} MB used)")


if __name__ == "__main__":
    import rasterio.warp  # noqa: F401  (submodule import for transform_bounds)
    main()
