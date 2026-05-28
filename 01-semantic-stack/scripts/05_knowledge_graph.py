"""
[LAYER 5]: Knowledge Graph
────────────────────────
Run: python scripts/05_knowledge_graph.py
Requires: pip install networkx
"""
import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import networkx as nx

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_graph.json")
DIVIDER = "─" * 60


def section(title):
    print(f"\n{DIVIDER}\n  {title}\n{DIVIDER}")


def load_graph() -> nx.DiGraph:
    with open(DATA) as f:
        data = json.load(f)
    G = nx.DiGraph()
    for n in data["nodes"]:
        G.add_node(n["id"], **n)
    for e in data["edges"]:
        G.add_edge(e["source"], e["target"], relation=e["relation"], label=e["label"])
    return G


def node_info(G: nx.DiGraph, node_id: str) -> str:
    d = G.nodes[node_id]
    return f"{d.get('type','?')}({d.get('label', node_id)})"


def multi_hop_query(G: nx.DiGraph, start: str, hops: list[str]) -> list[str]:
    current = [start]
    for hop_rel in hops:
        next_nodes = []
        for node in current:
            for _, dst, attrs in G.out_edges(node, data=True):
                if attrs.get("relation") == hop_rel:
                    next_nodes.append(dst)
            for src, _, attrs in G.in_edges(node, data=True):
                if attrs.get("relation") == hop_rel:
                    next_nodes.append(src)
        current = list(set(next_nodes))
    return current


def customers_with_open_tickets(G: nx.DiGraph) -> list[str]:
    results = []
    for node in G.nodes:
        if G.nodes[node].get("type") != "Customer":
            continue
        for _, ticket, _ in G.out_edges(node, data=True):
            if G.nodes[ticket].get("type") == "SupportTicket":
                if G.nodes[ticket].get("properties", {}).get("status") == "OPEN":
                    results.append(node)
                    break
    return results


def customers_with_expiring_warranties(G: nx.DiGraph, year: int = 2027) -> list[str]:
    results = []
    for node in G.nodes:
        if G.nodes[node].get("type") != "Customer":
            continue
        for warranty, _, _ in G.in_edges(node, data=True):
            if G.nodes[warranty].get("type") == "Warranty":
                end = G.nodes[warranty].get("properties", {}).get("end_date", "")
                if end.startswith(str(year)):
                    results.append(node)
                    break
    return results


def main():
    print("\n[web]  LAYER 5: KNOWLEDGE GRAPH")
    print("Knowledge Graph = the ontology brought to life with real data.")
    print("Nodes = specific instances. Edges = real relationships. Properties = live values.")

    G = load_graph()

    section("GRAPH STATISTICS")
    print(f"  Nodes : {G.number_of_nodes()}")
    print(f"  Edges : {G.number_of_edges()}")
    node_types = {}
    for _, d in G.nodes(data=True):
        t = d.get("type", "Unknown")
        node_types[t] = node_types.get(t, 0) + 1
    for ntype, count in sorted(node_types.items()):
        print(f"    {ntype:<20} : {count}")

    section("SPECIFIC INSTANCE LOOKUP — Sanjeev's MacBook order")
    path_nodes = ["C-12345", "O-99887", "P-MBA13M5", "W-C02XYZ"]
    print("\n  Real knowledge graph path:")
    for i, nid in enumerate(path_nodes):
        d = G.nodes[nid]
        prefix = "  " + ("  " * i)
        rel = ""
        if i < len(path_nodes) - 1:
            edge_data = G.get_edge_data(nid, path_nodes[i + 1], default={})
            rel = f" --[{edge_data.get('label', '?')}]-->"
        print(f"{prefix}[{d.get('type')}] {d.get('label')}{rel}")
        for k, v in list(d.get("properties", {}).items())[:3]:
            print(f"{prefix}  {k}: {v}")

    section("MULTI-HOP QUERY 1 — customers with open support tickets")
    results = customers_with_open_tickets(G)
    print(f"\n  Found {len(results)} customer(s):")
    for r in results:
        label = G.nodes[r].get("label", r)
        props = G.nodes[r].get("properties", {})
        print(f"    • {label} (tier: {props.get('tier','?')}, email: {props.get('email','?')})")

    section("MULTI-HOP QUERY 2 — customers with warranties expiring in 2027")
    results2 = customers_with_expiring_warranties(G, year=2027)
    print(f"\n  Found {len(results2)} customer(s):")
    for r in results2:
        label = G.nodes[r].get("label", r)
        print(f"    • {label}")

    section("SHORTEST PATH BETWEEN TWO NODES")
    pairs = [("C-12345", "W-C02XYZ"), ("C-12345", "C-11111"), ("C-22222", "R-5001")]
    for src, dst in pairs:
        try:
            path = nx.shortest_path(G.to_undirected(), src, dst)
            path_labels = [G.nodes[n].get("label", n) for n in path]
            print(f"\n  {G.nodes[src].get('label',src)} → {G.nodes[dst].get('label',dst)}:")
            print(f"    {' → '.join(path_labels)} ({len(path)-1} hops)")
        except nx.NetworkXNoPath:
            print(f"\n  No path between {src} and {dst}")

    section("KNOWLEDGE GRAPH vs RELATIONAL DATABASE")
    print("""
  SQL multi-hop query to find warranty for a customer's order:
    SELECT w.*
    FROM customers c
    JOIN orders o       ON c.id = o.customer_id
    JOIN order_items oi ON o.id = oi.order_id
    JOIN products p     ON oi.product_id = p.id
    JOIN warranties w   ON p.serial = w.serial
    WHERE c.id = 'C-12345'
    AND o.id = '99887';

  Knowledge graph query (Cypher):
    MATCH (c:Customer {id:'C-12345'})
          -[:PLACED]->(o:Order {id:'99887'})
          -[:CONTAINS]->(p:Product)
          -[:COVERED_BY]->(w:Warranty)
    RETURN w

  Graph traversal is native — relationships are first-class citizens.
  Adding a new relationship type needs no schema migration.
    """)

    section("KEY INSIGHT")
    print("  Ontology ([LAYER 4]) = schema / blueprint")
    print("  Knowledge Graph   = the blueprint filled with real, live data")
    print("  Multi-hop queries run natively — no JOIN explosion with depth.")
    print(f"\n{DIVIDER}\n  Next: python scripts/06_context.py\n{DIVIDER}\n")


if __name__ == "__main__":
    main()
