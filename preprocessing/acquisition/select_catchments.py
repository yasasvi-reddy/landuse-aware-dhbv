"""Phase 1 selection: record the final catchments and why notable candidates were dropped.

Reads docs/phase1/screening_ranked.csv (from screen_catchments.py) and writes
docs/phase1/selected_catchments.csv and docs/phase1/rejected_candidates.csv.
The choices are made by hand from the screening table; this file is the record of them.
"""
import pandas as pd

from common import DOCS

SELECTED = {
    # Charlotte, NC (Catawba basin): nested McAlpine pair + Long Creek on the same river network.
    "02146750": ("charlotte", "Contains 02146600 (nested). 27 pp developed gain 1985-2023, complete record, "
                              "no major NPDES dischargers in basin."),
    "02146600": ("charlotte", "Nested inside 02146750. 21 pp developed gain, complete record."),
    "02142900": ("charlotte", "Shared Catawba network with the McAlpine pair. Largest developed gain in the cluster "
                              "(44 pp). Compromise: one 30-day gap in NWIS record."),
    # Atlanta, GA (Chattahoochee): two tributaries joining the Chattahoochee, strongest change in the whole pool.
    "02334885": ("atlanta", "Rank 1 overall: 51 pp developed gain, complete record. Compromise: a major NPDES "
                            "discharger in basin (density 0.82 per 100 km2)."),
    "02337000": ("atlanta", "Shared Chattahoochee network with 02334885. 25 pp developed gain, complete record, "
                            "no major NPDES."),
    # Indianapolis south suburbs, IN (Sugar Creek): three-gauge nested set, adds a snow-affected regime.
    "03362500": ("indiana", "Contains 03361850 and 03362000 (nested). 8.5 pp developed gain, complete record. "
                            "Compromise: largest basin selected (1222 km2), weakest land-use signal of the set."),
    "03361850": ("indiana", "Nested inside 03362500. 17 pp developed gain, complete record."),
    "03362000": ("indiana", "Nested inside 03362500. 14 pp developed gain. Compromise: 12% of daily flows estimated "
                            "(likely winter ice)."),
}

REJECTED = {
    "02266300": "Reedy Creek FL nested set (with 02266480, 02266205, 02266496): NLDI vs GAGES-II area mismatch "
                "(ratios 0.78-1.40), lake/wetland-dominated flat terrain HBV handles poorly, and 02266496 has "
                "an 81% overlap record.",
    "05540500": "DuPage River IL nested set (with 05540095, 05540060): high density of major wastewater dischargers "
                "(NPDES 2.0-3.0 per 100 km2). Effluent grows with population and would be confounded with "
                "land-use effects on flow.",
    "05529000": "Des Plaines River IL nested set: smaller land-use change (12-15 pp), effluent present, and "
                "05527950 has a 1734-day gap.",
    "05536290": "Little Calumet / Thorn Creek IL nested set: already 37-66% developed by 1985, moderate change "
                "(4-16 pp), effluent present.",
    "05536000": "North Branch Chicago River IL nested set: ~82% developed in 1985 (little room for change), "
                "05535000 area mismatch (1.80), 05536105 69% overlap record.",
    "08061540": "Rowlett Creek TX (46.5 pp gain): its only network partners fail data checks (Walnut Ck area "
                "ratio 1.13; White Rock Ck 90% overlap with a 731-day gap; Village Ck 88%). It would have been "
                "an unconnected singleton from a fourth region.",
    "01451500": "Little Lehigh Creek PA nested pair: carbonate karst baseflow, and the two basins are nearly "
                "identical (212 vs 254 km2), so the pair adds little.",
    "02335870": "Sope Creek GA (Atlanta network partner): 84% developed in 1985, only 9 pp change.",
    "05551200": "Ferson Creek IL (rank 6) and other Chicago-area singletons: only connected through a large, loose "
                "Illinois River network group dominated by effluent-affected basins. Not selected to avoid a "
                "fourth cluster.",
}


def main():
    r = pd.read_csv(DOCS / "screening_ranked.csv", dtype={"STAID": str}).set_index("STAID")
    cols = ["rank", "STANAME", "STATE", "DRAIN_SQKM", "nldi_area_km2", "area_ratio_nldi_gages", "LAT_GAGE",
            "LNG_GAGE", "nwis_first", "nwis_last", "nwis_completeness", "nwis_longest_gap_days",
            "nwis_pct_estimated", "daymet_completeness", "nlcd_valid_frac", "overlap_completeness",
            "dev_pct_1985", "dev_pct_2023", "dev_change_1985_2023", "NPDES_MAJ_DENS", "HYDRO_DISTURB_INDX",
            "nested_upstream_candidates", "nested_downstream_candidates", "shared_network_candidates",
            "nested_group", "network_group"]
    sel = r.loc[list(SELECTED), cols].copy()
    sel.insert(0, "cluster", [SELECTED[s][0] for s in sel.index])
    sel["selection_note"] = [SELECTED[s][1] for s in sel.index]
    # Connectivity restricted to the selected set (the screening columns refer to the whole candidate pool).
    chosen = set(sel.index)
    for c in ("nested_upstream_candidates", "nested_downstream_candidates", "shared_network_candidates"):
        sel[f"{c.replace('candidates', 'selected')}"] = sel[c].fillna("").apply(
            lambda v: ";".join(x for x in v.split(";") if x in chosen))
    sel.to_csv(DOCS / "selected_catchments.csv", float_format="%.4g")

    rej = r.loc[list(REJECTED), ["rank", "STANAME", "STATE", "overlap_completeness", "dev_change_1985_2023"]].copy()
    rej["rejection_reason"] = [REJECTED[s] for s in rej.index]
    rej.to_csv(DOCS / "rejected_candidates.csv", float_format="%.4g")
    print(sel[["cluster", "STANAME", "DRAIN_SQKM", "overlap_completeness", "dev_change_1985_2023",
               "nested_upstream_selected", "nested_downstream_selected", "shared_network_selected"]].to_string())


if __name__ == "__main__":
    main()
