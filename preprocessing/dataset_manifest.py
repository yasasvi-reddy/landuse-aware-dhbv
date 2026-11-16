"""Write a frozen-dataset manifest: whole-file SHA-256 plus a content hash per block of every processed NetCDF.

    python preprocessing/dataset_manifest.py <out.csv> [--dir data/processed]

A block hash covers the group's variable names, dtypes, shapes, values and coordinates (not file-format metadata),
so two builds with identical block contents get identical block hashes even when their file bytes differ.
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("static", "weather", "landuse", "landuse_lag", "target", "annual", "annual_lagged", "pet_calibration")


def block_hash(path, group):
    try:
        with xr.open_dataset(path, group=group, engine="netcdf4") as ds:
            ds = ds.load()
    except OSError:
        return ""
    h = hashlib.sha256()
    for name in sorted(ds.variables):
        v = ds[name].values
        if v.dtype.kind in "OU":
            v = np.asarray(v.astype(str))
        h.update(f"{name}|{v.dtype.str}|{v.shape}".encode())
        h.update(np.ascontiguousarray(v).tobytes())
    return h.hexdigest()


def manifest(directory):
    rows = []
    for f in sorted(Path(directory).resolve().glob("*.nc")):
        with xr.open_dataset(f, engine="netcdf4") as d:
            a = dict(d.attrs)
        rows.append({"file": str(f.relative_to(ROOT)), "staid": f.stem,
                     "sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "bytes": f.stat().st_size,
                     "main_comparison": int(a.get("main_comparison", 1)),
                     **{f"sha256_{g}": block_hash(f, g) for g in GROUPS}})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--dir", default=str(ROOT / "data" / "processed"))
    a = ap.parse_args()
    m = manifest(a.dir)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    m.to_csv(a.out, index=False)
    print(f"{len(m)} files -> {a.out}")
