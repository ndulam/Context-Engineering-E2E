"""
[MODULE 1]: Descriptive vs Applied Knowledge Graph
───────────────────────────────────────────────────
Run:  python scripts/01_descriptive_vs_applied.py
      (from 02-applied-knowledge-graph/ directory)

Demonstrates the fundamental difference between a Descriptive KG
(static domain facts) and an Applied KG (domain + operational layer).
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.graph_utils import (
    build_nx_graph,
    get_cross_layer_edges,
    get_nodes_by_type,
)
from shared.styles import DOMAIN_TYPES, OPERATIONAL_TYPES

DIVIDER = "─" * 64


def section(title: str):
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def main():
    print("\n[MODULE 1] DESCRIPTIVE vs APPLIED KNOWLEDGE GRAPH")
    print("A Descriptive KG stores domain facts — what exists in the world.")
    print("An Applied KG adds an operational layer — what the agent IS DOING.")

    # ── Build both views ──────────────────────────────────────────────────────
    G_domain = build_nx_graph(include_operational=False)
    G_full   = build_nx_graph(include_operational=True)

    section("GRAPH COMPARISON — domain-only vs full AKG")
    print(f"\n  {'Metric':<32} {'Descriptive KG':>16} {'Applied KG':>12}")
    print(f"  {'─'*32} {'─'*16} {'─'*12}")
    print(f"  {'Total nodes':<32} {G_domain.number_of_nodes():>16} {G_full.number_of_nodes():>12}")
    print(f"  {'Total edges':<32} {G_domain.number_of_edges():>16} {G_full.number_of_edges():>12}")

    # Count by type
    dom_types: dict[str, int] = {}
    for _, d in G_domain.nodes(data=True):
        t = d.get("type", "?")
        dom_types[t] = dom_types.get(t, 0) + 1
    full_types: dict[str, int] = {}
    for _, d in G_full.nodes(data=True):
        t = d.get("type", "?")
        full_types[t] = full_types.get(t, 0) + 1

    print()
    all_types = sorted(set(dom_types) | set(full_types))
    for t in all_types:
        d_count = dom_types.get(t, 0)
        f_count = full_types.get(t, 0)
        new_str = "  ← NEW (operational)" if d_count == 0 else ""
        print(f"  {t:<32} {d_count:>16} {f_count:>12}{new_str}")

    section("DOMAIN LAYER — node types and examples")
    print(f"\n  {len(DOMAIN_TYPES)} domain node types: {', '.join(DOMAIN_TYPES)}")
    print("\n  Sample nodes (Sanjeev Mohan's journey):")
    sample_ids = ["C-12345", "O-99887", "P-MBA13M5", "W-C02XYZ", "ST-4421", "KB-1001"]
    for nid in sample_ids:
        if nid not in G_full:
            continue
        d = G_full.nodes[nid]
        layer = d.get("_layer", "?").upper()
        props = d.get("properties", {})
        snippet = ""
        for key in ("tier", "status", "issue", "topic"):
            if key in props:
                snippet = f"  [{key}: {props[key]}]"
                break
        print(f"    [{layer}] {d.get('type','?'):<15} {nid:<12} {d.get('label','')}{snippet}")

    section("OPERATIONAL LAYER — what the agent DID")
    print(f"\n  {len(OPERATIONAL_TYPES)} operational node types: {', '.join(OPERATIONAL_TYPES)}")
    print("\n  Operational nodes in AT-001 (Sanjeev's battery complaint):")
    op_ids = ["AT-001", "EV-001", "EV-002", "EV-003", "EV-004",
              "DEC-001", "DEC-002", "DEC-003", "PR-001", "PR-002",
              "MEM-001", "MEM-002", "MEM-003"]
    for nid in op_ids:
        if nid not in G_full:
            continue
        d = G_full.nodes[nid]
        layer = d.get("_layer", "?").upper()
        print(f"    [{layer}] {d.get('type','?'):<15} {nid:<12} {d.get('label','')}")

    section("CROSS-LAYER EDGES — the bridges between layers")
    cross = get_cross_layer_edges(G_full)
    print(f"\n  {len(cross)} cross-layer edges bridge operational → domain:")
    print(f"\n  {'Relation':<18} {'Operational node':<14} {'Domain node':<20} {'Meaning'}")
    print(f"  {'─'*18} {'─'*14} {'─'*20} {'─'*30}")
    rel_meaning = {
        "CITES":       "Evidence points to domain source (provenance)",
        "MATCHED_ON":  "Policy fired because of this domain property",
        "ABOUT":       "Memory slot pertains to this customer",
    }
    for e in cross[:10]:
        meaning = rel_meaning.get(e["relation"], "")
        print(f"  {e['relation']:<18} {e['source']:<14} {e['target']:<20} {meaning}")

    section("KEY DIFFERENCES")
    rows = [
        ("Question",          "Descriptive KG",           "Applied KG"),
        ("─" * 24,            "─" * 26,                   "─" * 30),
        ("What does it store?","Domain facts (static)",    "Domain + agent activity"),
        ("What can you ask?",  "Who owns what?",           "Why did the agent decide X?"),
        ("Auditability?",      "No — agent is a black box","Yes — every step is graphed"),
        ("Memory?",            "No memory structure",      "MemorySlot nodes with TTL"),
        ("Policy tracing?",    "Policies outside graph",   "PolicyRule nodes, MATCHED_ON"),
        ("When useful?",       "Data catalog, lookup",     "Agentic runtime infrastructure"),
    ]
    print()
    for label, desc, applied in rows:
        print(f"  {label:<24} {desc:<26} {applied}")

    section("KEY INSIGHT")
    print("  A KG stops being a data asset and becomes operational")
    print("  infrastructure the moment it models what an agent is")
    print("  DOING, DECIDING, and WHY — not just what exists in the domain.")
    print()
    print("  Descriptive KG = photograph of the world")
    print("  Applied KG     = photograph + the agent's decision journal")

    print(f"\n{DIVIDER}")
    print("  Next: python scripts/02_akg_architecture.py")
    print(f"{DIVIDER}\n")


if __name__ == "__main__":
    main()
