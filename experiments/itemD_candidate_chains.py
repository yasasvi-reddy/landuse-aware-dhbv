"""Model D scoping (read-only): could the item 11 candidates supply upstream-downstream chains?

    python experiments/itemD_candidate_chains.py     # writes docs/phase4/itemD/candidate_chains.csv / .json

Nesting comes from the Phase 1 screening table (NLDI upstream navigation, all 186 pool gauges; transitive lists of
upstream gauges), reduced to direct edges by transitive reduction. Candidate sets: the current 18; 18 + the 83 new
candidates (docs/phase1/item11_scoping.md); 18 + the 55-gauge core set minus effluent-screen rejects (>15%). Only
the 53 gauges in topology_hr_pool.csv have an NHDPlus HR trace; the rest would need HR verification (HU4 downloads).
"""
import json
from pathlib import Path

import networkx as nx
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "phase4" / "itemD"


def main():
    s = pd.read_csv(ROOT / "docs/phase1/screening_ranked.csv", dtype={"STAID": str})
    sel = pd.read_csv(ROOT / "docs/phase1/selected_catchments.csv", dtype={"STAID": str})
    rej = pd.read_csv(ROOT / "docs/phase1/rejected_candidates.csv", dtype={"STAID": str})
    eff = pd.read_csv(ROOT / "docs/phase1/item11_effluent_screen.csv", dtype={"STAID": str}).set_index("STAID")
    hr = set(pd.read_csv(ROOT / "docs/phase1/topology_hr_pool.csv", dtype={"STAID": str}).STAID)
    main18 = set(sel.loc[sel.main_comparison.astype(bool), "STAID"])
    ok = (s.overlap_completeness >= 0.95) & (s.area_ratio_nldi_gages.sub(1).abs() <= 0.10)
    new83 = set(s.loc[ok & ~s.STAID.isin(sel.STAID) & ~s.STAID.isin(rej.STAID), "STAID"])
    core = s[s.STAID.isin(new83) & (s.dev_change_1985_2023 >= 8.5) & (s.NPDES_MAJ_DENS <= 1.0)].STAID
    core_ok = {x for x in core if not (x in eff.index and eff.at[x, "effluent_pct_of_mean_flow"] > 15)}
    full = nx.DiGraph()
    for r in s.itertuples():
        for u in str(r.nested_upstream_candidates).split(";") if isinstance(r.nested_upstream_candidates, str) else []:
            full.add_edge(u.strip(), r.STAID)
    out, rows = {}, []
    for name, nodes in (("current_18", main18), ("18_plus_83_new", main18 | new83),
                        ("18_plus_core_effluent_ok", main18 | core_ok)):
        sub = nx.transitive_reduction(full.subgraph([n for n in nodes if n in full]).copy()) \
            if any(n in full for n in nodes) else nx.DiGraph()
        sub.add_nodes_from(n for n in nodes)
        comps = [c for c in nx.weakly_connected_components(sub) if len(c) > 1]
        chains = [nx.dag_longest_path(sub.subgraph(c)) for c in comps]
        recv = [n for n in sub if sub.in_degree(n) > 0]
        new_in_edges = sorted({n for e in sub.edges for n in e} - main18)
        out[name] = {"n_nodes": len(nodes), "n_direct_edges": sub.number_of_edges(), "n_receivers": len(recv),
                     "n_connected": sum(1 for n in sub if sub.degree(n) > 0), "n_clusters": len(comps),
                     "chains_3plus": [c for c in chains if len(c) >= 3],
                     "new_gauges_in_edges": new_in_edges,
                     "new_gauges_in_edges_with_hr_trace": sorted(set(new_in_edges) & hr)}
        for u, v in sub.edges:
            rows.append({"set": name, "upstream": u, "downstream": v, "upstream_is_new": u not in main18,
                         "downstream_is_new": v not in main18, "hr_traced": u in hr and v in hr})
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / "candidate_chains.csv", index=False)
    (OUT / "candidate_chains.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, {x: v[x] for x in ("n_nodes", "n_direct_edges", "n_receivers", "n_connected", "n_clusters")},
              "chains>=3:", v["chains_3plus"], "new in edges:", len(v["new_gauges_in_edges"]),
              "of which HR-traced:", len(v["new_gauges_in_edges_with_hr_trace"]))
    new_edges = pd.DataFrame(rows)
    print(new_edges[(new_edges.set == "18_plus_83_new") & (new_edges.upstream_is_new | new_edges.downstream_is_new)]
          .merge(s[["STAID", "STANAME", "STATE"]], left_on="downstream", right_on="STAID").to_string(index=False))


if __name__ == "__main__":
    main()
