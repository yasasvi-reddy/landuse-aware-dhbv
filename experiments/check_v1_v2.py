"""Step 2 of the dataset-v2 change: blocks Model A consumes must be identical between dataset-v1 and dataset-v2.

    python experiments/check_v1_v2.py      # exits non-zero if any static/weather/target array differs

Compares data/processed_v1/<STAID>.nc (dataset-v1, hash-verified) with data/processed/<STAID>.nc (dataset-v2) by exact
array equality (NaN == NaN), for every variable and coordinate of each group. Also reports the land-use groups, which
are expected to differ.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
MUST_MATCH = ("static", "weather", "target", "annual", "pet_calibration")
EXPECT_DIFF = ("landuse", "landuse_lag")


def load(path, group):
    with xr.open_dataset(path, group=group, engine="netcdf4") as ds:
        return ds.load()


def identical(a, b):
    if set(a.variables) != set(b.variables):
        return False, f"variables differ: {sorted(set(a.variables) ^ set(b.variables))}"
    for v in a.variables:
        x, y = a[v].values, b[v].values
        if x.shape != y.shape or x.dtype != y.dtype:
            return False, f"{v}: shape/dtype {x.shape}/{x.dtype} vs {y.shape}/{y.dtype}"
        eq = (x == y) | (pd.isna(x) & pd.isna(y)) if x.dtype.kind in "fc" else (x == y)
        if not np.all(eq):
            return False, f"{v}: {int((~eq).sum())} values differ"
    return True, ""


def main():
    rows = []
    for f1 in sorted((ROOT / "data" / "processed_v1").glob("*.nc")):
        f2 = ROOT / "data" / "processed" / f1.name
        r = {"STAID": f1.stem}
        for g in MUST_MATCH + EXPECT_DIFF:
            ok, why = identical(load(f1, g), load(f2, g))
            r[g] = "identical" if ok else f"DIFFERS ({why})"
        rows.append(r)
    t = pd.DataFrame(rows).set_index("STAID")
    out = ROOT / "docs" / "phase4" / "dataset-v2" / "v1_v2_block_equality.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(out)
    pd.set_option("display.width", 250, "display.max_colwidth", 60)
    print(t.to_string())
    bad = [(s, g) for s in t.index for g in MUST_MATCH if t.at[s, g] != "identical"]
    assert not bad, f"blocks used by Model A differ between v1 and v2: {bad}"
    print(f"\nASSERTION PASSED: {', '.join(MUST_MATCH)} identical (exact array equality) in all {len(t)} files")


if __name__ == "__main__":
    main()
