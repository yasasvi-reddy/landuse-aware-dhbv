"""Phase 1 acquisition: download raw data for one selected catchment, clipped to its bounding box.

    python download_catchment.py STAID [--steps basin,nwis,nlcd,daymet]

Writes to data/raw/<STAID>/:
  basin.geojson                     NLDI basin polygon (NHDPlus-derived)
  gagesii_attributes.json           GAGES-II attributes used in screening
  nwis/dv_00060_00003.rdb           USGS NWIS daily mean discharge (cfs), DAYMET_START..END, as served
  nlcd/Annual_NLCD_LndCov_<yr>.tif  Annual NLCD C1V1 land cover, 1985-2023, windowed COG read of the basin bbox
  daymet/daymet_v4_daily_na_<var>_<yr>.nc  Daymet V4R1 via ORNL THREDDS NCSS, bbox subset (needs Earthdata Login)
  manifest.json                     file list, sizes, sha256, source URLs, bbox

Forcing and streamflow start in 1980 (Daymet's first year) so the model has a warm-up period before 1985.
Free disk space is checked before each step against a conservative size estimate; the step aborts if it won't fit.
"""
import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds

from common import (DOCS, END, NLCD_COG, NLCD_NODATA, NLDI, NWIS_DV, RAW, YEARS, free_bytes, get, load_gagesii,
                    require_space)

DAYMET_START = "1980-01-01"
DAYMET_YEARS = list(range(1980, 2024))
DAYMET_VARS = ["prcp", "tmax", "tmin", "dayl"]  # dayl is needed for Hamon PET
DAYMET_NCSS = "https://thredds.daac.ornl.gov/thredds/ncss/grid/ornldaac/2129/daymet_v4_daily_na_{var}_{year}.nc"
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


def step_basin(c):
    url = f"{NLDI}/USGS-{c.staid}/basin"
    out = c.dir / "basin.geojson"
    out.write_text(get(url, params={"simplified": "false"}).text)
    c.record(out, url)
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


def earthdata_session():
    """requests session authenticated for NASA Earthdata (EARTHDATA_TOKEN env var, else ~/.netrc urs entry)."""
    import requests
    s = requests.Session()
    token = os.environ.get("EARTHDATA_TOKEN")
    if token:
        s.headers["Authorization"] = f"Bearer {token}"
    # with a ~/.netrc 'machine urs.earthdata.nasa.gov' entry, requests re-sends credentials on the URS redirect
    return s


def step_daymet(c):
    w, s, e, n = c.bbox
    ncells = (e - w) * 111 * np.cos(np.radians((s + n) / 2)) * (n - s) * 111  # ~1 km cells
    est = int(ncells * 365 * 4 * len(DAYMET_VARS) * len(DAYMET_YEARS))  # float32, uncompressed upper bound
    require_space(est, f"{c.staid} Daymet (~{ncells:.0f} cells x {len(DAYMET_VARS)} vars x {len(DAYMET_YEARS)} yrs)")
    sess = earthdata_session()
    (c.dir / "daymet").mkdir(exist_ok=True)
    for var in DAYMET_VARS:
        for year in DAYMET_YEARS:
            out = c.dir / "daymet" / f"daymet_v4_daily_na_{var}_{year}.nc"
            if f"daymet/{out.name}" in c.manifest["files"]:
                continue
            url = DAYMET_NCSS.format(var=var, year=year)
            params = {"var": ["lat", "lon", var], "north": n, "west": w, "east": e, "south": s,
                      "horizStride": 1, "time_start": f"{year}-01-01T12:00:00Z",
                      "time_end": f"{year}-12-31T12:00:00Z", "timeStride": 1, "accept": "netcdf4"}
            r = sess.get(url, params=params, timeout=300)
            if r.status_code == 401:
                raise SystemExit("Daymet THREDDS returned 401: Earthdata Login credentials missing or rejected.")
            r.raise_for_status()
            if not r.content.startswith(b"\x89HDF"):
                raise SystemExit(f"Daymet {var} {year}: unexpected response {r.content[:200]!r}")
            out.write_bytes(r.content)
            c.record(out, r.url)
            c.save()
        print(f"  Daymet {var}: {len(DAYMET_YEARS)} years")
    c.step_done("daymet", vars=DAYMET_VARS, years=f"{DAYMET_YEARS[0]}-{DAYMET_YEARS[-1]}")


STEPS = {"basin": step_basin, "nwis": step_nwis, "nlcd": step_nlcd, "daymet": step_daymet}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("staid")
    ap.add_argument("--steps", default="basin,nwis,nlcd,daymet")
    a = ap.parse_args()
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
