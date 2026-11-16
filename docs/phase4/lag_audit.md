# Land-use timing audit of `dataset-v1` (2026-11-16)

**Finding: `dataset-v1` does not apply a Y−1 rule.** No lag or shift is applied anywhere in the build. Each day
carries the Annual NLCD values of **its own calendar year**:
- **Water year *y*, 1 Oct-31 Dec:** NLCD(*y* − 1).
- **Water year *y*, 1 Jan-30 Sep:** NLCD(*y*).
- **1980-1984:** NLCD 1985 (backfill).

So the block is neither "NLCD(*y*) for water year *y*" nor "NLCD(*y* − 1) for water year *y*". It is aligned to the
calendar year.

**Where this happens in the code:**
- `preprocessing/build_dataset.py`, `daily_from_annual`: `annual[cols].reindex(dates.year)`, with no offset.
- The `/landuse_lag` block uses the same function and the same alignment.
- `preprocessing/landuse.py` computes the lag features within each annual row: change over *t* − 3 .. *t*, and
  time since transition up to *t*. They are not shifted either.
- The 2006 static snapshot in `/static` is exactly NLCD 2006.

**No data was rebuilt and no model retrained.** Versioning of any correction is the user's decision.

## Evidence (verbatim output, `experiments/lag_audit.py`)

```
dataset: dataset-v1

=== 02334885 ===  annual NLCD pct_urban: 1998:20.21, 1999:27.55, 2000:28.29, 2001:28.63, 2008:46.96, 2009:47.43, 2010:47.69
 WY2000 (1999-10-01..2000-09-30, 366 days):
   1999-10-01..1999-12-31 ( 92 d): land-use = NLCD [1999]  urban 27.55, forest 40.57, agric 8.46 | lag block = year [1999]
   2000-01-01..2000-09-30 (274 d): land-use = NLCD [2000]  urban 28.29, forest 38.84, agric 8.06 | lag block = year [2000]
 WY2001 (2000-10-01..2001-09-30, 365 days):
   2000-10-01..2000-12-31 ( 92 d): land-use = NLCD [2000]  urban 28.29, forest 38.84, agric 8.06 | lag block = year [2000]
   2001-01-01..2001-09-30 (273 d): land-use = NLCD [2001]  urban 28.63, forest 36.51, agric 7.66 | lag block = year [2001]
 WY2010 (2009-10-01..2010-09-30, 365 days):
   2009-10-01..2009-12-31 ( 92 d): land-use = NLCD [2009]  urban 47.43, forest 27.29, agric 4.95 | lag block = year [2009]
   2010-01-01..2010-09-30 (273 d): land-use = NLCD [2010]  urban 47.69, forest 27.16, agric 4.80 | lag block = year [2010]
 whole record 1980-2023: every day = NLCD(calendar year of the day) [1980-84 = NLCD 1985]: True;  = NLCD(calendar year - 1): False;  lag block = annual row of same calendar year: True
 static block 2006 snapshot: static_urban 43.89 == NLCD 2006 pct_urban 43.89: True

=== 05551200 ===  annual NLCD pct_urban: 1998:16.71, 1999:17.98, 2000:18.59, 2001:18.90, 2008:28.05, 2009:28.67, 2010:29.32
 WY2000 (1999-10-01..2000-09-30, 366 days):
   1999-10-01..1999-12-31 ( 92 d): land-use = NLCD [1999]  urban 17.98, forest 9.36, agric 48.51 | lag block = year [1999]
   2000-01-01..2000-09-30 (274 d): land-use = NLCD [2000]  urban 18.59, forest 9.35, agric 47.59 | lag block = year [2000]
 WY2001 (2000-10-01..2001-09-30, 365 days):
   2000-10-01..2000-12-31 ( 92 d): land-use = NLCD [2000]  urban 18.59, forest 9.35, agric 47.59 | lag block = year [2000]
   2001-01-01..2001-09-30 (273 d): land-use = NLCD [2001]  urban 18.90, forest 9.35, agric 46.91 | lag block = year [2001]
 WY2010 (2009-10-01..2010-09-30, 365 days):
   2009-10-01..2009-12-31 ( 92 d): land-use = NLCD [2009]  urban 28.67, forest 9.06, agric 37.35 | lag block = year [2009]
   2010-01-01..2010-09-30 (273 d): land-use = NLCD [2010]  urban 29.32, forest 9.06, agric 36.56 | lag block = year [2010]
 whole record 1980-2023: every day = NLCD(calendar year of the day) [1980-84 = NLCD 1985]: True;  = NLCD(calendar year - 1): False;  lag block = annual row of same calendar year: True
 static block 2006 snapshot: static_urban 25.89 == NLCD 2006 pct_urban 25.89: True
```

## Which artifacts depend on the land-use timing

| Artifact | Uses the timed blocks? | Affected by a Y−1 correction |
|---|---|---|
| `/landuse` group, all 21 files | is the block | **yes**: values change on every day |
| `/landuse_lag` group, all 21 files | is the block | **yes** |
| `/static` (2006 snapshot), `/weather`, `/target`, `/annual`, `/pet_calibration` | no | no (content unchanged, but file hashes change if the files are rewritten) |
| Model A (run1, 5 seeds) | no: static + weather only | inputs unchanged |
| Model B (5 seeds) | yes | **yes** |
| B-shuffled (5 seeds) | yes (permutes the calendar-year rows of `/landuse`) | **yes**, as the control defined "identical to B" |
| Phase 4 comparison, diagnostics (`diagnose_b.py`), separate-case evaluation of B | via B and B-shuffled | **yes** |
| Pre-registered urban-change subset (NLCD 2004 vs 2023, annual table) | annual table only | no |
| Post-change-years definition (annual urban vs water years) | annual table only | definition unchanged; the results computed with it are affected via B |
| Model C (not run) | `/landuse` + `/landuse_lag` | would need the corrected blocks |
