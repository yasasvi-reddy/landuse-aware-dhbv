"""Land-use timing test for dataset-v2 (definitions.LANDUSE_TIMING_LAG; docs/phase4/dataset-v2/DATA_FREEZE.md).

    python tests/test_landuse_timing.py          # prints the audit table and asserts; exits non-zero on failure
    pytest tests/test_landuse_timing.py

Rule: every day of calendar year c uses Annual NLCD year c-1, for /landuse and /landuse_lag. Lag features are computed
on the lagged series: change_3yr(c) = NLCD(c-1) - NLCD(c-4); the major-transition clock runs on the lagged series.
Days with c-1 < 1985 use the NLCD 1985 backfill. Expected values are recomputed here independently from the
unlagged /annual table (NLCD-year indexed), not taken from the build code.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "preprocessing"))
from blocks import load_blocks  # noqa: E402
from definitions import CATEGORIES, LAG_YEARS, MAJOR_TRANSITION_PP, NLCD_FIRST_YEAR  # noqa: E402

PCT = [f"pct_{k}" for k in CATEGORIES]
PRINT_STAIDS = ["02334885", "05551200"]
PRINT_WY = [2000, 2001, 2010]
LAG = 1


def nlcd_year(c):
    """Annual NLCD year feeding calendar year c under the rule."""
    return np.maximum(np.asarray(c) - LAG, NLCD_FIRST_YEAR)


def expected_lag_features(an, years):
    """Lag features on the lagged series, from the unlagged annual table (NLCD-year indexed)."""
    first = NLCD_FIRST_YEAR + LAG  # first calendar year with a genuinely lagged (non-backfilled) value
    out = pd.DataFrame(index=years)
    for k in CATEGORIES:
        out[f"change_3yr_{k}"] = [0.0 if c < first else
                                  an.at[nlcd_year(c), f"pct_{k}"] - an.at[nlcd_year(max(c - LAG_YEARS, first)),
                                                                          f"pct_{k}"] for c in years]
    # gross pixel change over the lagged 3-year window = unlagged table's 3-year gross change at NLCD year c-1
    out["change_magnitude_3yr"] = [0.0 if c < first else an.at[nlcd_year(c), "change_magnitude_3yr"] for c in years]
    # transition clock on the lagged series: a major transition at calendar year c is NLCD gross 1-yr change
    # from NLCD(c-2) to NLCD(c-1), i.e. the unlagged table's change_magnitude_1yr at NLCD year c-1
    last, since, cens = None, [], []
    for c in years:
        if c > first and an.at[nlcd_year(c), "change_magnitude_1yr"] >= MAJOR_TRANSITION_PP:
            last = c
        since.append(c - last if last is not None else c - years[0])
        cens.append(int(last is None))
    out["years_since_major_transition"], out["transition_censored"] = since, cens
    return out


def check(staid, verbose=False):
    b = load_blocks(staid, ("landuse", "landuse_lag", "annual"))
    lu, lag, an = b["landuse"], b["landuse_lag"], b["annual"]
    cal = lu.index.year
    assert cal.min() == 1980 and cal.max() == 2023, staid
    # 1. land-use percentages: every day = NLCD(c-1) (1985 backfill before), compared value by value
    want = an.loc[nlcd_year(cal), PCT].to_numpy()
    assert np.array_equal(lu[PCT].to_numpy(), want), f"{staid}: /landuse is not NLCD(c-1) on every day"
    assert (lu.landuse_backfilled.to_numpy() == (cal - LAG < NLCD_FIRST_YEAR).astype(int)).all(), staid
    # 2. lag features from the lagged series
    years = list(range(1980, 2024))
    exp = expected_lag_features(an, years)
    got = lag.groupby(lag.index.year).first()
    for col in exp.columns:
        assert np.allclose(got[col].to_numpy(dtype=float), exp[col].to_numpy(dtype=float), atol=1e-9), \
            f"{staid}: {col} differs from the lagged-series definition"
    assert (lag.groupby(lag.index.year).nunique().max() == 1).all(), f"{staid}: lag features vary within a year"
    if verbose:
        print(f"\n=== {staid} ===")
        for wy in PRINT_WY:
            d = lu.loc[f"{wy - 1}-10-01":f"{wy}-09-30"]
            print(f" WY{wy}:")
            for _, g in d.groupby(d.index.year):
                src = [y for y in an.index if np.array_equal(an.loc[y, PCT].to_numpy(), g[PCT].iloc[0].to_numpy())]
                c = g.index[0].year
                print(f"   {g.index[0].date()}..{g.index[-1].date()} ({len(g):3d} d, calendar {c}): NLCD "
                      f"{int(nlcd_year(c))} (values match NLCD {src}); urban {g.pct_urban.iloc[0]:.2f}; "
                      f"change_3yr_urban {lag.loc[g.index[0], 'change_3yr_urban']:+.2f} "
                      f"(= NLCD{c - 1} - NLCD{c - 4}: "
                      f"{an.at[c - 1, 'pct_urban'] - an.at[max(c - 4, NLCD_FIRST_YEAR), 'pct_urban']:+.2f})")
    return True


def test_landuse_timing_all_catchments():
    files = sorted((ROOT / "data" / "processed").glob("*.nc"))
    assert len(files) == 21
    for f in files:
        check(f.stem, verbose=f.stem in PRINT_STAIDS)


if __name__ == "__main__":
    test_landuse_timing_all_catchments()
    print("\nASSERTION PASSED: every day of 1980-2023 in all 21 files uses NLCD(c-1) (1985 backfill before 1986), "
          "for land use and lag features")
