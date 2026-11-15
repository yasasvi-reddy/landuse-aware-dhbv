"""Shared paths, constants and helpers for Phase 1 screening and acquisition."""
import os
import shutil
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
GAGES_CSV = RAW / "gagesii" / "csv"
CACHE = RAW / "_screening_cache"
DOCS = ROOT / "docs" / "phase1"

START, END = "1985-01-01", "2023-12-31"
YEARS = list(range(1985, 2024))

NWIS_DV = "https://waterservices.usgs.gov/nwis/dv/"
NLDI = "https://api.water.usgs.gov/nldi/linked-data/nwissite"
DAYMET_PIXEL = "https://daymet.ornl.gov/single-pixel/api/data"
NLCD_COG = ("/vsicurl/https://data.source.coop/kylebarron/usgs-landcover/annual-nlcd/c1/v1/cu/mosaic/"
            "Annual_NLCD_LndCov_{year}_CU_C1V1.tif")
NLCD_NODATA = 250
NLCD_DEVELOPED = (21, 22, 23, 24)

# Only touch the COG itself over HTTP; skip GDAL's sidecar-file probing.
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "5")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "2")

_session = requests.Session()
_session.headers["User-Agent"] = "landuse-aware-dhbv research screening (github.com/yasasvi-reddy/landuse-aware-dhbv)"


def get(url, params=None, timeout=120, retries=4):
    """GET with retry and backoff; raises on final failure."""
    for attempt in range(retries):
        try:
            r = _session.get(url, params=params, timeout=timeout)
            if r.status_code == 404:
                return r
            if r.status_code == 429:  # rate limited: honour Retry-After, else back off for at least 30 s
                wait = float(r.headers.get("Retry-After") or 30 * (attempt + 1))
                if attempt == retries - 1:
                    r.raise_for_status()
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)


def cached_text(name, fetch):
    """Return text cached under CACHE/name, calling fetch() to fill it on a miss."""
    path = CACHE / name
    if path.exists():
        return path.read_text()
    path.parent.mkdir(parents=True, exist_ok=True)
    text = fetch()
    path.write_text(text)
    return text


def free_bytes(path=ROOT):
    return shutil.disk_usage(path).free


def require_space(needed_bytes, label, margin_bytes=2 * 1024**3):
    """Stop before a download that would leave less than `margin_bytes` free."""
    free = free_bytes()
    if needed_bytes + margin_bytes > free:
        raise SystemExit(f"[disk] {label}: need ~{needed_bytes / 1e9:.2f} GB + {margin_bytes / 1e9:.0f} GB margin, "
                         f"only {free / 1e9:.2f} GB free. Stopping before download.")
    print(f"[disk] {label}: ~{needed_bytes / 1e9:.2f} GB needed, {free / 1e9:.2f} GB free -> ok")


def load_gagesii():
    """Merge the GAGES-II conterm tables used for screening into one frame keyed by STAID."""
    def read(name, cols=None):
        df = pd.read_csv(GAGES_CSV / f"conterm_{name}.txt", dtype={"STAID": str}, encoding="latin-1")
        df.columns = df.columns.str.strip()
        return df if cols is None else df[["STAID"] + cols]

    df = read("basinid", ["STANAME", "DRAIN_SQKM", "HUC02", "LAT_GAGE", "LNG_GAGE", "STATE"])
    for name, cols in [
        ("bas_classif", ["CLASS", "AGGECOREGION", "HYDRO_DISTURB_INDX"]),
        ("flowrec", ["FLOW_PCT_EST_VALUES", "ACTIVE09", "FLOWYRS_1990_2009"]),
        ("pop_infrastr", ["IMPNLCD06", "NLCD01_06_DEV"]),
        ("lc06_basin", ["DEVNLCD06", "FORESTNLCD06", "CROPSNLCD06", "PASTURENLCD06"]),
        ("hydromod_dams", ["MAJ_NDAMS_2009", "STOR_NOR_2009"]),
        ("hydromod_other", ["CANALS_PCT", "FRESHW_WITHDRAWAL", "NPDES_MAJ_DENS", "RAW_DIS_NEAREST_MAJ_NPDES"]),
    ]:
        df = df.merge(read(name, cols), on="STAID")
    for c in ("CLASS", "ACTIVE09", "STANAME", "STATE"):
        df[c] = df[c].astype(str).str.strip()
    return df.set_index("STAID")


def load_nwis(staid):
    """Daily NWIS discharge for a gauge with its USGS qualifier, one row per date.

    Reads data/raw/<staid>/nwis/ (1980-2023) if downloaded, else the screening cache (1985-2023). Returns columns:
      q_cfs           daily mean discharge (cfs), any approval status (NaN where NWIS has no numeric value)
      qualifier       USGS qualifier of that value, e.g. "A" (approved), "A:e" (approved, estimated)
      estimated       True where the qualifier contains "e": USGS-estimated (interpolated / modeled, mostly ice)
      q_cfs_measured  q_cfs with estimated days set to NaN

    Training-target policy (docs/phase1/README.md): models are trained and evaluated on q_cfs_measured only;
    estimated days are treated as missing, never as ground truth.
    """
    import io
    path = RAW / staid / "nwis" / "dv_00060_00003.rdb"
    text = path.read_text() if path.exists() else (CACHE / "nwis_dv" / f"{staid}.rdb").read_text()
    lines = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
    df = pd.read_csv(io.StringIO("\n".join([lines[0]] + lines[2:])), sep="\t", dtype=str)
    vcols = [c for c in df.columns if c.endswith("_00060_00003")]
    q = pd.Series(float("nan"), index=df.index)
    qual = pd.Series("", index=df.index)
    for c in vcols:  # take value and qualifier from the same time series (first one with a numeric value)
        v = pd.to_numeric(df[c], errors="coerce")
        take = q.isna() & v.notna()
        q[take] = v[take]
        qual[take] = df.loc[take, c + "_cd"].fillna("")
    out = pd.DataFrame({"q_cfs": q.values, "qualifier": qual.values}, index=pd.to_datetime(df["datetime"]))
    out = out[~out.index.duplicated()]
    out["estimated"] = out.qualifier.str.contains("e", regex=False)
    out["q_cfs_measured"] = out.q_cfs.where(~out.estimated)
    return out
