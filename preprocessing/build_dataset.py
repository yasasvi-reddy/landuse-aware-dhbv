"""Phase 2: build one aligned, block-structured dataset per selected catchment (docs/phase2/design.md).

    python build_dataset.py [STAID ...]      # default: every catchment in docs/phase1/selected_catchments.csv

Writes data/processed/<STAID>.nc (groups: static, weather, landuse, landuse_lag, target, annual, annual_lagged) and appends a row
to docs/phase2/dataset_summary.csv with sanity statistics.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parent / "acquisition"))
from common import DOCS as PHASE1_DOCS, RAW, get, load_gagesii, load_nwis  # noqa: E402

from definitions import (CATEGORIES, CFS_TO_M3S, DATE_END, DATE_START, RUNOFF_AREA_KM2,  # noqa: E402
                         HAMON_KPEC, LANDUSE_TIMING_LAG, NLCD_FIRST_YEAR, STATIC_LANDUSE_YEAR, TEST, TRAIN, WARMUP)
import pet_calibration  # noqa: E402
from landuse import annual_landuse, backfill_years, category_rasters, lagged_rasters  # noqa: E402
from pet import hamon_pet  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs" / "phase2"


def weather(staid, man, basin_geom):
    d = pd.read_csv(RAW / staid / man["steps"]["daymet"]["forcing_file"])
    d["date"] = pd.to_datetime(d.year.astype(str), format="%Y") + pd.to_timedelta(d.yday - 1, unit="D")
    d = d.set_index("date").rename(columns={"prcp (mm/day)": "prcp", "tmax (deg c)": "tmax", "tmin (deg c)": "tmin",
                                            "dayl (s)": "dayl"})[["prcp", "tmax", "tmin", "dayl"]]
    full = pd.date_range(DATE_START, DATE_END)
    filled = ~full.isin(d.index)  # Daymet omits Dec 31 in leap years
    d = d.reindex(full).ffill()   # fill with Dec 30's values (design.md section 5)
    d["daymet_filled"] = filled.astype(np.int8)
    d["tmean"] = (d.tmax + d.tmin) / 2
    eto, n_cells, _ = pet_calibration.gridmet_eto(staid, basin_geom, get)
    cal = pet_calibration.monthly_coefficients(d, eto)
    cal["n_gridmet_cells"] = n_cells
    d["pet"] = pet_calibration.apply(d, cal.coef)
    d.index.name = "date"
    fixed = pd.Series(hamon_pet(d.tmean, d.dayl, kpec=HAMON_KPEC), index=d.index)
    return d, cal, fixed


def target(staid, area_km2):
    q = load_nwis(staid).reindex(pd.date_range(DATE_START, DATE_END))
    to_mm = CFS_TO_M3S * 86400 / (area_km2 * 1e6) * 1000
    t = pd.DataFrame({"q_mm": q.q_cfs * to_mm, "q_mm_measured": q.q_cfs_measured * to_mm,
                      "estimated": q.estimated.fillna(False).astype(np.int8)})
    t.index.name = "date"
    return t


def climate_attributes(w):
    """CAMELS-style climate attributes over the TRAINING period only (design.md section 7)."""
    w = w.loc[TRAIN[0]:TRAIN[1]]
    p, t = w.prcp, w.tmean
    years = w.index.year.nunique()

    def spells(mask):
        runs = mask.astype(int).groupby((~mask).cumsum()).sum()
        runs = runs[runs > 0]
        return float(runs.mean()) if len(runs) else 0.0

    high = p >= 5 * p.mean()
    low = p < 1.0
    return {"p_mean": float(p.mean()), "pet_mean": float(w.pet.mean()),
            "aridity": float(w.pet.mean() / p.mean()), "frac_snow": float(p[t < 0].sum() / p.sum()),
            "high_prec_freq": float(high.sum() / years), "high_prec_dur": spells(high),
            "low_prec_freq": float(low.sum() / years), "low_prec_dur": spells(low)}


def static_block(staid, g, w, annual):
    a = g.loc[staid]
    s = {"log_area_km2": float(np.log10(runoff_area(staid, g))), "elev_mean_m": a.ELEV_MEAN_M_BASIN, "slope_pct": a.SLOPE_PCT,
         "compactness": a.BAS_COMPACTNESS, "awc": a.AWCAVE, "permeability": a.PERMAVE, "clay_pct": a.CLAYAVE,
         "sand_pct": a.SANDAVE, "rock_depth": a.ROCKDEPAVE, "water_table_depth": a.WTDEPAVE, "topwet": a.TOPWET}
    s.update(climate_attributes(w))
    s.update({f"static_{k}": float(annual.at[STATIC_LANDUSE_YEAR, f"pct_{k}"]) for k in CATEGORIES})
    return pd.Series({k: float(v) for k, v in s.items()}, name="value")


def gagesii_static():
    """GAGES-II attributes for the static block (topo, morph, soils, hydro tables)."""
    from common import GAGES_CSV

    def read(name, cols):
        df = pd.read_csv(GAGES_CSV / f"conterm_{name}.txt", dtype={"STAID": str}, encoding="latin-1")
        df.columns = df.columns.str.strip()
        return df.set_index("STAID")[cols]

    return pd.concat([load_gagesii()[["DRAIN_SQKM"]],
                      read("topo", ["ELEV_MEAN_M_BASIN", "SLOPE_PCT"]), read("bas_morph", ["BAS_COMPACTNESS"]),
                      read("soils", ["AWCAVE", "PERMAVE", "CLAYAVE", "SANDAVE", "ROCKDEPAVE", "WTDEPAVE"]),
                      read("hydro", ["TOPWET"])], axis=1)


def runoff_area(staid, g):
    """Drainage area (km2) for runoff depth and the area attribute: definitions.RUNOFF_AREA_KM2 override (a fixed
    value, or None = area of the catchment's basin outline), else GAGES-II DRAIN_SQKM."""
    if staid not in RUNOFF_AREA_KM2:
        return float(g.at[staid, "DRAIN_SQKM"])
    val, _ = RUNOFF_AREA_KM2[staid]
    if val is None:
        return float(gpd.read_file(RAW / staid / "basin.geojson").to_crs("EPSG:5070").area.iloc[0] / 1e6)
    return float(val)


def basin_outline_method(staid, man):
    if man.get("basin_source") == "nhdplushr":
        props = json.loads((RAW / staid / "basin.geojson").read_text())["features"][0]["properties"]
        return (f"{props['source']}; snapped outlet NHDPlusID {props['snapped_nhdplusid']}; "
                f"{props['n_catchments_found']} catchments, {props['polygon_area_km2']} km2 "
                f"(VAA TotDASqKm {props['vaa_totdasqkm_at_outlet']}). Previous NLDI outline: basin_nldi.geojson")
    return "USGS NLDI basin service (NHDPlus V2 catchments upstream of the gauge)"


def runoff_area_source(staid):
    return RUNOFF_AREA_KM2[staid][1] if staid in RUNOFF_AREA_KM2 else "GAGES-II DRAIN_SQKM"


def daily_from_annual(annual, cols, dates):
    return annual[cols].reindex(dates.year).set_axis(dates)


def build(staid, sel, g):
    man = json.loads((RAW / staid / "manifest.json").read_text())
    basin = gpd.read_file(RAW / staid / "basin.geojson").to_crs("EPSG:4326").geometry.iloc[0]
    w, cal, pet_fixed = weather(staid, man, basin)
    dates = w.index
    cats = category_rasters(RAW / staid / "nlcd", basin)
    # Unlagged table, indexed by NLCD year: static 2006 snapshot, /annual group, subset definitions.
    annual = backfill_years(annual_landuse(cats), dates.year.min())
    # Model inputs: indexed by calendar year c, built from NLCD(c - LANDUSE_TIMING_LAG); lag features are computed on
    # this lagged series (definitions.LANDUSE_TIMING_LAG).
    lagged = backfill_years(annual_landuse(lagged_rasters(cats, LANDUSE_TIMING_LAG)), dates.year.min())
    lu_cols = [f"pct_{k}" for k in CATEGORIES] + ["landuse_backfilled"]
    lag_cols = [f"change_3yr_{k}" for k in CATEGORIES] + ["change_magnitude_3yr", "years_since_major_transition",
                                                         "transition_censored"]
    lu = daily_from_annual(lagged, lu_cols, dates)
    lag = daily_from_annual(lagged, lag_cols, dates)
    tg = target(staid, runoff_area(staid, g))
    st = static_block(staid, g, w, annual)

    r = sel.loc[staid]
    attrs = {"staid": staid, "name": r.STANAME, "cluster": r.cluster, "drain_sqkm_gagesii": float(g.at[staid,
             "DRAIN_SQKM"]), "runoff_area_km2": runoff_area(staid, g),
             "runoff_area_source": runoff_area_source(staid),
             "basin_outline_source": man.get("basin_source", "nldi"),
             "basin_outline_method": basin_outline_method(staid, man),
             "nested_upstream_selected": str(r.nested_upstream_selected or ""),
             "nested_downstream_selected": str(r.nested_downstream_selected or ""),
             "effluent_pct_of_mean_flow": float(r.effluent_pct_of_mean_flow),
             "daymet_method": man["steps"]["daymet"]["method"], "design": "docs/phase2/design.md",
             "warmup": " to ".join(WARMUP), "train": " to ".join(TRAIN), "test": " to ".join(TEST),
             "pet": "Hamon (Lu et al. 2005 form) x monthly coefficient calibrated to gridMET ETo over train",
             "main_comparison": int(bool(r.main_comparison)), "exclusion_reason": str(r.exclusion_reason or ""),
             "landuse_timing": f"every day of calendar year c uses Annual NLCD year c-{LANDUSE_TIMING_LAG} "
                               "(land use and lag features; lag features computed on the lagged series); "
                               f"c <= {NLCD_FIRST_YEAR} uses the NLCD {NLCD_FIRST_YEAR} backfill"}
    attrs = {k: ("" if (isinstance(v, float) and np.isnan(v)) else v) for k, v in attrs.items()}

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{staid}.nc"
    path.unlink(missing_ok=True)
    root = xr.Dataset(attrs=attrs)
    root.to_netcdf(path, engine="netcdf4")
    blocks = {
        "static": xr.Dataset({"value": ("attribute", st.values)}, coords={"attribute": st.index.values}),
        "weather": xr.Dataset.from_dataframe(w),
        "landuse": xr.Dataset.from_dataframe(lu.rename_axis("date")),
        "landuse_lag": xr.Dataset.from_dataframe(lag.rename_axis("date")),
        "target": xr.Dataset.from_dataframe(tg),
        "annual": xr.Dataset.from_dataframe(annual),
        "annual_lagged": xr.Dataset.from_dataframe(lagged),
        "pet_calibration": xr.Dataset.from_dataframe(cal),
    }
    for name, ds in blocks.items():
        ds.to_netcdf(path, group=name, mode="a", engine="netcdf4")

    lu85, lu23 = annual.loc[NLCD_FIRST_YEAR], annual.loc[2023]
    return {"STAID": staid, "cluster": r.cluster, "main_comparison": bool(r.main_comparison),
            "exclusion_note": ("excluded from main comparison: " + str(r.exclusion_reason).split(":")[0])
            if not r.main_comparison else "", "days": len(dates),
            "weather_nan": int(w[["prcp", "tmax", "tmin", "dayl"]].isna().sum().sum()),
            "daymet_filled_days": int(w.daymet_filled.sum()),
            "p_mean_mm_d_train": round(st.p_mean, 2), "pet_mean_mm_d_train": round(st.pet_mean, 2),
            "pet_fixed_k1.2_mm_yr": round(float(pet_fixed.loc[TRAIN[0]:TRAIN[1]].mean() * 365.25), 0),
            "pet_calibrated_mm_yr": round(float(w.pet.loc[TRAIN[0]:TRAIN[1]].mean() * 365.25), 0),
            "pet_cal_over_fixed": round(float(w.pet.loc[TRAIN[0]:TRAIN[1]].mean()
                                              / pet_fixed.loc[TRAIN[0]:TRAIN[1]].mean()), 3),
            "hamon_coef_min": round(float(cal.coef.min()), 2), "hamon_coef_max": round(float(cal.coef.max()), 2),
            "q_mean_mm_d": round(float(tg.q_mm.mean()), 2),
            "runoff_ratio_train": round(float(tg.q_mm.loc[TRAIN[0]:TRAIN[1]].mean() / st.p_mean), 3),
            "q_measured_frac_1985_2023": round(float(tg.q_mm_measured.loc["1985":].notna().mean()), 3),
            "urban_1985": round(lu85.pct_urban, 1), "urban_2023": round(lu23.pct_urban, 1),
            "pct_sum_max_dev": round(float((annual[[f"pct_{k}" for k in CATEGORIES]].sum(axis=1) - 100).abs().max()),
                                     6),
            "min_valid_frac": round(float(annual.valid_frac.min()), 4),
            "major_transition_years": int(annual.major_transition.sum()),
            "max_change_magnitude_3yr": round(float(annual.change_magnitude_3yr.max()), 2),
            "file_mb": round(path.stat().st_size / 1e6, 2)}


def main():
    sel = pd.read_csv(PHASE1_DOCS / "selected_catchments.csv", dtype={"STAID": str}).set_index("STAID")
    staids = sys.argv[1:] or list(sel.index)
    g = gagesii_static()
    rows = []
    for s in staids:
        rows.append(build(s, sel, g))
        print(rows[-1])
    DOCS.mkdir(parents=True, exist_ok=True)
    new = pd.DataFrame(rows).set_index("STAID")
    path = DOCS / "dataset_summary.csv"
    if path.exists() and sys.argv[1:]:  # partial rebuild: update only these rows, keep the others
        old = pd.read_csv(path, dtype={"STAID": str}).set_index("STAID")
        new = pd.concat([old.drop(index=new.index, errors="ignore"), new]).reindex(
            [s for s in sel.index if s in set(old.index) | set(new.index)])
    new.to_csv(path)


if __name__ == "__main__":
    main()
