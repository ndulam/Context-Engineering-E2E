import json
import os
import tempfile
import networkx as nx
from pyvis.network import Network
from shared.styles import NODE_COLORS

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_graph.json")


def load_graph_data() -> dict:
    with open(DATA_PATH, "r") as f:
        return json.load(f)


def build_nx_graph(data: dict | None = None) -> nx.DiGraph:
    if data is None:
        data = load_graph_data()
    G = nx.DiGraph()
    for n in data["nodes"]:
        G.add_node(n["id"], **n)
    for e in data["edges"]:
        G.add_edge(e["source"], e["target"], relation=e["relation"], label=e["label"])
    return G


def build_pyvis(
    G: nx.DiGraph,
    height: str = "520px",
    highlight_nodes: list[str] | None = None,
    dark: bool = True,
) -> str:
    bg = "#1a1a2e" if dark else "#ffffff"
    font_color = "white" if dark else "#222"
    net = Network(height=height, width="100%", bgcolor=bg, font_color=font_color, directed=True)
    net.set_options("""
    {
      "physics": {"stabilization": {"iterations": 150}},
      "edges":   {"arrows": {"to": {"enabled": true, "scaleFactor": 0.8}},
                  "smooth": {"type": "curvedCW", "roundness": 0.2}},
      "nodes":   {"borderWidth": 2, "shadow": true}
    }
    """)

    highlight = set(highlight_nodes or [])
    for node_id, attrs in G.nodes(data=True):
        node_type = attrs.get("type", "Unknown")
        color = NODE_COLORS.get(node_type, "#888")
        border = "#FFD700" if node_id in highlight else color
        size = 30 if node_id in highlight else 20
        net.add_node(
            node_id,
            label=attrs.get("label", node_id),
            color={"background": color, "border": border, "highlight": {"border": "#FFD700"}},
            size=size,
            title=_node_tooltip(attrs),
            group=node_type,
        )

    for src, dst, attrs in G.edges(data=True):
        net.add_edge(src, dst, label=attrs.get("label", ""), title=attrs.get("relation", ""))

    tmp = os.path.join(tempfile.gettempdir(), "kg_render.html")
    net.save_graph(tmp)
    with open(tmp, "r", encoding="utf-8") as f:
        return f.read()


def _node_tooltip(attrs: dict) -> str:
    props = attrs.get("properties", {})
    lines = [f"<b>{attrs.get('type','')}: {attrs.get('label','')}</b>"]
    for k, v in list(props.items())[:6]:
        lines.append(f"{k}: {v}")
    return "<br>".join(lines)


def multi_hop_query(G: nx.DiGraph, description: str, logic_fn) -> list[str]:
    return [n for n in G.nodes if logic_fn(G, n)]


def customers_with_open_tickets(G: nx.DiGraph, node: str) -> bool:
    if G.nodes[node].get("type") != "Customer":
        return False
    for _, ticket, _ in G.out_edges(node, data=True):
        if G.nodes[ticket].get("type") == "SupportTicket":
            if G.nodes[ticket].get("properties", {}).get("status") == "OPEN":
                return True
    return False


def customers_with_expiring_warranties(G: nx.DiGraph, node: str, year: int = 2027) -> bool:
    if G.nodes[node].get("type") != "Customer":
        return False
    for _, w, _ in G.in_edges(node, data=True):
        if G.nodes[w].get("type") == "Warranty":
            end = G.nodes[w].get("properties", {}).get("end_date", "")
            if end.startswith(str(year)):
                return True
    return False


def shortest_path_between(G: nx.DiGraph, src: str, dst: str) -> list[str]:
    try:
        return nx.shortest_path(G.to_undirected(), src, dst)
    except nx.NetworkXNoPath:
        return []
