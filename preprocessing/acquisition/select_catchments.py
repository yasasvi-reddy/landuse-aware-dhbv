"""Phase 1 selection: record the final catchments and why notable candidates were dropped.

Reads docs/phase1/screening_ranked.csv (screen_catchments.py) and docs/phase1/topology_hr_pool.csv
(nhdplushr_topology.py); writes selected_catchments.csv, rejected_candidates.csv, cluster_metrics.csv and
nested_pairs.csv in docs/phase1. The choices are made by hand from those tables; this file is the record of them.

Selection rules applied to every addition in the expansion round (2026-11-13):
  - overlap_completeness >= 0.95 (NWIS / Daymet / NLCD over 1985-2023)
  - drainage area: NLDI (NHDPlus V2) or NHDPlus HR basin area within 10% of GAGES-II DRAIN_SQKM
  - NPDES_MAJ_DENS <= 1.0 major dischargers per 100 km2 (wastewater effluent grows with population and would be
    confounded with land-use change; 1.0 sits just above Suwanee Creek's 0.82, accepted in the first round)
  - connectivity from the NHDPlus HR trace; a cluster counts only with a >= 3-level chain (A -> B -> C)
"""
import pandas as pd

from cluster_metrics import cluster_metrics, load_topology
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
    # ---- Expansion round: clusters with a >= 3-level chain (HR-verified) ----
    # Upper Des Plaines, IL/WI: Russell -> Gurnee -> Des Plaines, plus Buffalo Cr -> Des Plaines.
    "05527800": ("des_plaines", "Chain head: Russell -> Gurnee -> Des Plaines. 12.3 pp developed gain, complete "
                                "record. Compromise: 12% estimated flows (winter ice)."),
    "05528000": ("des_plaines", "Chain middle. 13.5 pp developed gain, complete record, NPDES 0.66."),
    "05529000": ("des_plaines", "Chain outlet; also receives Buffalo Cr. 14.9 pp gain, NPDES 0.85. 943 km2, so "
                                "Daymet is a multi-point mean."),
    "05528500": ("des_plaines", "Nested inside 05529000. Already 68% developed in 1985 (+9.5 pp). HR area ratio "
                                "0.87 but NLDI 1.02. Compromise: 12% estimated flows."),
    # Calumet, IL/IN: Butterfield Cr -> Thorn Cr at Thornton -> Little Calumet at South Holland, plus Munster.
    "05536255": ("calumet", "Chain head: Butterfield -> Thornton -> South Holland. +15.6 pp, no NPDES. NLDI 1.09 / "
                            "HR 1.06."),
    "05536275": ("calumet", "Chain middle. +10.1 pp, NPDES 0.75. Its basin also contains Thorn Cr at Glenwood and "
                            "Deer Cr, which are not selected (effluent)."),
    "05536290": ("calumet", "Chain outlet. +8.5 pp, NPDES 0.72. HR area ratio 0.87 but NLDI 0.96. 558 km2, so "
                            "Daymet is a multi-point mean."),
    "05536195": ("calumet", "Nested inside 05536290. +7.2 pp. HR area ratio 0.75 but NLDI 0.97. Compromise: 16% "
                            "estimated flows."),
    # Root River, WI: connected pair (no chain, so it does not count as a cluster).
    "04087220": ("root_river", "Nested inside 04087240 (HR 39.8 km). +11.0 pp. Compromise: 19% estimated flows "
                               "(winter ice)."),
    "04087240": ("root_river", "Contains 04087220. +9.5 pp, complete record, no NPDES."),
    # ---- Expansion round: unconnected (isolated) additions: strong signal, clean data, no NPDES ----
    "05551200": ("fox_river", "Isolated (HR: no selected gauge up/downstream). Rank 6: +27.8 pp. 12.6% estimated."),
    "05551700": ("fox_river", "Isolated (HR). +23.8 pp, complete record. NLDI 1.04 (HR 0.79)."),
    "08061540": ("isolated_tx", "Isolated (NLDI; HU4 1203 not pulled for HR). Rank 3: +46.5 pp, complete record, "
                                "0.7% estimated. NLDI area ratio 1.096."),
    "05427948": ("isolated_wi", "Isolated (NLDI; HU4 0709 not pulled for HR). +24.4 pp, complete record, 47 km2."),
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
    # ---- Expansion round ----
    "05540060": "DuPage chain (Kress Cr -> W Br Warrenville -> W Br Naperville -> Shorewood): all but Kress Cr exceed "
                "the effluent cap (NPDES 2.0-2.95). Kress Cr alone would be an isolated basin nested in rejected ones.",
    "05535070": "North Branch Chicago chain: Highland Park exceeds the effluent cap (1.94), Albany Ave has 69% "
                "overlap, Lake Forest fails both area checks (NLDI 1.80, HR 1.63). The remaining Deerfield -> Niles "
                "pair has little change (~82% developed by 1985).",
    "05536215": "Thorn Cr at Glenwood: NPDES 1.54 exceeds the effluent cap (would otherwise extend the Calumet cluster).",
    "05536235": "Deer Cr nr Chicago Heights: NPDES 1.68 exceeds the effluent cap.",
    "05527950": "Mill Cr at Old Mill Creek: 88% overlap (1734-day gap); also fails both area checks.",
    "04087030": "Menomonee River pair: 17-21% estimated flows and modest change (7-11 pp); Root River pair preferred.",
    "08181480": "Leon Cr TX (rank 7): crosses the Edwards Aquifer recharge zone (losing stream), poorly suited to HBV.",
    "05539000": "Hickory Cr IL (rank 8): NPDES 1.43 exceeds the effluent cap.",
    "06893300": "Indian Cr KS (rank 15): NPDES 1.46 exceeds the effluent cap.",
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
    # Connectivity restricted to the selected set, from the NHDPlus HR trace (nested) and NLDI (shared network).
    topo = load_topology()
    metrics, nested, graph = cluster_metrics(list(sel.index), {k: v[0] for k, v in SELECTED.items()}, topo)
    chosen = set(sel.index)
    import networkx as nx
    sel["nested_upstream_selected"] = [";".join(sorted(nx.ancestors(graph, s))) for s in sel.index]
    sel["nested_downstream_selected"] = [";".join(sorted(nx.descendants(graph, s))) for s in sel.index]
    sel["shared_network_selected"] = sel.shared_network_candidates.fillna("").apply(
        lambda v: ";".join(x for x in v.split(";") if x in chosen))
    sel["hr_downstream_selected"] = [next(iter(graph.successors(s)), "") for s in sel.index]
    for c in ("hr_area_ratio", "snap_dist_m", "hu4"):
        sel[c] = topo[c].reindex(sel.index)
    sel.to_csv(DOCS / "selected_catchments.csv", float_format="%.4g")
    metrics.to_csv(DOCS / "cluster_metrics.csv")
    nested.to_csv(DOCS / "nested_pairs.csv", index=False)
    print(metrics.to_string())

    rej = r.loc[list(REJECTED), ["rank", "STANAME", "STATE", "overlap_completeness", "dev_change_1985_2023"]].copy()
    rej["rejection_reason"] = [REJECTED[s] for s in rej.index]
    rej.to_csv(DOCS / "rejected_candidates.csv", float_format="%.4g")
    print(sel[["cluster", "STANAME", "DRAIN_SQKM", "overlap_completeness", "dev_change_1985_2023",
               "hr_downstream_selected", "shared_network_selected"]].to_string())


if __name__ == "__main__":
    main()
