# Charlotte runoff decline: investigation (2026-11-15)

**Decision (2026-11-15):**

| Catchment | Decision |
|---|---|
| 02146750 | **excluded from the main comparison**, reported separately like Rowlett |
| 02146600 (Sardis) | kept, with a disclosed caveat (records rated "good" in WDR 2002, "fair" in WDR 2005) |
| 02142900 (Long Cr) | kept as a normal member |

Main comparison set: **19 catchments**.

Trigger: Model A overpredicts the Charlotte catchments. At 02146750 (McAlpine Cr below McMullen Cr), the observed
runoff ratio fell from 0.40 (train) to 0.32 (test) at flat precipitation, while urban cover rose. This was checked
as a potential confound before any model comparison.

**Files here:**
- `*_annual.csv`: annual P, Q and runoff ratio by water year.
- `incremental_02146600_02146750.csv`
- `runoff_ratio_change.png`
- `stage_discharge.png`
- `*_field_measurements.csv`: USGS field visits.
- `nid_dams_mcalpine.csv`

## 1. Gradual or step? (item 4)

| Gauge | Annual runoff ratio, WY1981-2023 | Pettitt change point | Mann-Kendall / Sen trend | P trend |
|---|---|---|---|---|
| **02146750** McAlpine below McMullen (238 km²) | **0.429 → 0.321** | **after WY1998, p < 0.001** | −0.039 / decade, p < 0.001 | none (p = 0.56) |
| 02146600 McAlpine at Sardis (100 km², nested upstream) | 0.343 → 0.307 | after WY1998, p = 0.11 (not significant) | −0.011 / decade, p = 0.19 | none |
| 02142900 Long Cr (43 km², neighbouring basin) | 0.342 → 0.311 | p = 0.95 (none) | −0.002 / decade, p = 0.86 | +49 mm/decade, p = 0.06 |

- **The change is concentrated in the incremental area between the two McAlpine gauges** (138 km²: McMullen Cr
  and lower McAlpine Cr). That area's runoff ratio is **0.488 for WY1981-1998 and 0.327 for WY1999-2023**, about
  190 mm/yr less, or roughly 19 MGD.
- **It's a step change, not a gradual trend.** Before WY1999, 02146750 ran well above both neighbours every year
  (incremental ratio up to 0.68). From WY1999 on, all three gauges converge to nearly identical ratios and move
  together. The double-mass curve for 02146750 bends at WY1998; the other two are straight
  (`runoff_ratio_change.png`).
- **The change is across the whole flow distribution, not just peaks.** Post- vs pre-1998 daily flow quantiles at
  02146750: Q10 ×0.62, Q25 ×0.74, Q50 ×0.77, Q90 ×0.66, Q99 ×0.74 (mean ×0.72). Detention basins would mainly
  attenuate peaks, not cut low flows by 38%.
- **Reading:** the anomaly looks like **excess runoff recorded at 02146750 before WY1999**, not a reduction caused
  by urbanization afterwards. Since 1999 the gauge agrees with its neighbours.

## 2. Gauge history (item 1)

**02146750** (USGS Water-Data Report NC-02 station page, `pubs.usgs.gov/wdr/wdr-nc-02/Pdf/02146750.2002.sw.pdf`):

- **Location:** "on right bank at McAlpine Creek Wastewater Treatment Plant, 150 ft downstream of McMullen Creek,
  735 ft upstream from effluent outfall."
- **Gauge:** concrete control. The datum was lowered by 1 ft on **Oct. 1, 1977** (516.51 → 515.51 ft NAVD88).
- **USGS remarks:** "Records **fair**. Records for periods of heavy overbank flow may be affected by variable
  backwater not adequately defined." Sardis Rd's records are rated "good" in WDR 2002 but "fair" in WDR 2005 (corrected 2026-11-15; the first
  version of this note said only "good").

**No relocation or datum change around 1998 is documented** in the 2002 report. The 2004 report page could not be
retrieved.

**Field measurements (465 visits since 1973, `stage_discharge.png`):**

- **The 02146750 stage-discharge relation is unstable before 1999.** Pre-1990 visits sit about 1 ft lower (the
  1977 datum change accounts for the earliest of them). The 1990-1998 visits fall off the later curve at low and
  mid stages.
- **From 1999 on, the visits lie on one tight curve.**
- **02146600's relation is stable across all eras.**

Rating instability and shifts in the pre-1999 era are consistent with a measurement-related step, but don't prove
it: USGS applies shifts to correct for exactly this.

## 3. Water management (item 2)

- **Dams (National Inventory of Dams):** 30 dams in the incremental area, with a combined storage of
  1,617 acre-ft, equivalent to 14 mm over the area. That's an order of magnitude below the ~190 mm/yr change.
  - Only four were completed in the 1990s: Lake Providence 1991, Piper Glen Dam C 1994, and two Ballantyne ponds
    in 1995 and 1997, each 19-41 acre-ft (golf and residential ponds).
  - Nothing in the inventory could remove ~19 MGD-equivalent.
- **Stormwater detention:** the Mecklenburg County post-construction ordinance took effect June 30, 2007, and the
  City of Charlotte's on July 1, 2008. Both apply to new development after those dates, about a decade after the
  WY1998 break, and detention mainly attenuates peaks. **Timing and mechanism don't match.**
- **Interbasin transfer / water supply:** Charlotte's supply comes from the Catawba River reservoirs (Lake Norman,
  Mountain Island Lake), outside this basin. No intake or transfer inside the McAlpine basin was found.
- **Wastewater:** the McAlpine Creek WWMF outfall is 735 ft downstream of the gauge, so its effluent is not
  recorded (consistent with the Phase 1 low-flow test). No earlier plant discharging above the gauge and closed
  around 1998 was found in the available records.
  - One possibility not checked: the gauge sits on the treatment plant's grounds, and plant construction or
    operations there before 1998 could have affected the gauge or channel. That would need Charlotte Water or USGS
    station records to verify.

## 4. Permitted withdrawals (item 3)

- **No public, machine-queryable source of withdrawal volumes covers this basin.** EPA ECHO covers discharges
  only. North Carolina's Water Withdrawal and Transfer Registration (withdrawals ≥ 100,000 gal/day; annual reports
  at ncwater.org) is published per facility, without a basin-level download, so it was not searched
  systematically.
- **The plausible withdrawers in this urban sub-basin** are golf courses irrigating from ponds (Quail Hollow,
  Carmel, Raintree, Piper Glen, Ballantyne). At typical volumes, under ~1 MGD each, they can't account for the
  ~19 MGD-equivalent change, and their irrigation largely returns as ET.
- **Result: no identified withdrawal explains the step.** The search was not exhaustive.

## Conclusion

The cause is **not identifiable** from available records. What the records do show:

- **Location:** confined to the 138 km² incremental area of a single gauge.
- **Timing:** a step at WY1998/1999, not a gradual trend.
- **Shape:** uniform across the flow distribution, low flows included.
- **Scope:** not shared by the upstream nested gauge or the neighbouring basin, which agree with 02146750 after 1999.
- **Measurement record:** the gauge's records are rated only "fair", and its stage-discharge relation was unstable
  before 1999.
- **Ruled out:** no dam, transfer, withdrawal or stormwater program found fits the timing and magnitude.

The most consistent explanation is a **measurement or local-infrastructure artefact in 02146750's pre-1999
record** (rating or control instability at a gauge on a treatment-plant site), but that is an inference, not a
confirmed cause.

**Why it matters for the comparison:**

- The step falls inside the training period (WY1986-2004), during the fastest urbanization (urban 30% → ~49% by
  2004).
- A model with dynamic land use (B, C) could learn "more urban → less runoff" from this catchment and attribute an
  artefact to land use, contaminating exactly the effect under test.
- Model A cannot learn it at all, so the artefact would make B/C look better than A for the wrong reason.

**Long Cr (02142900) is a different case.** Its runoff ratio is unchanged (0.33 / 0.33). Its large train-test NSE
gap (0.36) comes from Model A overpredicting it in both periods (+19% train, +28% test volume): a model bias, not a
data change.
