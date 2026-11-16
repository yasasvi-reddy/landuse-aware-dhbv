"""Annual NLCD -> functional-category fractions and land-use lag features (docs/phase2/design.md sections 1-3)."""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask

from definitions import (CATEGORIES, LAG_YEARS, MAJOR_TRANSITION_PP, NLCD_FIRST_YEAR, NLCD_LAST_YEAR, NLCD_NODATA,
                         NLCD_TO_CATEGORY)

# lookup table: NLCD class code -> category index (255 = nodata / unmapped)
_LUT = np.full(256, 255, dtype=np.uint8)
for code, cat in NLCD_TO_CATEGORY.items():
    _LUT[code] = CATEGORIES.index(cat)


def category_rasters(nlcd_dir, basin_geom):
    """{year: uint8 array of category indices for the basin's pixels (255 = nodata)}, same pixel order every year."""
    out, inside = {}, None
    for year in range(NLCD_FIRST_YEAR, NLCD_LAST_YEAR + 1):
        with rasterio.open(nlcd_dir / f"Annual_NLCD_LndCov_{year}.tif") as src:
            arr = src.read(1)
            if inside is None:
                g = gpd.GeoSeries([basin_geom], crs="EPSG:4326").to_crs(src.crs).iloc[0]
                inside = ~geometry_mask([g], out_shape=arr.shape, transform=src.transform)
        vals = arr[inside]
        unmapped = set(np.unique(vals)) - set(NLCD_TO_CATEGORY) - {NLCD_NODATA}
        if unmapped:
            raise ValueError(f"NLCD {year}: classes {sorted(unmapped)} not in the fixed mapping")
        out[year] = _LUT[vals]
    return out


def lagged_rasters(cats, lag):
    """{calendar year c: category raster of NLCD year c - lag}, for c = first NLCD year + lag .. last NLCD year."""
    years = sorted(cats)
    return {c: cats[c - lag] for c in range(years[0] + lag, years[-1] + 1)}


def annual_landuse(cats):
    """Annual table indexed by year: pct_<category>, valid_frac, and the lag features of design.md section 3."""
    years = sorted(cats)
    rows = []
    for y in years:
        c = cats[y]
        valid = c != 255
        rows.append({"year": y, "valid_frac": valid.mean(),
                     **{f"pct_{k}": (c[valid] == i).mean() * 100 for i, k in enumerate(CATEGORIES)}})
    t = pd.DataFrame(rows).set_index("year")

    def gross_change(y0, y1):
        a, b = cats[max(y0, years[0])], cats[y1]
        ok = (a != 255) & (b != 255)
        return (a[ok] != b[ok]).mean() * 100

    for k in CATEGORIES:
        t[f"change_3yr_{k}"] = [t.at[y, f"pct_{k}"] - t.at[max(y - LAG_YEARS, years[0]), f"pct_{k}"] for y in years]
    t["change_magnitude_3yr"] = [gross_change(y - LAG_YEARS, y) for y in years]
    t["change_magnitude_1yr"] = [0.0] + [gross_change(y - 1, y) for y in years[1:]]
    last, since, censored = None, [], []
    for y in years:
        if y > years[0] and t.at[y, "change_magnitude_1yr"] >= MAJOR_TRANSITION_PP:
            last = y
        since.append(y - last if last is not None else y - years[0])
        censored.append(int(last is None))
    t["years_since_major_transition"] = since
    t["transition_censored"] = censored
    t["major_transition"] = (t.change_magnitude_1yr >= MAJOR_TRANSITION_PP).astype(int)
    return t


def backfill_years(t, first_year):
    """Extend the annual table back to first_year with the first NLCD year's values (design.md section 2).

    Lag features for backfilled years are no-change (0 change, censored transition clock counting from first_year).
    """
    y0 = t.index.min()
    extra = []
    for y in range(first_year, y0):
        r = t.loc[y0].copy()
        for c in t.columns:
            if c.startswith("change_"):
                r[c] = 0.0
        r["major_transition"] = 0
        r["transition_censored"] = 1
        r["years_since_major_transition"] = y - first_year
        r.name = y
        extra.append(r)
    out = pd.concat([pd.DataFrame(extra), t]) if extra else t.copy()
    out["landuse_backfilled"] = (out.index < y0).astype(int)
    if extra:  # the transition clock is censored from first_year onward until the first transition
        cens = out.transition_censored == 1
        out.loc[cens, "years_since_major_transition"] = out.index[cens] - first_year
    out.index.name = "year"
    return out
