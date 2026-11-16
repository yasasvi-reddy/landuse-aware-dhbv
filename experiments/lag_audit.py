"""Print which Annual NLCD year the daily /landuse and /landuse_lag blocks carry (docs/phase4/lag_audit.md).

    python experiments/lag_audit.py [STAID ...]      # default: 02334885 05551200; water years 2000, 2001, 2010
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "preprocessing"))
sys.path.insert(0, str(ROOT / "models"))
from blocks import load_blocks  # noqa: E402
from data import verify_frozen_dataset  # noqa: E402

CAT = ["pct_urban", "pct_developed_open", "pct_agriculture", "pct_forest", "pct_wetland_water", "pct_other"]
LAG = ["change_3yr_urban", "change_magnitude_3yr", "years_since_major_transition"]


def src_year(row, cols, table):
    return [y for y in table.index if np.allclose(table.loc[y, cols].astype(float).values,
                                                  row[cols].astype(float).values, atol=1e-6)]


def main(staids):
    print("dataset:", verify_frozen_dataset())
    for s in staids:
        b = load_blocks(s, ("landuse", "landuse_lag", "annual", "static"))
        lu, lag, an, st = b["landuse"], b["landuse_lag"], b["annual"], b["static"]
        print(f"\n=== {s} ===  annual NLCD pct_urban: "
              + ", ".join(f"{y}:{an.at[y, 'pct_urban']:.2f}" for y in (1998, 1999, 2000, 2001, 2008, 2009, 2010)))
        for wy in (2000, 2001, 2010):
            d = lu.loc[f"{wy - 1}-10-01":f"{wy}-09-30"]
            print(f" WY{wy} ({d.index[0].date()}..{d.index[-1].date()}, {len(d)} days):")
            for _, g in d.groupby((d[CAT].diff().abs().sum(axis=1) > 0).cumsum()):
                r, lg = g.iloc[0], lag.loc[g.index[0]]
                print(f"   {g.index[0].date()}..{g.index[-1].date()} ({len(g):3d} d): land-use = NLCD "
                      f"{src_year(r, CAT, an)}  urban {r.pct_urban:.2f}, forest {r.pct_forest:.2f}, agric "
                      f"{r.pct_agriculture:.2f} | lag block = year {src_year(lg, LAG, an)}")
        years = lu.index.year
        cal = np.allclose(lu[CAT].values, an.loc[np.clip(years, 1985, 2023), CAT].values, atol=1e-6)
        prev = np.allclose(lu[CAT].values, an.loc[np.clip(years - 1, 1985, 2023), CAT].values, atol=1e-6)
        lagcal = np.allclose(lag[LAG].values.astype(float), an.loc[years, LAG].values.astype(float), atol=1e-6)
        print(f" whole record 1980-2023: every day = NLCD(calendar year of the day) [1980-84 = NLCD 1985]: {cal};  "
              f"= NLCD(calendar year - 1): {prev};  lag block = annual row of same calendar year: {lagcal}")
        print(f" static block 2006 snapshot: static_urban {st['static_urban']:.2f} == NLCD 2006 pct_urban "
              f"{an.at[2006, 'pct_urban']:.2f}: {abs(st['static_urban'] - an.at[2006, 'pct_urban']) < 1e-6}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["02334885", "05551200"])
