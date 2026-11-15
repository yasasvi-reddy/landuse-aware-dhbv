"""Wastewater effluent as a fraction of streamflow, per gauge (replaces the NPDES-density proxy).

    python effluent_fraction.py STAID [STAID ...] [--out docs/phase1/effluent_fraction.csv]

For each gauge:
  1. NPDES permits inside the basin polygon: EPA ECHO facility search over the basin bbox, then point-in-polygon.
     All permit statuses are kept, since terminated permits can still have discharge history in the window.
  2. DMRs are requested only for permits that can carry meaningful volume: POTWs, major dischargers, or a permitted
     design / reported average flow >= MIN_PERMIT_MGD. The skipped permits' summed permitted flow is reported
     (skipped_permits_flow_mgd) so the cut is visible.
  3. Measured effluent flow from Discharge Monitoring Reports (ECHO effluent download), parameter 50050 "Flow, in
     conduit or thru treatment plant", monitoring location "Effluent Gross", statistical base "MO AVG" (monthly
     average, MGD; Texas reports the same quantity as "DAILY AV"). Per permit, only the main outfall (the one with the largest mean flow) is counted. Secondary
     outfalls are mostly excess-flow/CSO outfalls whose monthly averages cover discharge days only and would
     overstate volume; their flow is reported separately (secondary_outfall_mgd) for transparency.
  4. Monthly basin effluent = sum over permits. A permit's missing months are filled with its own mean over the
     window, so gaps in reporting don't read as zero discharge.
  5. Fractions over WINDOW: mean effluent / mean streamflow (the decision metric), plus the median monthly fraction
     and the fraction in the driest 10% of months for context. NWIS streamflow uses every day with a value
     (measured or estimated), since this is a volume comparison.

DMR data in ICIS-NPDES start around 2009, so the window is 2010-2023; effluent in the 1980s-90s was likely lower.
"""
import argparse
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import numpy as np
import pandas as pd

from common import CACHE, DOCS, RAW, cached_text, get, load_nwis

ECHO_FAC = "https://echodata.epa.gov/echo/cwa_rest_services.get_facilities"
ECHO_DL = "https://echodata.epa.gov/echo/cwa_rest_services.get_download"
ECHO_DMR = "https://echodata.epa.gov/echo/eff_rest_services.download_effluent_chart"
WINDOW = ("2010-01-01", "2023-12-31")
MGD_TO_CFS = 1.547229
QCOLS = "1,2,26,27,28,29,30,53,56,62,150"
MIN_PERMIT_MGD = 0.05
MONTHLY_MEAN_BASES = ("MO AVG", "DAILY AV", "30DA AVG")  # TX: DAILY AV, NC: 30DA AVG

# Plants that discharge into a basin but whose ECHO facility point is outside it (wrong/merged FRS location), found
# by the receiving-water scan (scan_missed_plants) and confirmed by review. {gauge: {npdes_id: reason}}.
MISSED = {
    "08061540": {"TX0047911": "NTMWD Rowlett Creek Regional WWTP, 1600 Los Rios Blvd, Plano (Census geocode inside "
                              "the basin, 3.1 km from its edge, upstream of the gauge). ECHO's facility record "
                              "carries the Wilson Creek RWWTP location, so the point-in-polygon search missed it"},
}

# Scan hits reviewed and NOT added (kept here so the review is reproducible):
#   05528000 / 05529000, IL0030244 NSWRD Waukegan WRF: outfall 001 (Des Plaines R per permit) averages ~20 MGD
#     (31 cfs) 2010-2023. With it, effluent upstream of Gurnee (~53 cfs) and Des Plaines (~87 cfs) would exceed
#     those gauges' 1st-percentile flows (26 and 50 cfs), so it cannot discharge above either gauge.
#   05528000: Libertyville, Mundelein, New Century, Diamond-Sylvan Lake discharge below the Gurnee gauge and are
#     already counted (inside the polygon) for Des Plaines nr Des Plaines.
#   02146600: Charlotte Water McAlpine Creek WWMF is downstream of both McAlpine gauges (see MISATTRIBUTED).
#   02337000: GA0047201 Sweetwater Creek WPCP, 1.8 MGD: location vs gauge unresolved; <= 0.9% of mean flow.
#   02142900: NC0086002 groundwater remediation system: negligible volume.
#   08061540: TX0024686 City of Garland Rowlett Creek WWTP discharges below the gauge (toward Lake Ray Hubbard).

# Plants whose facility point falls inside a basin but whose permitted receiving water is outside it (ECHO DFR
# ICISWaterBodyNames / discharge HUC12), confirmed by review. {gauge: {npdes_id: reason}}. Exclusion is per gauge.
MISATTRIBUTED = {
    "02334885": {"GA0038130": "Gwinnett County F. Wayne Hill WRC: discharge HUC12 030701030301 is outside Suwanee "
                              "Cr (031300010904); with it, effluent would exceed measured flow in dry months (353%)"},
    "05540060": {"IL0023469": "West Chicago Regional WWTP discharges to the West Branch DuPage River, not Kress Cr",
                 "IL0026808": "St. Charles Westside WWTF discharges to Mill Creek (Fox River basin)"},
    "05539000": {"IL0022519": "Joliet Eastside STP discharges to the Des Plaines River, not Hickory Cr; with it, "
                              "effluent would exceed measured flow in dry months (163%)"},
    "02146750": {"NC0024970": "Charlotte Water McAlpine Creek WWMF (facility point 320 m from the gauge): its "
                              "outfall must be downstream, since gauge flow 2010-2023 has a median of 29 cfs and is "
                              "below the plant's own minimum monthly output (34 MGD = 53 cfs) on most days"},
}
WORKERS = 4


def basin(staid):
    p = RAW / staid / "basin.geojson"
    if not p.exists():
        p = CACHE / "nldi_basin" / f"{staid}.geojson"
    return gpd.read_file(p).to_crs("EPSG:4326").geometry.iloc[0]


def permits_in_basin(staid, geom):
    w, s, e, n = geom.bounds

    def fetch():
        q = get(ECHO_FAC, params={"output": "JSON", "p_c1lon": w, "p_c1lat": s, "p_c2lon": e, "p_c2lat": n,
                                  "p_ptype": "NPD"}).json()["Results"]["QueryID"]
        return get(ECHO_DL, params={"qid": q, "output": "CSV", "qcolumns": QCOLS}).text

    d = pd.read_csv(io.StringIO(cached_text(f"echo_permits/{staid}.csv", fetch)), dtype=str)
    if d.empty:
        return d
    g = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(pd.to_numeric(d.FacLong), pd.to_numeric(d.FacLat)),
                         crs="EPSG:4326")
    return pd.DataFrame(g[g.within(geom)].drop(columns="geometry"))


def dmr_monthly_flow(npdes_id):
    """{outfall: monthly mean effluent flow (MGD) series} from DMRs over WINDOW; None if ECHO keeps failing."""
    try:
        return _dmr_monthly_flow(npdes_id)
    except Exception as e:  # e.g. persistent ECHO 502s for one permit; reported, not silently dropped
        print(f"  DMR unavailable for {npdes_id}: {str(e)[:120]}")
        return None


def _dmr_monthly_flow(npdes_id):
    def fetch():
        time.sleep(0.25)
        return get(ECHO_DMR, params={"p_id": npdes_id, "parameter_code": "50050",
                                     "start_date": "01/01/2010", "end_date": "12/31/2023"}, timeout=90, retries=2).text

    text = cached_text(f"echo_dmr/{npdes_id}.csv", fetch)
    if not text.strip() or not text.startswith("activity_id"):
        return {}
    d = pd.read_csv(io.StringIO(text), dtype=str)
    # Monthly average flow is reported as "MO AVG" by most states but "DAILY AV" (average daily flow over the
    # month) by Texas and "30DA AVG" by North Carolina; all are the monthly mean. Use MO AVG where a permit reports
    # several.
    d = d[(d.monitoring_location_desc == "Effluent Gross") & (d.dmr_unit_desc == "MGD")
          & d.statistical_base_short_desc.isin(MONTHLY_MEAN_BASES)]
    if d.statistical_base_short_desc.nunique() > 1:
        d = d[d.statistical_base_short_desc == MONTHLY_MEAN_BASES[0]]
    d["value"] = pd.to_numeric(d.dmr_value_nmbr, errors="coerce")
    d["month"] = pd.to_datetime(d.monitoring_period_end_date, format="%m/%d/%Y").dt.to_period("M")
    d = d.dropna(subset=["value"])
    return {o: g.groupby("month").value.mean() for o, g in d.groupby("perm_feature_nmbr")}


ECHO_DFR = "https://echodata.epa.gov/echo/dfr_rest_services.get_dfr"


def receiving_water(npdes_id):
    """Permitted receiving water body name(s) and discharge HUC12 from the ECHO Detailed Facility Report.

    Plants are assigned to basins by facility location, which can differ from the outfall; the receiving water is
    the check that the plant actually discharges into the gauge's river network."""
    try:
        d = json.loads(cached_text(f"echo_dfr/{npdes_id}.json", lambda: get(
            ECHO_DFR, params={"p_id": npdes_id, "output": "JSON"}, timeout=120, retries=2).text))
        w = (d["Results"].get("Watersheds") or {}).get("WBD12s") or [{}]
        return w[0].get("ICISWaterBodyNames") or "", w[0].get("WBD12") or ""
    except Exception as e:
        return f"(lookup failed: {str(e)[:60]})", ""


def nwis_monthly_cfs(staid):
    from common import load_nwis  # shared reader keeps the qualifier per day
    q = load_nwis(staid).q_cfs.loc[WINDOW[0]:WINDOW[1]].dropna()
    return q.mean(), q.resample("MS").mean().to_period("M")


def effluent_fraction(staid):
    geom = basin(staid)
    perms = permits_in_basin(staid, geom)
    months = pd.period_range(WINDOW[0], WINDOW[1], freq="M")
    total = pd.Series(0.0, index=months)
    plants, secondary = [], 0.0
    q_p25 = float(load_nwis(staid).q_cfs.loc[WINDOW[0]:WINDOW[1]].dropna().quantile(0.25))
    flow = pd.concat([pd.to_numeric(perms.get(c), errors="coerce") for c in
                      ("CWPTotalDesignFlowNmbr", "CWPActualAverageFlowNmbr")], axis=1).max(axis=1)
    relevant = (perms.CWPFacilityTypeIndicator == "POTW") | (perms.CWPMajorMinorStatusFlag == "M") | \
        (flow >= MIN_PERMIT_MGD)
    skipped_mgd = float(flow[~relevant].fillna(0).sum())
    perms = perms[relevant]
    for pid, why in MISSED.get(staid, {}).items():  # add confirmed plants whose ECHO location is wrong
        if pid not in set(perms.SourceID):
            perms = pd.concat([perms, pd.DataFrame([{"SourceID": pid, "CWPName": why.split(",")[0],
                                                     "CWPFacilityTypeIndicator": "POTW",
                                                     "CWPMajorMinorStatusFlag": "M"}])], ignore_index=True)
    with ThreadPoolExecutor(WORKERS) as ex:
        dmrs = dict(zip(perms.SourceID, ex.map(dmr_monthly_flow, perms.SourceID)))
    unavailable, excluded = [], []
    for _, p in perms.iterrows():
        if p.SourceID in MISATTRIBUTED.get(staid, {}):
            excluded.append(f"{p.SourceID}: {MISATTRIBUTED[staid][p.SourceID]}")
            continue
        outfalls = dmrs[p.SourceID]
        if outfalls is None:  # ECHO failed for this permit: fall back to its last-year (else permit) average flow
            fb = pd.to_numeric(pd.Series([p.get("PastCalYrAverageFlow"), p.get("CWPActualAverageFlowNmbr")]),
                               errors="coerce").dropna()
            fb = float(fb.iloc[0]) if len(fb) else 0.0
            total += fb
            unavailable.append(f"{p.SourceID} ({p.CWPName}): DMRs unavailable, used {fb} MGD from ECHO summary")
            continue
        if not outfalls:
            continue
        means = {o: s.mean() for o, s in outfalls.items()}
        main = max(means, key=means.get)
        series = outfalls[main].reindex(months)
        coverage = series.notna().mean()
        total += series.fillna(series.mean())
        secondary += sum(v for o, v in means.items() if o != main)
        water, huc12 = receiving_water(p.SourceID)
        plant_cfs = float(series.median() * MGD_TO_CFS)
        implausible = plant_cfs > q_p25  # a plant upstream of the gauge cannot exceed its low flows most days
        plants.append({"npdes_id": p.SourceID, "name": p.CWPName, "type": p.CWPFacilityTypeIndicator,
                       "receiving_water": water, "discharge_huc12": huc12,
                       "implausible_upstream": bool(implausible),
                       "major": p.CWPMajorMinorStatusFlag, "mean_mgd": round(float(series.mean()), 3),
                       "dmr_month_coverage": round(float(coverage), 2)})
    q_mean, q_month = nwis_monthly_cfs(staid)
    eff_cfs = total * MGD_TO_CFS
    frac_month = (eff_cfs / q_month.reindex(months)).dropna()
    dry = q_month.reindex(months).dropna()
    dry_months = dry[dry <= dry.quantile(0.10)].index
    dry_pct = float(frac_month.reindex(dry_months).mean() * 100) if len(frac_month) else 0.0
    return {
        "STAID": staid,
        "attribution_check": "; ".join(x for x in [
            "effluent exceeds streamflow in dry months: check plant attribution" if dry_pct > 100 else "",
            "plant(s) larger than the gauge's 25th-percentile flow: "
            + ",".join(p["npdes_id"] for p in plants if p["implausible_upstream"])
            if any(p["implausible_upstream"] for p in plants) else ""] if x),
        "n_permits_dmr_checked": len(perms),
        "skipped_permits_flow_mgd": round(skipped_mgd, 3),
        "n_permits_with_flow_dmrs": len(plants),
        "effluent_mean_mgd": round(float(total.mean()), 2),
        "effluent_mean_cfs": round(float(eff_cfs.mean()), 1),
        "streamflow_mean_cfs": round(float(q_mean), 1),
        "effluent_pct_of_mean_flow": round(float(eff_cfs.mean() / q_mean * 100), 1),
        "median_monthly_pct": round(float(frac_month.median() * 100), 1),
        "dry_month_pct": round(float(frac_month.reindex(dry_months).mean() * 100), 1),
        "secondary_outfall_mgd": round(secondary, 2),
        "dmr_unavailable": "; ".join(unavailable),
        "excluded_misattributed": "; ".join(excluded),
        "added_missed": "; ".join(f"{k}: {v}" for k, v in MISSED.get(staid, {}).items()),
        "plants": plants,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("staids", nargs="+")
    ap.add_argument("--out", default=str(DOCS / "effluent_fraction.csv"))
    a = ap.parse_args()
    rows = [effluent_fraction(s) for s in a.staids]
    out = pd.DataFrame(rows).set_index("STAID")
    out.drop(columns="plants").to_csv(a.out)
    with open(str(a.out).replace(".csv", "_plants.json"), "w") as f:
        json.dump({r["STAID"]: r["plants"] for r in rows}, f, indent=1)
    print(out.drop(columns="plants").to_string())


if __name__ == "__main__":
    main()
