"""
[MODULE 2]: AKG Architecture — The Two-Layer Model
────────────────────────────────────────────────────
Run:  python scripts/02_akg_architecture.py
      (from 02-applied-knowledge-graph/ directory)

Explores the structural blueprint of an Applied KG:
  • Domain layer:      what exists in the world
  • Operational layer: what the agent is doing, deciding, and why
  • Node catalog:      all 11 node types with properties and examples
  • Cross-layer edges: CITES, MATCHED_ON, ABOUT
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.graph_utils import (
    build_nx_graph,
    get_cross_layer_edges,
    get_nodes_by_type,
    load_policies,
)
from shared.styles import (
    DOMAIN_TYPES, OPERATIONAL_TYPES,
    NODE_COLORS,
)

DIVIDER = "─" * 64


def section(title: str):
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def node_catalog_entry(G, node_type: str, max_show: int = 3):
    """Print a catalog entry for a given node type."""
    nodes = get_nodes_by_type(G, node_type)
    layer = "DOMAIN" if node_type in DOMAIN_TYPES else "OPERATIONAL"
    color_hint = NODE_COLORS.get(node_type, "#888")
    print(f"\n  [{layer}]  {node_type}  ({len(nodes)} nodes)  color:{color_hint}")
    for n in nodes[:max_show]:
        props = n.get("properties", {})
        # pick a couple of meaningful properties to show
        kv_pairs = [f"{k}={v}" for k, v in list(props.items())[:3] if k != "_teaching_note"]
        kv = "  |  ".join(kv_pairs)
        print(f"    {n['id']:<14} {n['label'][:35]:<36} {kv}")
    if len(nodes) > max_show:
        print(f"    ... {len(nodes) - max_show} more")


def edge_type_counts(G) -> dict[str, int]:
    """Count edges by relation type."""
    counts: dict[str, int] = {}
    for _, _, attrs in G.edges(data=True):
        rel = attrs.get("relation", "UNKNOWN")
        counts[rel] = counts.get(rel, 0) + 1
    return dict(sorted(counts.items(), key=lambda x: -x[1]))


def main():
    print("\n[MODULE 2] AKG ARCHITECTURE — THE TWO-LAYER MODEL")
    print("An Applied KG = Domain Layer + Operational Layer.")
    print("Domain = world facts. Operational = agent activity.")

    G = build_nx_graph(include_operational=True)
    G_domain_only = build_nx_graph(include_operational=False)

    section("GRAPH STATISTICS")
    total_nodes = G.number_of_nodes()
    total_edges = G.number_of_edges()
    dom_nodes   = G_domain_only.number_of_nodes()
    dom_edges   = G_domain_only.number_of_edges()
    op_nodes    = sum(1 for _, d in G.nodes(data=True) if d.get("_layer") == "operational")
    op_edges    = sum(1 for *_, a in G.edges(data=True)  if a.get("_layer") == "operational")
    cross_edges = sum(1 for *_, a in G.edges(data=True)  if a.get("_layer") == "cross")

    print(f"\n  Total:       {total_nodes} nodes, {total_edges} edges")
    print(f"  Domain:      {dom_nodes} nodes, {dom_edges} edges  (circles, cool colours)")
    print(f"  Operational: {op_nodes} nodes, {op_edges} edges  (diamonds, warm colours)")
    print(f"  Cross-layer: {cross_edges} bridging edges  (blue, CITES / MATCHED_ON / ABOUT)")

    section("DOMAIN LAYER NODE TYPES (6)")
    print("  These describe the real-world e-commerce domain.")
    for t in DOMAIN_TYPES:
        nodes = get_nodes_by_type(G, t)
        color = NODE_COLORS.get(t, "#888")
        print(f"    {t:<20} {len(nodes):>3} nodes   color:{color}")

    section("OPERATIONAL LAYER NODE TYPES (5)")
    print("  These describe what the AI agent did at runtime.")
    print()
    op_descriptions = {
        "AgentTask":  "One agentic run — trigger, model, tools, duration, status",
        "Evidence":   "A fact retrieved during the run (source, confidence, tool)",
        "Decision":   "An action the agent decided (action, confidence, made_at)",
        "PolicyRule": "A routing/escalation rule (condition, priority, tool_sequence)",
        "MemorySlot": "A memory entry (content, role, TTL, relevance_score)",
    }
    for t in OPERATIONAL_TYPES:
        nodes = get_nodes_by_type(G, t)
        color = NODE_COLORS.get(t, "#888")
        desc  = op_descriptions.get(t, "")
        print(f"    {t:<14} {len(nodes):>3} nodes   {desc}")

    section("NODE CATALOG — all 11 types with examples")
    for t in DOMAIN_TYPES:
        node_catalog_entry(G, t, max_show=2)
    print()
    for t in OPERATIONAL_TYPES:
        node_catalog_entry(G, t, max_show=3)

    section("EDGE TYPE DISTRIBUTION")
    counts = edge_type_counts(G)
    print(f"\n  {len(counts)} distinct relation types:\n")
    print(f"  {'Relation':<28} {'Count':>5}  {'Layer hint'}")
    print(f"  {'─'*28} {'─'*5}  {'─'*26}")
    layer_hints = {
        "PLACED":         "domain",  "CONTAINS":      "domain",
        "OWNED_BY":       "domain",  "COVERED_BY":    "domain",
        "HAS_ADDRESS":    "domain",  "SUBMITTED":     "domain",
        "REFERENCES":     "domain",  "RETURNED_VIA":  "domain",
        "RESOLVED_BY":    "domain",  "RELATED_TO":    "domain",
        "MADE":           "operational", "GATHERED":  "operational",
        "APPLIED_POLICY": "operational", "USED_MEMORY": "operational",
        "STORED_MEMORY":  "operational", "GROUNDED_BY": "operational",
        "CITES":          "cross",   "MATCHED_ON":    "cross",
        "ABOUT":          "cross",
    }
    for rel, count in counts.items():
        hint = layer_hints.get(rel, "")
        print(f"  {rel:<28} {count:>5}  {hint}")

    section("CROSS-LAYER EDGES — the operational-to-domain bridges")
    cross = get_cross_layer_edges(G)
    print(f"\n  {len(cross)} edges bridge the two layers:\n")
    print(f"  {'Relation':<14} {'From (op)':<14} {'To (domain)':<16} {'Purpose'}")
    print(f"  {'─'*14} {'─'*14} {'─'*16} {'─'*36}")
    meanings = {
        "CITES":      "Evidence provenance — which KB/warranty/ticket it came from",
        "MATCHED_ON": "Policy fired because of this domain node's property",
        "ABOUT":      "Memory slot is contextually linked to this customer",
    }
    for e in cross:
        meaning = meanings.get(e["relation"], "")
        print(f"  {e['relation']:<14} {e['source']:<14} {e['target']:<16} {meaning}")

    section("POLICY ARCHITECTURE (from policies.json)")
    try:
        data = load_policies()
        rules = data.get("rules", [])
        registry = data.get("tool_registry", {})
        print(f"\n  {len(rules)} policy rules, {len(registry)} tools in registry")
        print(f"\n  {'ID':<10} {'Priority':<10} {'Function':<8} {'Condition'}")
        print(f"  {'─'*10} {'─'*10} {'─'*8} {'─'*40}")
        for r in sorted(rules, key=lambda x: x.get("priority", 99)):
            cond = r.get("condition", {})
            cond_str = f"{cond.get('field','?')} {cond.get('operator','?')} '{cond.get('value','?')}'"
            fn   = r.get("function", "?")
            print(f"  {r['id']:<10} {r.get('priority',99):<10} {fn:<8} {cond_str}")
    except Exception as e:
        print(f"  Could not load policies: {e}")

    section("KEY INSIGHT")
    print("  Visual encoding in the graph viewer:")
    print("    Circle  = domain node  (what exists in the world)")
    print("    Diamond = operational node  (what the agent did)")
    print("    Gray edge   = domain-to-domain relationship")
    print("    Amber edge  = operational-to-operational relationship")
    print("    Blue edge   = cross-layer bridge (CITES / MATCHED_ON / ABOUT)")
    print()
    print("  The operational layer has no meaning without the domain layer.")
    print("  The domain layer has no audit trail without the operational layer.")
    print("  Together they form the Applied Knowledge Graph.")

    print(f"\n{DIVIDER}")
    print("  Next: python scripts/03_state_and_memory.py")
    print(f"{DIVIDER}\n")


if __name__ == "__main__":
    main()
