"""Verify restored dataset files against a frozen manifest (docs/DATA_BACKUP.md).

    python preprocessing/verify_restore.py <dir with .nc files> <manifest.csv>

Matches files by name (STAID.nc) and compares whole-file SHA-256 with the manifest's `sha256` column. Exits non-zero
if any file is missing, extra, or differs. Works for dataset-v2 (docs/phase4/dataset-v2/dataset_manifest.csv) and
dataset-v1 (docs/phase3/dataset_manifest.csv; restored into data/processed_v1/).
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd


def main(directory, manifest):
    m = pd.read_csv(manifest, dtype={"staid": str})
    want = {Path(f).name: h for f, h in zip(m.file, m.sha256)}
    have = {p.name: p for p in Path(directory).glob("*.nc")}
    missing = sorted(set(want) - set(have))
    extra = sorted(set(have) - set(want))
    bad = sorted(n for n in set(want) & set(have)
                 if hashlib.sha256(have[n].read_bytes()).hexdigest() != want[n])
    print(f"{len(want)} in manifest, {len(have)} restored; missing {missing}; extra {extra}; hash mismatch {bad}")
    if missing or extra or bad:
        sys.exit(1)
    print("RESTORE VERIFIED: every file matches the manifest SHA-256")


if __name__ == "__main__":
    main(*sys.argv[1:3])
