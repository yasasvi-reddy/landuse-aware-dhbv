"""Model D feasibility, Phase 1b (read-only): snapping, downstream trace, nesting and travel time for the 18 catchments.

    python experiments/itemD_phase1b.py      # writes docs/phase4/itemD/phase1b_*.csv and phase1b_summary.json

Uses only data already on disk: the cached NHDPlus HR flow/VAA tables and flowlines near the gauges
(data/raw/_nhdplushr/<hu4>/, built in Phase 1 by preprocessing/acquisition/nhdplushr_topology.py; nothing is
downloaded), the basin outlines dataset-v2 was built from (data/raw/<staid>/basin.geojson), GAGES-II gauge
coordinates and measured daily streamflow (dataset-v2 /target, fit period only). No model output is read.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "preprocessing" / "acquisition"))
sys.path.insert(0, str(ROOT / "preprocessing"))
sys.path.insert(0, str(ROOT / "models"))
from blocks import load_blocks  # noqa: E402
from common import RAW, load_gagesii  # noqa: E402
from data import main_comparison_staids  # noqa: E402
from nhdplushr_topology import CombinedNetwork, HU4Network  # noqa: E402

OUT = ROOT / "docs" / "phase4" / "itemD"
VELOCITIES = (0.3, 0.6, 1.0)     # m/s, plausible range for these streams (no velocity table is cached)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    st = main_comparison_staids()
    g = load_gagesii()
    topo = pd.read_csv(ROOT / "docs" / "phase1" / "topology_hr_pool.csv", dtype={"STAID": str, "hu4": str}) \
        .set_index("STAID")
    hu4 = {s: topo.at[s, "hu4"] for s in st}
    nets = {h: HU4Network(h) for h in sorted(set(hu4.values()))}         # cached tables only
    snaps = {s: nets[hu4[s]].snap(g.at[s, "LNG_GAGE"], g.at[s, "LAT_GAGE"], g.at[s, "DRAIN_SQKM"]) for s in st}
    cn = CombinedNetwork(nets)
    snapped = {s: v["nhdplusid"] for s, v in snaps.items() if v}
    pl = cn.path_length

    # downstream trace: every other study gauge met on the main path, with river distance (PathLength difference)
    rows, edges = [], []
    for s in st:
        path = cn.downstream_path(snapped[s])
        pos = {nid: i for i, nid in enumerate(path)}
        down = []
        for o in st:
            if o == s:
                continue
            same = snapped[o] == snapped[s] and g.at[o, "DRAIN_SQKM"] > g.at[s, "DRAIN_SQKM"]
            if snapped[o] in pos or same:
                down.append((o, 0 if same else pos[snapped[o]],
                             float(pl.get(snapped[s], np.nan) - pl.get(snapped[o], np.nan))))
        down.sort(key=lambda x: x[1])
        direct = down[0] if down else None
        rows.append({"STAID": s, "hu4": hu4[s], **snaps[s], "trace_steps": len(path),
                     "downstream_study_gauges": " > ".join(o for o, _, _ in down),
                     "direct_downstream": direct[0] if direct else "", "river_km_to_direct": round(direct[2], 1)
                     if direct else np.nan})
        if direct:
            edges.append((s, direct[0], direct[2]))
    trace = pd.DataFrame(rows).set_index("STAID")
    trace.to_csv(OUT / "phase1b_trace.csv")

    # graph: clusters, chains, connected catchments
    G = nx.DiGraph()
    G.add_nodes_from(st)
    G.add_weighted_edges_from([(u, v, km) for u, v, km in edges], weight="km")
    comps = [sorted(c) for c in nx.weakly_connected_components(G) if len(c) > 1]
    chains = {}
    for c in comps:
        sub = G.subgraph(c)
        chains[" ".join(c)] = nx.dag_longest_path(sub)
    connected = sorted(n for n in st if G.degree(n) > 0)
    receivers = sorted(n for n in st if G.in_degree(n) > 0)

    # nesting / overlap from the outlines dataset-v2 was built on; incremental area for receivers
    geoms = {s: gpd.read_file(RAW / s / "basin.geojson").to_crs("EPSG:5070").geometry.iloc[0] for s in st}
    area = {s: geoms[s].area / 1e6 for s in st}
    ov = []
    for i, a in enumerate(st):
        for b in st[i + 1:]:
            inter = geoms[a].intersection(geoms[b]).area / 1e6
            if inter > 0.01:
                small, big = (a, b) if area[a] < area[b] else (b, a)
                ov.append({"smaller": small, "larger": big, "intersection_km2": round(inter, 2),
                           "share_of_smaller": round(inter / area[small], 4),
                           "relation": "nested" if inter / area[small] >= 0.95 else "partial overlap",
                           "is_traced_edge_path": nx.has_path(G, small, big)})
    ov = pd.DataFrame(ov)
    ov.to_csv(OUT / "phase1b_overlaps.csv", index=False)
    inc = []
    for r in receivers:
        ups = list(G.predecessors(r))
        nested_up = [u for u in ups if not ov.empty and ((ov.smaller == u) & (ov.larger == r) &
                                                         (ov.relation == "nested")).any()]
        inc.append({"receiver": r, "area_km2": round(area[r], 1), "direct_upstream": " ".join(ups),
                    "upstream_area_km2": round(sum(area[u] for u in ups), 1),
                    "incremental_area_km2": round(area[r] - sum(area[u] for u in nested_up), 1),
                    "incremental_share": round(1 - sum(area[u] for u in nested_up) / area[r], 3)})
    inc = pd.DataFrame(inc)
    inc.to_csv(OUT / "phase1b_incremental_areas.csv", index=False)

    # travel time: river distance at plausible velocities, and the lag of maximum cross-correlation of observed
    # daily flow (fit period, measured days) as an empirical check at daily resolution
    q = {s: load_blocks(s, ("target",))["target"].q_mm_measured.loc["1985-10-01":"1998-09-30"] for s in st}
    tt = []
    for u, v, km in edges:
        rec = {"upstream": u, "downstream": v, "river_km": round(km, 1),
               **{f"hours_at_{vel}ms": round(km * 1000 / vel / 3600, 1) for vel in VELOCITIES}}
        a, b = q[u].rank(), q[v].rank()
        cors = {lag: a.corr(b.shift(-lag)) for lag in range(0, 4)}
        rec.update({f"spearman_lag{k}d": round(c, 3) for k, c in cors.items()})
        rec["best_lag_days"] = max(cors, key=cors.get)
        tt.append(rec)
    tt = pd.DataFrame(tt)
    tt.to_csv(OUT / "phase1b_travel_time.csv", index=False)

    summary = {"n_catchments": len(st), "n_directed_edges": len(edges),
               "edges": [{"up": u, "down": v, "river_km": round(km, 1)} for u, v, km in edges],
               "clusters": comps, "longest_chain_per_cluster": chains,
               "chains_of_3_or_more": [c for c in chains.values() if len(c) >= 3],
               "n_connected": len(connected), "connected": connected, "n_receivers": len(receivers),
               "receivers": receivers, "max_snap_dist_m": float(trace.snap_dist_m.max()),
               "area_ratio_range": [float(trace.hr_area_ratio.min()), float(trace.hr_area_ratio.max())],
               "n_overlapping_pairs": int(len(ov)), "n_nested_pairs": int((ov.relation == "nested").sum())
               if not ov.empty else 0}
    (OUT / "phase1b_summary.json").write_text(json.dumps(summary, indent=1))
    pd.set_option("display.width", 220)
    print(trace[["hu4", "snap_dist_m", "hr_area_ratio", "downstream_study_gauges", "direct_downstream",
                 "river_km_to_direct"]].to_string())
    print(json.dumps(summary, indent=1))
    print(ov.to_string(index=False))
    print(inc.to_string(index=False))
    print(tt.to_string(index=False))


if __name__ == "__main__":
    main()
