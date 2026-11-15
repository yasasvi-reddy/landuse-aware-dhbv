# Phase 2 design: fixed definitions

Written 2026-11-14, before any Phase 2 data was computed. These definitions are the contract for
`preprocessing/` and are encoded as constants in `preprocessing/definitions.py`. Changing one means changing it
here and rerunning everything; none of them is tuned on the data.

## 1. Annual NLCD → functional categories

Annual NLCD Collection 1 v1 land-cover classes are mapped to six categories. Revised 2026-11-14; see the note
below.

| Category | NLCD classes | Rationale |
|---|---|---|
| `urban` | 22 Developed low, 23 medium, 24 high intensity | **≥ 20% impervious** by NLCD definition (low 20-49%, medium 50-79%, high 80-100%), the infiltration/fast-runoff mechanism behind dynamic FC/K0 |
| `developed_open` | 21 Developed open space | < 20% impervious (lawns, parks, large-lot settings); kept separate so it doesn't dilute `urban` |
| `agriculture` | 81 Pasture/hay, 82 Cultivated crops | agriculture (roadmap) |
| `forest` | 41 Deciduous, 42 Evergreen, 43 Mixed forest | forest (roadmap) |
| `wetland_water` | 11 Open water, 90 Woody wetlands, 95 Emergent herbaceous wetlands | wetland-water (roadmap) |
| `other` | 12 Perennial ice/snow, 31 Barren, 52 Shrub/scrub, 71 Grassland/herbaceous | not in the roadmap's four; added so categories sum to 100% |

- **Fractions.** Each category is a percentage of valid (non-nodata) pixels inside the basin polygon (NLDI basin,
  NLCD's 30 m grid).
- **Revision 2026-11-14.** The first version folded class 21 into `urban`. That mixed lawns and parks with
  impervious development and diluted exactly the mechanism the FC/K0 parameter choice rests on.
- **Why separate categories rather than imperviousness weighting.** Two options were considered: give developed
  open space its own category, or weight each developed tier by its estimated imperviousness. Separate categories
  were chosen because they keep every category a measured land-cover fraction, need no assumed per-tier
  imperviousness values, and still sum to 100%.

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
| `change_3yr_<category>` (6 features) | `pct(t) − pct(t−3)`, signed, percentage points |
| `change_magnitude_3yr` | % of basin pixels whose functional category differs between year *t−3* and year *t* (gross pixel change, so offsetting gains and losses still count) |
| `years_since_major_transition` | `t − (last year τ ≤ t with change_magnitude_1yr(τ) ≥ 1.0 pp)`, where `change_magnitude_1yr` is the same gross pixel change between *τ−1* and *τ* |
| `transition_censored` | 1 if no major transition has occurred yet in 1986..*t*. In that case `years_since_major_transition = t − 1980` (time since the start of the record, including the backfilled 1980-1984 warm-up years, so it is never negative), a lower bound |

- **Change features before 1988** use the backfilled 1985 land use for years before 1985. So
  `change_3yr(1986) = pct(1986) − pct(1985)`, and so on.
- **The 1.0 pp transition threshold was chosen a priori.** It means 1% of the basin changing functional category
  in one year. The number of transition years per catchment is reported, so the threshold's effect is visible.

## 4. Potential evapotranspiration: Hamon, with calibrated monthly coefficients

Revised 2026-11-14.

**Base form** (Lu et al. 2005, JAWRA 41(3)), from Daymet daily temperature and day length:

```
HamonBase [mm/day] = 0.1651 · Ld · ρsat                    (KPEC = 1)
Ld    = dayl / 3600 / 12                               (day length in units of 12 h)
ρsat  = 216.7 · esat / (T + 273.3)                     (saturated vapour density, g/m³)
esat  = 6.108 · exp(17.26939 · T / (T + 237.3))       (saturation vapour pressure, mb)
T     = (tmax + tmin) / 2                               (°C)
PET(t) = C_month(t) · HamonBase(t)
```

**Calibration** (`preprocessing/pet_calibration.py`):

- **Approach:** McCabe et al. (2015, J. Hydrol. 521:389-394, doi:10.1016/j.jhydrol.2014.12.006). For each
  catchment and calendar month,
  `C_m = mean_train(reference ET, month m) / mean_train(HamonBase, month m)`.
- **Reference:** gridMET daily grass reference ET (ASCE Penman-Monteith; Abatzoglou 2013), averaged over the 4 km
  cells inside the basin.
- **Period:** the training years only (section 9). The 12 coefficients are stored in each catchment file's
  `/pet_calibration` group and in `dataset_summary.csv`.

**Provenance and departures:**

- **The first version used a fixed KPEC = 1.2 everywhere.** McCabe et al. (2015) were not considered when it was
  built, so this was missed, not deliberately set aside.
- **Their calibrated coefficients are not publicly released.** They're not in the ScienceBase item, and not in the
  NHM parameter database, which uses Jensen-Haise PET. So their *method* is reproduced with a different, openly
  available reference: they matched free-water-surface evaporation (NOAA TR NWS 33); this project uses grass
  reference ET. The two references differ in magnitude, so these coefficients are not numerically interchangeable
  with theirs.
- **If the paper's coefficient table becomes available,** `pet_calibration.monthly_coefficients` is the single
  place to swap it in.

**Was the fixed coefficient appropriate? Per cluster**, calibrated vs fixed-1.2 annual PET over the training
years:

| Cluster | Fixed 1.2 vs calibrated (annual) | Coefficient range (summer → late winter/spring) | Fixed 1.2 appropriate? |
|---|---|---|---|
| Charlotte, Atlanta (Southeast) | fixed is 8-13% low | 1.09-1.11 → 1.81-1.92 | Closest of all clusters, consistent with McCabe et al. finding the standard coefficient adequate in the southeastern US. Still low in the cool season. |
| Indiana | fixed is 13-14% low | 1.14-1.15 → 1.89-1.90 | No: underestimates spring and fall PET. |
| Des Plaines, Calumet, Fox, Hickory, Kress (IL) | fixed is 11-20% low | 1.10-1.16 → 1.87-2.04 | No: the largest corrections are here. |
| Root River, Pheasant Branch (WI) | fixed is 16-21% low | 1.12-1.17 → 1.97-2.01 | No. |
| Rowlett (TX) | fixed is 14% low | 1.19 → 1.79 | No. Summer is nearly right, the cool season is low. |

**Summary:** the single fixed coefficient is close to the calibrated value in summer in every region. It
underestimates late-winter, spring and fall PET everywhere, by up to about 2× in some months, and least so in
the Southeast. That matches the seasonal and spatial pattern McCabe et al. report.

## 5. Daymet calendar

Daymet has 365 days every year and omits Dec 31 in leap years. That day is filled with Dec 30's values and marked
`daymet_filled = 1`.

## 6. Streamflow target

- **Units.** Discharge is converted to mm/day:
  `q_mm = q_cfs · 0.0283168 · 86400 / (A · 10⁶) · 1000`.
- **Area A.** The GAGES-II drainage area by default. Overrides are listed in `definitions.RUNOFF_AREA_KM2`, each
  with its source:
  - where USGS publishes a *contributing* drainage area more than 2% smaller, A is the contributing area (rule
    added 2026-11-15);
  - where a basin was rebuilt on an NHDPlus HR outline (decision 2026-11-15, Buffalo Cr), A is that outline's area.
  - Of the 21 selected gauges, only Pheasant Branch (05427948) qualifies: 44.2 vs 46.9 km².
  - The same area is used for the static `log_area_km2` attribute.
  - Each file records `runoff_area_km2` and `runoff_area_source`.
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
| Climate | `p_mean`, `pet_mean`, `aridity` (PET/P), `frac_snow` (share of P on days with T < 0 °C), `high_prec_freq` / `high_prec_dur` (days with P ≥ 5 × mean daily P), `low_prec_freq` / `low_prec_dur` (days with P < 1 mm) | computed from this project's Daymet forcing and calibrated PET over the **training period only** (WY1986-2004, section 9), CAMELS-style definitions |
| **Static land use (Model A)** | `static_<category>` for the 6 categories | Annual NLCD **2006**, same mapping as section 1 |

- **Why Annual NLCD 2006 for Model A.** It's the same product and mapping as the dynamic block, so the only
  difference between Models A and B is static vs dynamic. 2006 matches the snapshot year of the GAGES-II and
  CAMELS land-cover attributes that δHBV is normally trained with.
- **No test-period leakage.** Climate attributes, and the PET calibration they depend on, use the training period
  only (revised 2026-11-14; the first version used 1980-2023, including test years). Static land use (2006) also
  lies in the training period.
- **Normalization isn't applied here.** It belongs to model training, using training-period statistics only
  (section 9).

## 8. Named input blocks and file layout

One file per catchment, `data/processed/<STAID>.nc` (NetCDF4, one group per block):

| Group | Dimension | Variables |
|---|---|---|
| `/static` | `attribute` | section 7 |
| `/weather` | `date` (daily, 1980-01-01..2023-12-31) | `prcp`, `tmax`, `tmin`, `tmean`, `dayl`, `pet`, `daymet_filled` |
| `/landuse` | `date` | `pct_<category>` (6), `landuse_backfilled` |
| `/landuse_lag` | `date` | the section 3 features |
| `/target` | `date` | `q_mm`, `q_mm_measured`, `estimated` |
| `/annual` | `year` | the annual (not forward-filled) land-use and lag tables, for inspection |
| `/pet_calibration` | `month` | the 12 Hamon coefficients and the monthly means behind them (section 4) |

- **Catchment metadata** (cluster, nested pairs, areas, effluent share, data-quality notes) is stored as root
  attributes.
- **Loading.** `preprocessing/blocks.py` loads a catchment as an ordered dict of named blocks. Models choose
  blocks by name:
  - Model A: static + weather
  - Model B: + landuse
  - Model C: + landuse_lag
- **Extending.** A future spatial-embedding block is one more group and one more name. Nothing else needs to be
  restructured.

## 9. Temporal split

Added 2026-11-14. One common split for all catchments, in water years (October-September):

| Period | Dates | Use |
|---|---|---|
| Warm-up | 1980-01-01 .. 1985-09-30 | state spin-up only (land use backfilled before 1985); no loss, no statistics |
| **Train** | **1985-10-01 .. 2004-09-30 (WY1986-2004, 19 years)** | fitting; normalization statistics, static climate attributes and PET calibration |
| **Test** | **2004-10-01 .. 2023-09-30 (WY2005-2023, 19 years)** | held-out evaluation; models are spun up through the preceding training period |

Encoded as `WARMUP`, `TRAIN` and `TEST` in `preprocessing/definitions.py` and stored as attributes in each
catchment file. October-December 2023 is outside both periods.

**Why this split.** Three chronological options were compared on urban (≥ 20% impervious) change inside the test
period across the 21 catchments:

| Option | Catchments with ≥ 3 pp urban change in test | Median change in test |
|---|---|---|
| Test WY2010-2023 | 8 of 21 | +2.7 pp |
| **Test WY2005-2023 (chosen)** | **20 of 21** | **+5.9 pp** |
| Test WY1986-1999 | 20 of 21 | +8.3 pp |

- **Test WY2010-2023 was rejected:** it leaves too little land-use change to test (Charlotte and much of Chicago
  had urbanized by 2010). The roadmap asks for a held-out period with documented change.
- **Test WY1986-1999 was rejected:** it has the most change, but it trains on the future to predict the past.
- **The chosen split** is chronological (no future information in training), has substantial change in both
  periods (so the land-use → parameter link can be learned and then tested), and gives equal 19-year periods.
- **The weak case is Buffalo Cr (05528500):** only +1.1 pp of urban change in the test period, so its test
  results say little about land-use dynamics.
- **Nested pairs** (`docs/phase1/nested_pairs.csv`) are split by time, not by catchment, so a nested pair never
  straddles train and test in space.

Per-catchment urban (%), train vs test:

| Cluster | STAID | Train WY1986-2004 | Test WY2005-2023 |
|---|---|---|---|
| charlotte | 02146750 | 29.8 → 49.6 (+19.8) | 49.6 → 53.9 (+4.2) |
| charlotte | 02146600 | 33.9 → 48.7 (+14.8) | 48.7 → 52.6 (+3.8) |
| charlotte | 02142900 | 15.8 → 40.5 (+24.8) | 40.5 → 53.4 (+12.9) |
| atlanta | 02334885 | 11.9 → 40.2 (+28.4) | 40.2 → 55.0 (+14.7) |
| atlanta | 02337000 | 12.4 → 24.4 (+12.0) | 24.4 → 29.5 (+5.1) |
| indiana | 03362500 | 8.9 → 13.0 (+4.1) | 13.0 → 17.3 (+4.3) |
| indiana | 03361850 | 16.4 → 24.4 (+8.0) | 24.4 → 32.5 (+8.1) |
| indiana | 03362000 | 11.6 → 17.8 (+6.3) | 17.8 → 25.9 (+8.1) |
| des_plaines | 05527800 | 9.1 → 14.3 (+5.3) | 14.3 → 19.9 (+5.5) |
| des_plaines | 05528000 | 13.0 → 21.0 (+8.0) | 21.0 → 25.7 (+4.7) |
| des_plaines | 05529000 | 21.0 → 31.7 (+10.7) | 31.7 → 36.0 (+4.3) |
| des_plaines | 05528500 | 42.7 → 53.6 (+10.9) | 53.6 → 54.7 (+1.1) |
| isolated_calumet | 05536255 | 46.2 → 56.9 (+10.7) | 56.9 → 63.0 (+6.1) |
| root_river | 04087220 | 46.4 → 57.6 (+11.2) | 57.6 → 60.8 (+3.2) |
| root_river | 04087240 | 21.1 → 26.8 (+5.7) | 26.8 → 30.5 (+3.8) |
| fox_river | 05551200 | 11.8 → 21.9 (+10.1) | 21.9 → 31.7 (+9.8) |
| fox_river | 05551700 | 11.3 → 22.2 (+10.8) | 22.2 → 30.9 (+8.7) |
| isolated_tx | 08061540 | 36.9 → 65.1 (+28.2) | 65.1 → 82.9 (+17.8) |
| isolated_wi | 05427948 | 14.1 → 31.3 (+17.2) | 31.3 → 37.3 (+5.9) |
| isolated_hickory | 05539000 | 24.6 → 42.2 (+17.6) | 42.2 → 49.5 (+7.3) |
| isolated_kress | 05540060 | 29.7 → 47.9 (+18.2) | 47.9 → 55.0 (+7.1) |
