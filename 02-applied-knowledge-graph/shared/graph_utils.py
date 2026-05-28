"""
shared/graph_utils.py — graph loading, NetworkX building, and Pyvis rendering
for 02-applied-knowledge-graph.

Key differences from 01-semantic-stack/shared/graph_utils.py:

1. TWO data sources: domain_graph.json + operational_graph.json
   — merged into one NetworkX graph, each node tagged with _layer attribute

2. Layer-aware Pyvis rendering:
   — Domain nodes:      circles  (dot shape),    cool palette
   — Operational nodes: diamonds (diamond shape), warm palette
   — Supports domain-only, operational-only, and combined views

3. AKG query functions:
   — get_audit_trail, get_evidence_for_decision, get_decisions_for_task,
     get_memory_for_customer, get_policy_matches
"""

import json
import os
import tempfile
import networkx as nx
from pyvis.network import Network

from shared.styles import NODE_COLORS, NODE_SHAPES, DOMAIN_TYPES, OPERATIONAL_TYPES

# ── Paths ──────────────────────────────────────────────────────────────────────
_BASE = os.path.dirname(__file__)
_DATA = os.path.join(_BASE, "..", "data")

DOMAIN_PATH      = os.path.join(_DATA, "domain_graph.json")
OPERATIONAL_PATH = os.path.join(_DATA, "operational_graph.json")
POLICIES_PATH    = os.path.join(_DATA, "policies.json")


# ── Loaders ───────────────────────────────────────────────────────────────────

def load_domain_data() -> dict:
    """Raw domain graph JSON (nodes + edges)."""
    with open(DOMAIN_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_operational_data() -> dict:
    """Raw operational graph JSON (nodes + edges)."""
    with open(OPERATIONAL_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_policies() -> dict:
    """Policy rules and tool registry JSON."""
    with open(POLICIES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# ── NetworkX builders ─────────────────────────────────────────────────────────

def build_nx_graph(include_operational: bool = True) -> nx.DiGraph:
    """
    Build a NetworkX DiGraph from domain + (optionally) operational data.

    Every node gets a '_layer' attribute: 'domain' or 'operational'.
    Every edge gets a '_layer' attribute from the source data's _layer field
    (or inferred from node types if not present).
    """
    G = nx.DiGraph()

    # — Domain layer ——————————————————————————————————————————————————
    domain = load_domain_data()
    for n in domain["nodes"]:
        G.add_node(n["id"], _layer="domain", **{k: v for k, v in n.items() if k != "id"})
    for e in domain["edges"]:
        G.add_edge(
            e["source"], e["target"],
            relation=e.get("relation", ""),
            label=e.get("label", ""),
            _layer="domain",
        )

    if not include_operational:
        return G

    # — Operational layer ——————————————————————————————————————————————
    ops = load_operational_data()
    for n in ops["nodes"]:
        G.add_node(n["id"], _layer="operational", **{k: v for k, v in n.items() if k != "id"})
    for e in ops["edges"]:
        # infer cross-layer from source/target node types
        src_layer = G.nodes[e["source"]].get("_layer", "operational") if e["source"] in G else "operational"
        tgt_layer = G.nodes[e["target"]].get("_layer", "domain")      if e["target"] in G else "operational"
        if src_layer != tgt_layer:
            edge_layer = "cross"
        else:
            edge_layer = src_layer
        G.add_edge(
            e["source"], e["target"],
            relation=e.get("relation", ""),
            label=e.get("label", ""),
            _layer=edge_layer,
        )

    return G


def filter_graph(
    G: nx.DiGraph,
    show_layers: list[str] | None = None,
    show_types:  list[str] | None = None,
) -> nx.DiGraph:
    """
    Return a subgraph filtered by layer and/or node type.

    show_layers: ['domain'], ['operational'], ['domain','operational','cross']
    show_types:  ['Customer','AgentTask', ...] — any subset of node types
    """
    def keep(node_id: str) -> bool:
        attrs = G.nodes[node_id]
        if show_layers and attrs.get("_layer") not in show_layers:
            return False
        if show_types and attrs.get("type") not in show_types:
            return False
        return True

    nodes = [n for n in G.nodes if keep(n)]
    return G.subgraph(nodes)


# ── Pyvis rendering ───────────────────────────────────────────────────────────

_EDGE_COLORS = {
    "domain":       "#95A5A6",   # gray       — domain-to-domain
    "operational":  "#F0B27A",   # light amber — operational-to-operational
    "cross":        "#85C1E9",   # light blue  — operational ↔ domain (the bridge)
}


def build_pyvis(
    G: nx.DiGraph,
    height: str = "540px",
    highlight_nodes: list[str] | None = None,
    dim_nodes:       list[str] | None = None,
    dark: bool = True,
    show_teaching_notes: bool = False,
) -> str:
    """
    Render a NetworkX DiGraph as a Pyvis HTML string.

    Visual encoding:
      • Node shape  — dot (domain) vs diamond (operational)
      • Node colour — cool palette (domain) vs warm palette (operational)
      • Edge colour — gray (domain), amber (operational), blue (cross-layer)
      • highlight_nodes — gold border, 1.5× size
      • dim_nodes       — 30% opacity, grayed out
    """
    bg         = "#1a1a2e" if dark else "#f8f9fa"
    font_color = "white"   if dark else "#222"

    net = Network(
        height=height, width="100%",
        bgcolor=bg, font_color=font_color,
        directed=True,
    )
    net.set_options("""
    {
      "physics": {
        "stabilization": {"iterations": 200},
        "barnesHut": {"gravitationalConstant": -12000, "springLength": 140}
      },
      "edges": {
        "arrows": {"to": {"enabled": true, "scaleFactor": 0.7}},
        "smooth": {"type": "curvedCW", "roundness": 0.15},
        "font":   {"size": 10, "align": "middle"}
      },
      "nodes": {"borderWidth": 2, "shadow": true, "font": {"size": 12}}
    }
    """)

    highlight = set(highlight_nodes or [])
    dimmed    = set(dim_nodes or [])

    for node_id, attrs in G.nodes(data=True):
        node_type  = attrs.get("type", "Unknown")
        layer      = attrs.get("_layer", "domain")
        base_color = NODE_COLORS.get(node_type, "#888888")
        shape      = NODE_SHAPES.get(node_type, "dot")

        if node_id in dimmed:
            color  = "#555555"
            border = "#444444"
            size   = 14
            opacity = 0.3
        elif node_id in highlight:
            color  = base_color
            border = "#FFD700"   # gold
            size   = 32
            opacity = 1.0
        else:
            color  = base_color
            border = "#FFFFFF" if dark else "#333333"
            size   = 22 if layer == "operational" else 18
            opacity = 1.0

        title = _node_tooltip(attrs, show_teaching_notes)

        net.add_node(
            node_id,
            label=attrs.get("label", node_id),
            color={
                "background": color,
                "border":     border,
                "highlight":  {"border": "#FFD700", "background": color},
            },
            size=size,
            shape=shape,
            title=title,
            group=node_type,
            opacity=opacity,
        )

    for src, dst, attrs in G.edges(data=True):
        edge_layer = attrs.get("_layer", "domain")
        edge_color = _EDGE_COLORS.get(edge_layer, "#95A5A6")
        width = 2 if edge_layer == "cross" else 1

        net.add_edge(
            src, dst,
            label=attrs.get("label", ""),
            title=attrs.get("relation", ""),
            color=edge_color,
            width=width,
        )

    tmp = os.path.join(tempfile.gettempdir(), "akg_render.html")
    net.save_graph(tmp)
    with open(tmp, "r", encoding="utf-8") as f:
        return f.read()


def _node_tooltip(attrs: dict, show_teaching_note: bool = False) -> str:
    node_type = attrs.get("type", "")
    label     = attrs.get("label", "")
    layer     = attrs.get("_layer", "domain").upper()
    props     = attrs.get("properties", {})

    lines = [
        f"<b>[{layer}] {node_type}: {label}</b>",
        "<hr style='margin:4px 0'>",
    ]
    # Show key properties (skip internal keys and _teaching_note)
    skip = {"_teaching_note"}
    for k, v in list(props.items())[:7]:
        if k not in skip:
            lines.append(f"<b>{k}:</b> {v}")

    if show_teaching_note and "_teaching_note" in props:
        lines.append("<hr style='margin:4px 0'>")
        lines.append(f"<i>💡 {props['_teaching_note']}</i>")

    return "<br>".join(lines)


# ── AKG query functions ───────────────────────────────────────────────────────

def get_nodes_by_type(G: nx.DiGraph, node_type: str) -> list[dict]:
    """Return list of {id, label, properties} for all nodes of a given type."""
    return [
        {"id": n, "label": d.get("label", n), "properties": d.get("properties", {}), "_layer": d.get("_layer")}
        for n, d in G.nodes(data=True)
        if d.get("type") == node_type
    ]


def get_agent_task(G: nx.DiGraph, task_id: str) -> dict:
    """Return attributes of an AgentTask node by ID."""
    if task_id not in G:
        return {}
    return dict(G.nodes[task_id])


def get_decisions_for_task(G: nx.DiGraph, task_id: str) -> list[dict]:
    """Return all Decision nodes that AT-xxx MADE."""
    decisions = []
    for _, dst, attrs in G.out_edges(task_id, data=True):
        if attrs.get("relation") == "MADE" and G.nodes[dst].get("type") == "Decision":
            decisions.append({"id": dst, **G.nodes[dst]})
    return decisions


def get_evidence_for_decision(G: nx.DiGraph, decision_id: str) -> list[dict]:
    """Return all Evidence nodes that a Decision GROUNDED_BY."""
    evidence = []
    for _, dst, attrs in G.out_edges(decision_id, data=True):
        if attrs.get("relation") == "GROUNDED_BY" and G.nodes[dst].get("type") == "Evidence":
            evidence.append({"id": dst, **G.nodes[dst]})
    return evidence


def get_evidence_for_task(G: nx.DiGraph, task_id: str) -> list[dict]:
    """Return all Evidence nodes gathered by an AgentTask."""
    evidence = []
    for _, dst, attrs in G.out_edges(task_id, data=True):
        if attrs.get("relation") == "GATHERED" and G.nodes[dst].get("type") == "Evidence":
            evidence.append({"id": dst, **G.nodes[dst]})
    return evidence


def get_domain_source_for_evidence(G: nx.DiGraph, evidence_id: str) -> dict | None:
    """Return the domain node that an Evidence node CITES."""
    for _, dst, attrs in G.out_edges(evidence_id, data=True):
        if attrs.get("relation") == "CITES":
            return {"id": dst, **G.nodes[dst]}
    return None


def get_memory_for_customer(G: nx.DiGraph, customer_id: str) -> list[dict]:
    """Return all MemorySlot nodes that are ABOUT a customer."""
    slots = []
    for src, _, attrs in G.in_edges(customer_id, data=True):
        if attrs.get("relation") == "ABOUT" and G.nodes[src].get("type") == "MemorySlot":
            slots.append({"id": src, **G.nodes[src]})
    return slots


def get_policy_matches(G: nx.DiGraph) -> list[dict]:
    """Return all PolicyRule → MATCHED_ON → domain_node triples."""
    matches = []
    for src, dst, attrs in G.edges(data=True):
        if attrs.get("relation") == "MATCHED_ON" and G.nodes[src].get("type") == "PolicyRule":
            matches.append({
                "policy_id":   src,
                "policy_label": G.nodes[src].get("label", src),
                "matched_node": dst,
                "matched_label": G.nodes[dst].get("label", dst),
                "matched_type":  G.nodes[dst].get("type", ""),
            })
    return matches


def get_audit_trail(G: nx.DiGraph, task_id: str) -> dict:
    """
    Build a full audit trail dict for an AgentTask.

    Returns:
        {
          "task":      {...},
          "policies":  [{policy_id, name, ...}, ...],
          "evidence":  [{evidence_id, source_id, confidence, ...}, ...],
          "decisions": [{decision_id, action, confidence,
                         "grounded_by": [{evidence_id, ...}]}, ...],
          "memory_used":   [{memory_id, content, ...}, ...],
          "memory_stored": [{memory_id, content, ...}, ...],
        }
    """
    trail: dict = {
        "task":         dict(G.nodes.get(task_id, {})),
        "policies":     [],
        "evidence":     [],
        "decisions":    [],
        "memory_used":  [],
        "memory_stored": [],
    }

    if task_id not in G:
        return trail

    for _, dst, attrs in G.out_edges(task_id, data=True):
        rel       = attrs.get("relation", "")
        node_type = G.nodes[dst].get("type", "")

        if rel == "APPLIED_POLICY" and node_type == "PolicyRule":
            trail["policies"].append({"id": dst, **G.nodes[dst]})

        elif rel == "GATHERED" and node_type == "Evidence":
            ev_data = {"id": dst, **G.nodes[dst]}
            # Attach the domain source it cites
            ev_data["domain_source"] = get_domain_source_for_evidence(G, dst)
            trail["evidence"].append(ev_data)

        elif rel == "MADE" and node_type == "Decision":
            dec_data = {"id": dst, **G.nodes[dst]}
            dec_data["grounded_by"] = get_evidence_for_decision(G, dst)
            trail["decisions"].append(dec_data)

        elif rel == "USED_MEMORY" and node_type == "MemorySlot":
            trail["memory_used"].append({"id": dst, **G.nodes[dst]})

        elif rel == "STORED_MEMORY" and node_type == "MemorySlot":
            trail["memory_stored"].append({"id": dst, **G.nodes[dst]})

    return trail


def get_cross_layer_edges(G: nx.DiGraph) -> list[dict]:
    """Return all edges that bridge the domain and operational layers."""
    return [
        {
            "source": src, "target": dst,
            "relation": attrs.get("relation", ""),
            "src_type": G.nodes[src].get("type", ""),
            "dst_type": G.nodes[dst].get("type", ""),
            "src_layer": G.nodes[src].get("_layer", ""),
            "dst_layer": G.nodes[dst].get("_layer", ""),
        }
        for src, dst, attrs in G.edges(data=True)
        if attrs.get("_layer") == "cross"
    ]


def shortest_path_between(G: nx.DiGraph, src: str, dst: str) -> list[str]:
    """Undirected shortest path between two nodes (returns [] if none)."""
    try:
        return nx.shortest_path(G.to_undirected(), src, dst)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return []
