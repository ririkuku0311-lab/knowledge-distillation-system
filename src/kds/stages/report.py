"""Stage S6 - Statistics & network analysis.

Uses networkx when available, otherwise falls back to a dependency-free
adjacency implementation covering degree, components and shortest paths.
"""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from typing import Any, Dict, List

from ..models import KnowledgeBase

try:
    import networkx as nx  # type: ignore
    HAS_NX = True
except ImportError:  # pragma: no cover
    HAS_NX = False


def analyse(kb: KnowledgeBase) -> Dict[str, Any]:
    ids = [e.id for e in kb.entities]
    idx = {eid: i for i, eid in enumerate(ids)}
    edge_list = [(idx[r.head], idx[r.tail]) for r in kb.relations
                 if r.head in idx and r.tail in idx]

    out: Dict[str, Any] = {
        "counts": {
            "sources": len(kb.sources),
            "entities": len(kb.entities),
            "relations": len(kb.relations),
            "entity_types": dict(Counter(e.type for e in kb.entities)),
            "relation_types": dict(Counter(r.rel for r in kb.relations)),
            "periods": dict(Counter(e.period for e in kb.entities if e.period)),
        },
        "engine": "networkx" if HAS_NX else "builtin",
    }

    if HAS_NX:
        g = nx.DiGraph()
        g.add_nodes_from(range(len(ids)))
        g.add_edges_from(edge_list)
        ug = g.to_undirected()
        comps = sorted((len(c) for c in nx.connected_components(ug)), reverse=True)
        deg = dict(g.degree())
        betw = nx.betweenness_centrality(g)
        top = sorted(deg, key=lambda n: -deg[n])[:12]
        out["network"] = {
            "components": len(comps),
            "largest_component": comps[0] if comps else 0,
            "coverage": round(comps[0] / len(ids), 4) if ids else 0,
            "avg_degree": round(sum(deg.values()) / len(ids), 3) if ids else 0,
            "density": round(nx.density(g), 5),
            "diameter": nx.diameter(ug) if comps and comps[0] == len(ids) else None,
            "avg_clustering": round(nx.average_clustering(ug), 4),
        }
        out["top_degree"] = [
            {"id": ids[n], "label": kb.entities[n].label, "degree": deg[n],
             "betweenness": round(betw[n], 4)} for n in top
        ]
        try:
            comm = nx.community.greedy_modularity_communities(ug)
            out["communities"] = [
                {"size": len(c), "sample": [ids[n] for n in list(c)[:5]]}
                for c in sorted(comm, key=len, reverse=True)[:8]
            ]
        except Exception:
            out["communities"] = []
    else:
        adj: Dict[int, set] = defaultdict(set)
        for a, b in edge_list:
            adj[a].add(b); adj[b].add(a)
        seen: set = set(); comps: List[int] = []
        for n in range(len(ids)):
            if n in seen:
                continue
            q = deque([n]); seen.add(n); size = 0
            while q:
                u = q.popleft(); size += 1
                for v in adj[u]:
                    if v not in seen:
                        seen.add(v); q.append(v)
            comps.append(size)
        comps.sort(reverse=True)
        deg = {n: len(adj[n]) for n in range(len(ids))}
        out["network"] = {
            "components": len(comps),
            "largest_component": comps[0] if comps else 0,
            "coverage": round(comps[0] / len(ids), 4) if ids else 0,
            "avg_degree": round(sum(deg.values()) / len(ids), 3) if ids else 0,
        }
        top = sorted(deg, key=lambda n: -deg[n])[:12]
        out["top_degree"] = [
            {"id": ids[n], "label": kb.entities[n].label, "degree": deg[n]}
            for n in top
        ]

    # Cross-period propagation matrix from relations.
    per = {e.id: e.period for e in kb.entities}
    matrix: Counter = Counter()
    for r in kb.relations:
        a, b = per.get(r.head, ""), per.get(r.tail, "")
        if a and b:
            matrix[(a, b)] += 1
    out["period_matrix"] = [
        {"from": a, "to": b, "count": n}
        for (a, b), n in sorted(matrix.items(), key=lambda x: -x[1])[:20]
    ]
    return out
