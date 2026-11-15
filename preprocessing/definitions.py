"""Fixed Phase 2 definitions (docs/phase2/design.md). Change them there first, then here, then rerun."""

# Section 1: Annual NLCD class -> functional category
CATEGORIES = ("urban", "agriculture", "forest", "wetland_water", "other")
NLCD_TO_CATEGORY = {
    21: "urban", 22: "urban", 23: "urban", 24: "urban",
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
MAJOR_TRANSITION_PP = 1.0  # gross 1-year category change, % of basin pixels

# Section 4: Hamon PET (Lu et al. 2005)
HAMON_KPEC = 1.2

# Section 6: discharge conversion
CFS_TO_M3S = 0.0283168

# Section 7: static land-use snapshot year for Model A
STATIC_LANDUSE_YEAR = 2006

# Section 8: block names, in the order models consume them
BLOCKS = ("static", "weather", "landuse", "landuse_lag", "target")
MODEL_BLOCKS = {
    "A": ("static", "weather"),
    "B": ("static", "weather", "landuse"),
    "C": ("static", "weather", "landuse", "landuse_lag"),
}
