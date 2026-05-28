import streamlit as st
import streamlit.components.v1 as components
from shared.styles import css, LAYER_INFO, NODE_COLORS
from shared.graph_utils import (
    load_graph_data, build_nx_graph, build_pyvis,
    customers_with_open_tickets, customers_with_expiring_warranties,
    shortest_path_between,
)

_INFO = LAYER_INFO[5]

QUERIES = {
    "Customers with open support tickets": {
        "desc": "Multi-hop: Customer → submitted → SupportTicket(status=OPEN)",
        "fn": customers_with_open_tickets,
        "highlight_type": "Customer",
    },
    "Customers with warranties expiring in 2027": {
        "desc": "Multi-hop: Customer ← owned_by ← Warranty(end_date starts with 2027)",
        "fn": lambda G, n: customers_with_expiring_warranties(G, n, 2027),
        "highlight_type": "Customer",
    },
}

QUIZ = [
    {
        "q": "What is the key difference between an ontology and a knowledge graph?",
        "options": [
            "An ontology holds real data; a knowledge graph holds schemas",
            "A knowledge graph is a populated instance of an ontology — it has actual entities, real relationships, and live properties",
            "They are the same thing",
            "An ontology is dynamic; a knowledge graph is static",
        ],
        "answer": "A knowledge graph is a populated instance of an ontology — it has actual entities, real relationships, and live properties",
        "explanation": "The ontology defines 'Customer places Order' as a pattern. The knowledge graph says specifically 'Sanjeev (C-12345) placed Order #99887 on May 17, 2026.' The schema vs the data.",
    },
    {
        "q": "What makes knowledge graphs better than SQL joins for multi-hop queries?",
        "options": [
            "Knowledge graphs are always faster",
            "Graph traversal is native — no JOIN chains needed; relationships are first-class citizens",
            "SQL cannot do multi-hop queries at all",
            "Knowledge graphs use less storage",
        ],
        "answer": "Graph traversal is native — no JOIN chains needed; relationships are first-class citizens",
        "explanation": "In SQL, 'find customers sharing an address with someone who returned a product in 30 days' requires 3–4 JOINs. In a knowledge graph, you traverse edges natively — the path Customer→Address←Customer→Order→Return is a direct graph walk.",
    },
]


def render():
    st.markdown(css(), unsafe_allow_html=True)
    color = _INFO["color"]
    st.markdown(
        f'<div class="layer-banner" style="background:{color}">'
        f'{_INFO["emoji"]} Layer 5 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    tab_concept, tab_viz, tab_query, tab_code, tab_quiz = st.tabs(
        ["Concept", "Visualise Graph", "Multi-hop Queries", "Code", "Quiz"]
    )

    data = load_graph_data()
    G = build_nx_graph(data)

    with tab_concept:
        st.markdown("""
A **knowledge graph** is the *ontology brought to life with real data*.

- **Nodes** = specific entity instances (Sanjeev Mohan, Order #99887, MacBook Air C02XYZ123)
- **Edges** = actual relationships between those instances
- **Properties** = real attribute values on nodes and edges

The ontology said *"Customer places Order."* The knowledge graph says:
> *Sanjeev Mohan (account #12345) placed Order #99887 on May 17, 2026, for a MacBook Air 13" M5
> (serial C02XYZ123), shipped to 123 Main Street, San Francisco — covered by AppleCare+ until 2029.*

### Why not just use a relational database?
        """)
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
**Relational DB (SQL)**
- Schema is rigid — JOIN chains explode with depth
- Adding a new relationship type requires schema migration
- Multi-hop queries: 3–4 JOINs for 3 hops
- Optimised for *tabular* data
            """)
        with col2:
            st.markdown("""
**Knowledge Graph**
- Relationships are first-class citizens
- Adding edges is schema-free
- Multi-hop traversal is native O(hops)
- Optimised for *connected* data
            """)

        st.markdown("### Node types in the MacBook knowledge graph")
        for ntype, color_hex in NODE_COLORS.items():
            count = sum(1 for _, d in G.nodes(data=True) if d.get("type") == ntype)
            if count:
                st.markdown(
                    f'<span style="background:{color_hex};color:white;padding:3px 10px;border-radius:12px;'
                    f'margin:3px;display:inline-block;font-size:13px">{ntype} ({count})</span>',
                    unsafe_allow_html=True,
                )

        st.markdown('\n\n<div class="breaks-box">⚠️ <b>What breaks without this layer?</b><br>'
                    'AI agents can look up individual records but cannot traverse relationships. '
                    '"Find customers with open tickets AND expiring warranties" requires multiple '
                    'round-trips and application-level JOINs instead of a single graph query. '
                    'Complex reasoning becomes brittle, expensive, or impossible.</div>', unsafe_allow_html=True)

    with tab_viz:
        st.markdown("### Full Knowledge Graph — all nodes and edges")

        filter_type = st.multiselect(
            "Filter by node type (empty = show all)",
            options=list(NODE_COLORS.keys()),
            default=[],
        )

        if filter_type:
            sub = G.subgraph([n for n, d in G.nodes(data=True) if d.get("type") in filter_type])
        else:
            sub = G

        html = build_pyvis(sub, height="540px")
        components.html(html, height=560, scrolling=False)
        st.caption("Hover nodes for details. Drag to rearrange. Scroll to zoom.")

    with tab_query:
        st.markdown("### Multi-hop graph queries")
        st.markdown("These queries traverse multiple relationship hops to find connected entities.")

        query_name = st.selectbox("Select a query", list(QUERIES.keys()))
        q = QUERIES[query_name]
        st.info(f"**Traversal pattern:** {q['desc']}")

        if st.button("Run Query"):
            results = [n for n in G.nodes if q["fn"](G, n)]
            if results:
                st.success(f"Found {len(results)} matching node(s):")
                for node_id in results:
                    props = G.nodes[node_id].get("properties", {})
                    st.markdown(f"- **{G.nodes[node_id].get('label', node_id)}** — {props}")
                html2 = build_pyvis(G, highlight_nodes=results, height="420px")
                components.html(html2, height=440, scrolling=False)
                st.caption("Highlighted nodes = query results.")
            else:
                st.warning("No matching nodes found.")

        st.markdown("---")
        st.markdown("### Shortest path between two nodes")
        all_nodes = {d.get("label", n): n for n, d in G.nodes(data=True)}
        col1, col2 = st.columns(2)
        with col1:
            src_label = st.selectbox("From", list(all_nodes.keys()), index=0)
        with col2:
            dst_label = st.selectbox("To", list(all_nodes.keys()), index=6)

        if st.button("Find Path"):
            src_id = all_nodes[src_label]
            dst_id = all_nodes[dst_label]
            path = shortest_path_between(G, src_id, dst_id)
            if path:
                path_labels = [G.nodes[n].get("label", n) for n in path]
                st.success(" → ".join(path_labels))
                html3 = build_pyvis(G, highlight_nodes=path, height="420px")
                components.html(html3, height=440, scrolling=False)
            else:
                st.warning("No path found between these nodes.")

    with tab_code:
        st.markdown("### Building a knowledge graph with NetworkX")
        st.code('''
import json
import networkx as nx

with open("data/knowledge_graph.json") as f:
    data = json.load(f)

G = nx.DiGraph()

for node in data["nodes"]:
    G.add_node(node["id"], **node)

for edge in data["edges"]:
    G.add_edge(edge["source"], edge["target"],
               relation=edge["relation"], label=edge["label"])

# Multi-hop query: customers with open support tickets
def has_open_ticket(G, customer_id):
    for _, ticket, _ in G.out_edges(customer_id, data=True):
        if G.nodes[ticket].get("type") == "SupportTicket":
            if G.nodes[ticket]["properties"]["status"] == "OPEN":
                return True
    return False

results = [n for n in G.nodes
           if G.nodes[n].get("type") == "Customer" and has_open_ticket(G, n)]
print("Customers with open tickets:", results)

# Shortest path between two nodes
path = nx.shortest_path(G.to_undirected(), "C-12345", "W-C02XYZ")
print("Path:", " → ".join(path))
# C-12345 → O-99887 → P-MBA13M5 → W-C02XYZ
''', language="python")

    with tab_quiz:
        st.markdown("### Test your understanding")
        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio("", q["options"], key=f"m5_q{i}", index=None, label_visibility="collapsed")
            if choice:
                if choice == q["answer"]:
                    st.markdown(f'<div class="quiz-correct">✅ Correct! {q["explanation"]}</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="quiz-incorrect">❌ Not quite. {q["explanation"]}</div>', unsafe_allow_html=True)
