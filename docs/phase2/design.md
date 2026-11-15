# Phase 2 design: fixed definitions

Written 2026-11-14, before any Phase 2 data was computed. These definitions are the contract for
`preprocessing/` and are encoded as constants in `preprocessing/definitions.py`. Changing one means changing it
here and rerunning everything; none of them is tuned on the data.

## 1. Annual NLCD → functional categories

Annual NLCD Collection 1 v1 land-cover classes are mapped to five categories:

| Category | NLCD classes | Rationale |
|---|---|---|
| `urban` | 21 Developed open space, 22 low, 23 medium, 24 high intensity | impervious / urban (roadmap) |
| `agriculture` | 81 Pasture/hay, 82 Cultivated crops | agriculture (roadmap) |
| `forest` | 41 Deciduous, 42 Evergreen, 43 Mixed forest | forest (roadmap) |
| `wetland_water` | 11 Open water, 90 Woody wetlands, 95 Emergent herbaceous wetlands | wetland-water (roadmap) |
| `other` | 12 Perennial ice/snow, 31 Barren, 52 Shrub/scrub, 71 Grassland/herbaceous | **not in the roadmap's four**; added so categories sum to 100% |

- **Fractions.** Each category is a percentage of valid (non-nodata) pixels inside the basin polygon (NLDI basin,
  NLCD's 30 m grid).
- **"Urban" is all developed classes, including 21 (open space, under 20% impervious).** It's a land-cover
  category, not an impervious-surface fraction. Annual NLCD also has a fractional impervious product; it's not
  used here, but could be added as a separate block later.

## 2. Land-use time axis

- **Years covered.** Annual NLCD covers 1985-2023, while forcing and streamflow start in 1980 for HBV warm-up.
  1980-1984 land use is set to the 1985 values and marked `landuse_backfilled = 1`. Those years should only ever
  be used as warm-up.
- **Daily values.** The value for year *y* applies to every day of year *y* (forward-filled to daily, as the
  roadmap specifies for Model B).

## 3. Land-use lag features (annual, then forward-filled)

For each year *t*:

| Feature | Definition |
|---|---|
| `change_3yr_<category>` (5 features) | `pct(t) − pct(t−3)`, signed, percentage points |
| `change_magnitude_3yr` | % of basin pixels whose functional category differs between year *t−3* and year *t* (gross pixel change, so offsetting gains and losses still count) |
| `years_since_major_transition` | `t − (last year τ ≤ t with change_magnitude_1yr(τ) ≥ 1.0 pp)`, where `change_magnitude_1yr` is the same gross pixel change between *τ−1* and *τ* |
| `transition_censored` | 1 if no major transition has occurred yet in 1986..*t*. In that case `years_since_major_transition = t − 1980` (time since the start of the record, including the backfilled 1980-1984 warm-up years, so it is never negative), a lower bound |

- **Change features before 1988** use the backfilled 1985 land use for years before 1985. So
  `change_3yr(1986) = pct(1986) − pct(1985)`, and so on.
- **The 1.0 pp transition threshold was chosen a priori.** It means 1% of the basin changing functional category
  in one year. The number of transition years per catchment is reported, so the threshold's effect is visible.

## 4. Potential evapotranspiration: Hamon

Hamon PET, in the form of Lu et al. (2005, JAWRA 41(3)), from Daymet daily temperature and day length:

```
PET [mm/day] = 0.1651 · Ld · ρsat · KPEC
Ld    = dayl / 3600 / 12                               (day length in units of 12 h)
ρsat  = 216.7 · esat / (T + 273.3)                     (saturated vapour density, g/m³)
esat  = 6.108 · exp(17.26939 · T / (T + 237.3))       (saturation vapour pressure, mb)
T     = (tmax + tmin) / 2                               (°C)
KPEC  = 1.2                                            (calibration coefficient, Lu et al. 2005)
```

Note that Feng et al. (2022) used Hargreaves PET. Hamon is this project's choice, per the roadmap.

## 5. Daymet calendar

Daymet has 365 days every year and omits Dec 31 in leap years. That day is filled with Dec 30's values and marked
`daymet_filled = 1`.

## 6. Streamflow target

- **Units.** Discharge is converted to mm/day:
  `q_mm = q_cfs · 0.0283168 · 86400 / (DRAIN_SQKM · 10⁶) · 1000`, using the GAGES-II drainage area (the USGS
  published value).
- **What's stored.**
  - `q_mm`: all values.
  - `q_mm_measured`: estimated days set to NaN. **This is the training and evaluation target** (Phase 1
    decision).
  - `estimated`: a per-day flag.

## 7. Static attributes block

All values are time-invariant per catchment:

| Group | Attributes | Source |
|---|---|---|
| Topography / morphology | `log_area_km2`, `elev_mean_m`, `slope_pct`, `compactness` | GAGES-II `DRAIN_SQKM`, `ELEV_MEAN_M_BASIN`, `SLOPE_PCT`, `BAS_COMPACTNESS` |
| Soils | `awc`, `permeability`, `clay_pct`, `sand_pct`, `rock_depth`, `water_table_depth` | GAGES-II `AWCAVE`, `PERMAVE`, `CLAYAVE`, `SANDAVE`, `ROCKDEPAVE`, `WTDEPAVE` |
| Topographic wetness | `topwet` | GAGES-II `TOPWET` |
| Climate | `p_mean`, `pet_mean`, `aridity` (PET/P), `frac_snow` (share of P on days with T < 0 °C), `high_prec_freq` / `high_prec_dur` (days with P ≥ 5 × mean daily P), `low_prec_freq` / `low_prec_dur` (days with P < 1 mm) | computed from this project's Daymet forcing, 1980-2023, CAMELS-style definitions |
| **Static land use (Model A)** | `static_urban`, `static_agriculture`, `static_forest`, `static_wetland_water`, `static_other` | Annual NLCD **2006**, same mapping as section 1 |

- **Why Annual NLCD 2006 for Model A.** It's the same product and mapping as the dynamic block, so the only
  difference between Models A and B is static vs dynamic. 2006 matches the snapshot year of the GAGES-II and
  CAMELS land-cover attributes that δHBV is normally trained with.
- **Caveat: the climate attributes span the full 1980-2023 record**, including future test years, as is
  conventional for CAMELS-style attributes. If Phase 6 needs strictly train-only statistics, recompute them over
  the training period.
- **Normalization isn't applied here.** It belongs to model training, using training-period statistics only.

## 8. Named input blocks and file layout

One file per catchment, `data/processed/<STAID>.nc` (NetCDF4, one group per block):

| Group | Dimension | Variables |
|---|---|---|
| `/static` | `attribute` | section 7 |
| `/weather` | `date` (daily, 1980-01-01..2023-12-31) | `prcp`, `tmax`, `tmin`, `tmean`, `dayl`, `pet`, `daymet_filled` |
| `/landuse` | `date` | `pct_<category>` (5), `landuse_backfilled` |
| `/landuse_lag` | `date` | the section 3 features |
| `/target` | `date` | `q_mm`, `q_mm_measured`, `estimated` |
| `/annual` | `year` | the annual (not forward-filled) land-use and lag tables, for inspection |

- **Catchment metadata** (cluster, nested pairs, areas, effluent share, data-quality notes) is stored as root
  attributes.
- **Loading.** `preprocessing/blocks.py` loads a catchment as an ordered dict of named blocks. Models choose
  blocks by name:
  - Model A: static + weather
  - Model B: + landuse
  - Model C: + landuse_lag
- **Extending.** A future spatial-embedding block is one more group and one more name. Nothing else needs to be
  restructured.
