"""Fixed Phase 2 definitions (docs/phase2/design.md). Change them there first, then here, then rerun."""

# Section 1: Annual NLCD class -> functional category
CATEGORIES = ("urban", "developed_open", "agriculture", "forest", "wetland_water", "other")
NLCD_TO_CATEGORY = {
    22: "urban", 23: "urban", 24: "urban",  # developed low/medium/high intensity: >= 20% impervious
    21: "developed_open",                    # developed open space: < 20% impervious (lawns, parks)
    81: "agriculture", 82: "agriculture",
    41: "forest", 42: "forest", 43: "forest",
    11: "wetland_water", 90: "wetland_water", 95: "wetland_water",
    12: "other", 31: "other", 52: "other", 71: "other",
}
NLCD_NODATA = 250

# Section 2: time axis
DATE_START, DATE_END = "1980-01-01", "2023-12-31"
NLCD_FIRST_YEAR, NLCD_LAST_YEAR = 1985, 2023

# Section 3: lag features
LAG_YEARS = 3
# Land-use timing (dataset-v2, user definition 2026-11-16): every day of calendar year c uses Annual NLCD year
# c - LANDUSE_TIMING_LAG, for the land-use block and the lag features. Lag features are computed on the lagged
# series. Days before the first lagged year (c <= 1985) use the NLCD 1985 backfill. dataset-v1 had no lag (c -> c).
LANDUSE_TIMING_LAG = 1
MAJOR_TRANSITION_PP = 1.0  # gross 1-year category change, % of basin pixels

# Section 4: Hamon PET (Lu et al. 2005 form), monthly coefficients calibrated per catchment (pet_calibration.py)
HAMON_KPEC = 1.2  # the fixed Lu et al. (2005) value; kept only for comparison with the calibrated coefficients
GRIDMET_ETO = ("http://thredds.northwestknowledge.net:8080/thredds/ncss/agg_met_pet_1979_CurrentYear_CONUS.nc")
GRIDMET_VAR = "daily_mean_reference_evapotranspiration_grass"

# Temporal split (design.md section 9): common to all catchments, water years
WARMUP = ("1980-01-01", "1985-09-30")
TRAIN = ("1985-10-01", "2004-09-30")   # WY1986-2004
TEST = ("2004-10-01", "2023-09-30")    # WY2005-2023
# Validation protocol for variant selection (docs/phase4/followup_plan.md): fit WY1986-1998, validate WY1999-2004.
# The test period is never used under this protocol.
FIT = ("1985-10-01", "1998-09-30")     # WY1986-1998
VAL = ("1998-10-01", "2004-09-30")     # WY1999-2004

# Section 6: discharge conversion
CFS_TO_M3S = 0.0283168

# Section 6: drainage area used for runoff depth. Default GAGES-II DRAIN_SQKM. Overrides, each with its source:
#   - USGS contributing area where materially (> 2%) smaller than GAGES-II (decision 2026-11-15)
#   - NHDPlus HR outline area where the basin was rebuilt on NHDPlus HR (decision 2026-11-15)
RUNOFF_AREA_KM2 = {
    "05427948": (17.08 * 2.589988, "USGS contributing drainage area (17.08 mi2; total 18.3 mi2)"),
    "05528500": (None, "NHDPlus HR outline area (two sources agree: USGS 50.8, NHDPlus HR 50.5 km2; "
                       "GAGES-II 58.1 is the outlier)"),  # None: use the area of data/raw/<staid>/basin.geojson
    "02146600": (None, "NHDPlus HR outline area (outline-consistency rule: NLDI outline 111.4 km2 disagreed by >5% "
                       "with GAGES-II 100.2, USGS 100.0, NHDPlus HR 100.2)"),
    "03361850": (None, "NHDPlus HR outline area (outline-consistency rule: NLDI outline 214.4 km2 disagreed by >5% "
                       "with GAGES-II 204.0, USGS 204.1, NHDPlus HR 202.3)"),
    "03362000": (None, "NHDPlus HR outline area (outline-consistency rule: NLDI outline 281.5 km2 disagreed by >5% "
                       "with the majority GAGES-II 260.4 and NHDPlus HR 257.6; USGS 277.1)"),
    "05536255": (None, "NHDPlus HR outline area (outline-consistency rule: NLDI outline 65.9 km2 disagreed by >5% "
                       "with the majority GAGES-II 60.3 and USGS 60.9; HR 63.8 used, residual +5.3% disclosed)"),
}

# Section 7: static land-use snapshot year for Model A
STATIC_LANDUSE_YEAR = 2006

# Section 8: block names, in the order models consume them
BLOCKS = ("static", "weather", "landuse", "landuse_lag", "target")
MODEL_BLOCKS = {
    "A": ("static", "weather"),
    "B": ("static", "weather", "landuse"),
    "C": ("static", "weather", "landuse", "landuse_lag"),
}
