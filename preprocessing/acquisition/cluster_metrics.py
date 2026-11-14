"""Cluster connectivity metrics from the NHDPlus HR trace, restricted to a set of selected gauges.

Directed edges come from hr_all_downstream_gauges (topology_hr_pool.csv): for each selected gauge, its edge goes to
the first *selected* gauge downstream, so dropping an intermediate gauge reconnects its neighbours correctly.

Per cluster:
  1. n_catchments
  2. n_directed_edges              (upstream -> nearest selected downstream gauge)
  3. has_multilevel_chain          (longest directed path has >= 3 gauges, A->B->C); only these count as clusters
  4. n_connected                   (catchments with at least one directed edge)
  5. nested_pairs                  (every upstream/downstream pair, incl. transitive: the downstream basin contains
                                    the upstream one, so use incremental area and keep the pair in one data split)
"""
import networkx as nx
import pandas as pd

from common import DOCS


def directed_edges(selected, topo):
    edges = []
    for s in selected:
        downs = str(topo.at[s, "hr_all_downstream_gauges"]) if s in topo.index else ""
        chain = [d for d in downs.split(";") if d in selected]
        if chain:
            edges.append((s, chain[0]))
    return edges


def cluster_metrics(selected, clusters, topo):
    """selected: list of STAIDs; clusters: {STAID: cluster name}; topo: HR trace table indexed by STAID."""
    g = nx.DiGraph()
    g.add_nodes_from(selected)
    g.add_edges_from(directed_edges(set(selected), topo))
    rows, nested = [], []
    for name in dict.fromkeys(clusters[s] for s in selected):
        members = [s for s in selected if clusters[s] == name]
        sub = g.subgraph(members)
        longest = nx.dag_longest_path(sub) if sub.number_of_edges() else members[:1]
        pairs = [(u, d) for u in members for d in nx.descendants(g, u) if d in members]
        nested += [{"cluster": name, "upstream": u, "downstream": d} for u, d in pairs]
        rows.append({
            "cluster": name,
            "n_catchments": len(members),
            "n_directed_edges": sub.number_of_edges(),
            "has_multilevel_chain": len(longest) >= 3,
            "longest_chain": " -> ".join(longest),
            "n_connected": sum(1 for s in members if sub.degree(s) > 0),
            "n_nested_pairs": len(pairs),
            "edges": "; ".join(f"{u}->{d}" for u, d in sub.edges()),
        })
    return pd.DataFrame(rows).set_index("cluster"), pd.DataFrame(nested), g


def load_topology():
    return pd.read_csv(DOCS / "topology_hr_pool.csv", dtype={"STAID": str, "hr_downstream_gauge": str,
                                                           "hr_all_downstream_gauges": str}).set_index("STAID")
