"""Phase 1 selection: record the final catchments and why notable candidates were dropped.

Reads docs/phase1/screening_ranked.csv (screen_catchments.py) and docs/phase1/topology_hr_pool.csv
(nhdplushr_topology.py); writes selected_catchments.csv, rejected_candidates.csv, cluster_metrics.csv and
nested_pairs.csv in docs/phase1. The choices are made by hand from those tables; this file is the record of them.

Selection rules (expansion round 2026-11-13, effluent rule revised 2026-11-14):
  - overlap_completeness >= 0.95 (NWIS / Daymet / NLCD over 1985-2023)
  - drainage area: NLDI (NHDPlus V2) or NHDPlus HR basin area within 10% of GAGES-II DRAIN_SQKM
  - wastewater effluent as a share of mean streamflow, 2010-2023 (effluent_fraction.py, from plant DMRs):
    > 15% rejected (effluent is a first-order driver of flow); 10-15% accepted with the share disclosed;
    < 10% accepted. This replaced the earlier NPDES_MAJ_DENS <= 1.0 proxy, which counts dischargers, not volume.
  - connectivity from the NHDPlus HR trace; a cluster counts only with a >= 3-level chain (A -> B -> C)
"""
import pandas as pd

from cluster_metrics import cluster_metrics, load_topology
from common import DOCS, load_nwis

SELECTED = {
    # Charlotte, NC (Catawba basin): nested McAlpine pair + Long Creek on the same river network.
    "02146750": ("charlotte", "Contains 02146600 (nested). 27 pp developed gain 1985-2023, complete record, "
                              "no major NPDES dischargers in basin."),
    "02146600": ("charlotte", "Nested inside 02146750 (excluded from the main comparison). 21 pp developed gain, "
                              "complete record. CAVEAT: smaller, non-significant runoff-ratio decline after WY1998 "
                              "(0.34 -> 0.31, Pettitt p = 0.11); records rated 'good' (WDR 2002) but 'fair' (WDR 2005). "
                              "See docs/phase3/charlotte/."),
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
                            "(likely winter ice). CAVEAT: runoff-ratio step up after WY2001, possibly part effluent "
                            "growth; kept because it is in the urbanization direction (see catchment summary)."),
    # ---- Expansion round: clusters with a >= 3-level chain (HR-verified) ----
    # Upper Des Plaines, IL/WI: Russell -> Gurnee -> Des Plaines, plus Buffalo Cr -> Des Plaines.
    "05527800": ("des_plaines", "Chain head: Russell -> Gurnee -> Des Plaines. 12.3 pp developed gain, complete "
                                "record. Compromise: 12% estimated flows (winter ice)."),
    "05528000": ("des_plaines", "Chain middle. 13.5 pp developed gain, complete record. Effluent 9.1% of mean flow "
                                "(counts NSWRD Gurnee, whose outfall may be just below the gauge, so an upper bound)."),
    "05529000": ("des_plaines", "Chain outlet; also receives Buffalo Cr. 14.9 pp gain. Disclosed: effluent is "
                                "11.8% of mean flow (16% in the median month). 943 km2, so Daymet is a multi-point "
                                "mean."),
    "05528500": ("des_plaines", "Nested inside 05529000. Already 68% developed in 1985 (+9.5 pp). HR area ratio "
                                "0.87 but NLDI 1.02. Compromise: 12% estimated flows."),
    # Calumet chain rejected 2026-11-14 (effluent 20-27% of mean flow); Butterfield Cr has none, kept unconnected.
    "05536255": ("isolated_calumet", "Unconnected after the Calumet chain was rejected (its downstream gauges carry "
                                     "20-27% effluent). +15.6 pp, no effluent, complete record. NLDI 1.09 / HR 1.06."),
    # Root River, WI: connected pair (no chain, so it does not count as a cluster).
    "04087220": ("root_river", "Nested inside 04087240 (HR 39.8 km). +11.0 pp. Compromise: 19% estimated flows "
                               "(winter ice)."),
    "04087240": ("root_river", "Contains 04087220. +9.5 pp, complete record, no NPDES."),
    # ---- Expansion round: unconnected (isolated) additions: strong signal, clean data, no NPDES ----
    "05551200": ("fox_river", "Isolated (HR: no selected gauge up/downstream). Rank 6: +27.8 pp. 12.6% estimated."),
    "05551700": ("fox_river", "Isolated (HR). +23.8 pp, complete record. NLDI 1.04 (HR 0.79)."),
    "08061540": ("isolated_tx", "Isolated (NLDI; HU4 1203 not pulled for HR). Rank 3: +46.5 pp, complete record, "
                                "0.7% estimated. NLDI area ratio 1.096. EXCLUDED FROM THE MAIN COMPARISON "
                                "(2026-11-15): imported-water confound, see EXCLUDED_FROM_MAIN."),
    "05427948": ("isolated_wi", "Isolated (NLDI; HU4 0709 not pulled for HR). +24.4 pp, complete record, 47 km2."),
    # Added 2026-11-14: previously rejected on the NPDES-density proxy, passes the volumetric effluent rule.
    "05539000": ("isolated_hickory", "Isolated (HR: no selected gauge up/downstream). Rank 8: +27.7 pp, complete "
                                     "record. Disclosed: effluent 11.2% of mean flow (Joliet Eastside STP excluded: "
                                     "it discharges to the Des Plaines R). 12% estimated flows."),
    "05540060": ("isolated_kress", "Unconnected: it sits inside the rejected DuPage chain (its downstream gauges carry "
                                   "25-33% effluent). Effluent ~0% after attribution correction. +23.9 pp, NLDI 1.01. "
                                   "Compromises: 97.8% overlap with a 311-day gap; HR area ratio 0.77."),
}

# Selected catchments kept in the dataset but excluded from the primary A/B/C comparison, reported separately.
# Water-balance exclusion rule (2026-11-15): a catchment is excluded from the main comparison if, after any verifiable
# drainage-area correction, its training-period P - Q exceeds ~90% of PET, i.e. the streamflow target cannot be
# reconciled with the forcing (docs/phase3/pre_training_checks.md).
EXCLUDED_FROM_MAIN = {
    "05427948": "Water balance cannot close (decision 2026-11-15): after the USGS contributing-area correction "
                "(44.2 km2), training-period P - Q = 856 mm = 93% of PET (Fu omega 8.0); reaching omega = 4 would need "
                "~24 km2 effective area, half the published contributing area. The streamflow target is not "
                "reconcilable with the forcing. Reported as a separate case.",
    "02146750": "Unexplained step change in the gauge record (decision 2026-11-15, docs/phase3/charlotte/): annual "
                "runoff ratio 0.43 -> 0.32 after WY1998 (Pettitt p < 0.001) at flat precipitation, confined to the "
                "138 km2 incremental area below 02146600, uniform across flow quantiles, not shared by the nested or "
                "neighbouring gauges; records rated 'fair', with an unstable stage-discharge relation before 1999. "
                "Falls inside training during the fastest urbanization, so B/C could attribute a probable "
                "measurement artefact to land use. Reported as a separate case.",
    "08061540": "Imported-water confound (decision 2026-11-15): population growth drives both urbanization and "
                "imported-water inflow, so rising flow cannot be attributed to land-use change. Effluent 12.2% of "
                "mean flow (measured, 2010-2023 DMRs) + lawn-irrigation return flow ~1-11% (estimated bracket) = "
                "~13-23% combined. Same standard as DuPage and Calumet. Reported as a separate case.",
}

REJECTED = {
    "02266300": "Reedy Creek FL nested set (with 02266480, 02266205, 02266496): NLDI vs GAGES-II area mismatch "
                "(ratios 0.78-1.40), lake/wetland-dominated flat terrain HBV handles poorly, and 02266496 has "
                "an 81% overlap record.",
    "05540500": "DuPage River at Shorewood: wastewater effluent is 27.4% of mean flow (2010-2023 DMRs, 17 plants; "
                "32% in the median month, 76% in the driest 10% of months). A first-order driver of flow.",
    "05540095": "W Br DuPage nr Warrenville: effluent 33.3% of mean flow.",
    "05540130": "W Br DuPage nr Naperville: effluent 25.5% of mean flow; also 90% overlap.",
    "05536000": "North Branch Chicago River IL nested set: ~82% developed in 1985 (little room for change), "
                "05535000 area mismatch (1.80), 05536105 69% overlap record.",
    "01451500": "Little Lehigh Creek PA nested pair: carbonate karst baseflow, and the two basins are nearly "
                "identical (212 vs 254 km2), so the pair adds little.",
    "02335870": "Sope Creek GA (Atlanta network partner): 84% developed in 1985, only 9 pp change.",
    # ---- Expansion round ----
    "05535070": "North Branch Chicago chain (rejected on the NPDES proxy, not re-run volumetrically): Highland Park "
                "NPDES 1.94, Albany Ave has 69% "
                "overlap, Lake Forest fails both area checks (NLDI 1.80, HR 1.63). The remaining Deerfield -> Niles "
                "pair has little change (~82% developed by 1985).",
    "05536275": "Thorn Cr at Thornton: effluent 20.3% of mean flow (Thorn Creek Basin SD STP, University Park, "
                "quarry dewatering).",
    "05536290": "Little Calumet R at South Holland: effluent 21.3% of mean flow.",
    "05536195": "Little Calumet R at Munster: effluent 26.6% of mean flow (Schererville, Dyer).",
    "05536215": "Thorn Cr at Glenwood: effluent 42.8% of mean flow (Thorn Creek Basin SD STP).",
    "05536235": "Deer Cr nr Chicago Heights: effluent 11.9% (passes), but unconnected inside the rejected Calumet "
                "chain, modest change (+9.9 pp) and 15% estimated flows. Not added.",
    "05527950": "Mill Cr at Old Mill Creek: 88% overlap (1734-day gap); also fails both area checks.",
    "04087030": "Menomonee River pair: 17-21% estimated flows and modest change (7-11 pp); Root River pair preferred.",
    "08181480": "Leon Cr TX (rank 7): crosses the Edwards Aquifer recharge zone (losing stream), poorly suited to HBV.",
    "06893300": "Indian Cr KS (rank 15): effluent 34.5% of mean flow (Douglas L. Smith Middle Basin WWTP).",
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
    clusters = {k: v[0] for k, v in SELECTED.items()}
    main = [s_ for s_ in sel.index if s_ not in EXCLUDED_FROM_MAIN]
    # Connectivity counts and nested pairs for the MAIN comparison set (what models train on); full-set versions too.
    metrics, nested, _ = cluster_metrics(main, clusters, topo)
    metrics_all, nested_all, graph = cluster_metrics(list(sel.index), clusters, topo)
    metrics_all.to_csv(DOCS / "cluster_metrics_all_selected.csv")
    nested_all.to_csv(DOCS / "nested_pairs_all_selected.csv", index=False)
    chosen = set(sel.index)
    import networkx as nx
    sel["nested_upstream_selected"] = [";".join(sorted(nx.ancestors(graph, s))) for s in sel.index]
    sel["nested_downstream_selected"] = [";".join(sorted(nx.descendants(graph, s))) for s in sel.index]
    sel["shared_network_selected"] = sel.shared_network_candidates.fillna("").apply(
        lambda v: ";".join(x for x in v.split(";") if x in chosen))
    sel["hr_downstream_selected"] = [next(iter(graph.successors(s)), "") for s in sel.index]
    for c in ("hr_area_ratio", "snap_dist_m", "hu4"):
        sel[c] = topo[c].reindex(sel.index)
    # Data-quality disclosures: effluent share (effluent_fraction.py) and measured-only NWIS completeness.
    eff = pd.read_csv(DOCS / "effluent_fraction.csv", dtype={"STAID": str}).set_index("STAID")
    for c in ("effluent_pct_of_mean_flow", "median_monthly_pct", "dry_month_pct"):
        sel[f"effluent_{c}" if not c.startswith("effluent") else c] = eff[c].reindex(sel.index)
    full = pd.date_range("1985-01-01", "2023-12-31")
    comp = {s_: load_nwis(s_).loc["1985":"2023"] for s_ in sel.index}
    sel["nwis_completeness_any_1985_2023"] = [full.isin(d.index[d.q_cfs.notna()]).mean() for d in comp.values()]
    sel["nwis_completeness_measured_1985_2023"] = [full.isin(d.index[d.q_cfs_measured.notna()]).mean()
                                                   for d in comp.values()]
    sel["main_comparison"] = ~sel.index.isin(list(EXCLUDED_FROM_MAIN))
    sel["exclusion_reason"] = [EXCLUDED_FROM_MAIN.get(s_, "") for s_ in sel.index]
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
