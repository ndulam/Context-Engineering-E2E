"""
m01 — Descriptive vs Applied KG
================================
The pivot concept: same MacBook domain, operational layer added.

Teaches the single most important distinction in the article:
  Descriptive KG  = models what EXISTS in the world
  Applied KG      = models what EXISTS + what the agent DID, DECIDED, and WHY
"""

import streamlit as st
import streamlit.components.v1 as components

from shared.styles import (
    css, MODULE_INFO,
    DOMAIN_NODE_COLORS, OPERATIONAL_NODE_COLORS,
    DOMAIN_TYPES, OPERATIONAL_TYPES,
)
from shared.graph_utils import (
    build_nx_graph, filter_graph, build_pyvis,
    get_cross_layer_edges, get_nodes_by_type, shortest_path_between,
)

_INFO = MODULE_INFO[1]

# ── Static content ─────────────────────────────────────────────────────────────

CAPABILITY_TABLE = [
    ("What is Sanjeev's warranty status?",             True,  True),
    ("Which customers have open support tickets?",     True,  True),
    ("What products are in the MacBook category?",     True,  True),
    ("Why did the agent recommend a software update?", False, True),
    ("Which policy rule triggered the KB search?",     False, True),
    ("What evidence grounded that decision?",          False, True),
    ("What has the agent remembered about Sanjeev?",   False, True),
    ("Would low confidence have escalated this case?", False, True),
    ("Full audit trail of the last support run?",      False, True),
]

QUIZ = [
    {
        "q": "What is the single key difference between a descriptive KG and an applied KG?",
        "options": [
            "An applied KG uses a different database technology (Neo4j vs NetworkX)",
            "An applied KG adds an operational layer — modeling agent tasks, decisions, evidence, and policies — on top of the domain layer",
            "An applied KG only works with regulated industries like healthcare",
            "A descriptive KG is read-only; an applied KG allows writes",
        ],
        "answer": "An applied KG adds an operational layer — modeling agent tasks, decisions, evidence, and policies — on top of the domain layer",
        "explanation": "The domain data (Customer, Product, Order…) is identical in both. The applied KG adds five new node types (AgentTask, Evidence, Decision, PolicyRule, MemorySlot) that record what the agent did and why — connected back to the domain via cross-layer edges.",
    },
    {
        "q": "What does a cross-layer edge represent in an Applied KG?",
        "options": [
            "A duplicate of an existing domain edge",
            "An error — operational and domain nodes should never connect",
            "The bridge between what exists in the world and what the agent did about it",
            "A foreign key join from one database table to another",
        ],
        "answer": "The bridge between what exists in the world and what the agent did about it",
        "explanation": "Example: EV-001 (Evidence, operational) → CITES → KB-2026-0412 (KBArticle, domain). The cross-layer edge is exactly what makes a decision traceable to a real-world source — without it, the operational layer floats disconnected.",
    },
    {
        "q": "A descriptive KG can answer 'What is Sanjeev's warranty?' An applied KG can additionally answer which of the following?",
        "options": [
            "How many products does the store sell?",
            "What is the price of the MacBook Air M5?",
            "Why did the agent recommend a software update instead of a hardware repair?",
            "When was Order #99887 placed?",
        ],
        "answer": "Why did the agent recommend a software update instead of a hardware repair?",
        "explanation": "The first three options are answerable from domain data alone. 'Why did the agent…?' requires tracing DEC-001 → GROUNDED_BY → EV-001 → CITES → KB-2026-0412. That chain only exists in the Applied KG's operational layer.",
    },
]


# ── Helpers ────────────────────────────────────────────────────────────────────

def _node_type_legend(types: dict, shape_label: str) -> str:
    chips = "".join(
        f'<span style="background:{color};color:white;padding:3px 11px;'
        f'border-radius:10px;margin:3px;display:inline-block;font-size:12px">'
        f'{ntype}</span>'
        for ntype, color in types.items()
    )
    return (
        f'<div style="margin:8px 0">'
        f'<span style="font-size:12px;color:#666;margin-right:6px">'
        f'<b>{shape_label}:</b></span>{chips}</div>'
    )


def _stat_metric(label: str, value: str, delta: str = "", color: str = "#2C3E50") -> str:
    return (
        f'<div style="background:#f8f9fa;border-left:4px solid {color};'
        f'border-radius:6px;padding:10px 14px;margin:6px 0;text-align:center">'
        f'<div style="font-size:22px;font-weight:bold;color:{color}">{value}</div>'
        f'<div style="font-size:12px;color:#666">{label}</div>'
        f'{"<div style=\"font-size:11px;color:#27AE60\">+" + delta + " from descriptive</div>" if delta else ""}'
        f'</div>'
    )


# ── Main render ────────────────────────────────────────────────────────────────

def render():
    st.markdown(css(), unsafe_allow_html=True)
    color = _INFO["color"]
    st.markdown(
        f'<div class="module-banner" style="background:{color}">'
        f'{_INFO["emoji"]} Module 1 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    # Pre-load both graphs (cached implicitly by Streamlit's script rerun model)
    G_domain = build_nx_graph(include_operational=False)
    G_full   = build_nx_graph(include_operational=True)

    tab_concept, tab_graph, tab_compare, tab_code, tab_quiz = st.tabs(
        ["Concept", "Graph Toggle", "Side-by-Side", "Code", "Quiz"]
    )

    # ── Tab 1: Concept ─────────────────────────────────────────────────────────
    with tab_concept:
        st.markdown("""
A **Descriptive Knowledge Graph** answers: *what exists in the world?*

It models domain entities and their relationships:
> *Sanjeev placed Order #99887, which contains a MacBook Air M5, covered by AppleCare+ until 2029.*

This is exactly what Project 1 (The Semantic Stack) built. It's powerful for multi-hop queries,
entity lookup, and connected data — but it only knows about the domain.

---

An **Applied Knowledge Graph** answers: *what exists in the world, what did the agent do,
and why?*

It keeps the same domain layer and adds an **operational layer** on top:
""")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Descriptive KG (domain only)")
            st.markdown(
                _node_type_legend(DOMAIN_NODE_COLORS, "⬤ Domain nodes (10 types)"),
                unsafe_allow_html=True,
            )
            st.markdown("""
Models what **exists**:
- Customers, Products, Orders
- Warranties, Tickets, KB Articles
- Web activity, Addresses, Categories, Returns

*Static between agent runs. Facts about the world.*
""")

        with col2:
            st.markdown("#### Applied KG (domain + operational)")
            st.markdown(
                _node_type_legend(DOMAIN_NODE_COLORS,      "⬤ Domain nodes (same 10 types)"),
                unsafe_allow_html=True,
            )
            st.markdown(
                _node_type_legend(OPERATIONAL_NODE_COLORS, "◆ Operational nodes (5 NEW types)"),
                unsafe_allow_html=True,
            )
            st.markdown("""
Models what **exists** + what the **agent did**:
- **AgentTask** — explicit task state (IN_PROGRESS → RESOLVED)
- **Evidence** — sources gathered, with confidence scores
- **Decision** — what the agent chose, and why
- **PolicyRule** — routing rules as graph nodes
- **MemorySlot** — selective, connected memory

*Grows with every agent run. The agent writes here.*
""")

        st.markdown("---")
        st.markdown("### The cross-layer edge — the key bridge")
        st.markdown("""
The operational layer doesn't float in isolation. Every operational node connects back to
domain nodes via **cross-layer edges** (shown in blue in the graph):

| Operational node | Edge | Domain node | Meaning |
|---|---|---|---|
| `EV-001` (Evidence) | `CITES` | `KB-2026-0412` (KBArticle) | This evidence came from this KB article |
| `AT-001` (AgentTask) | `TRIGGERED_BY` | `T-7001` (SupportTicket) | This ticket started the agent run |
| `DEC-001` (Decision) | `GROUNDED_BY` | `EV-001` (Evidence) | This decision rests on this evidence |
| `PR-001` (PolicyRule) | `MATCHED_ON` | `T-7001` (SupportTicket) | This rule fired because of this ticket |
| `MEM-003` (MemorySlot) | `ABOUT` | `C-12345` (Customer) | This memory is about Sanjeev |

Without cross-layer edges, you have two separate graphs. With them, you have one unified,
**queryable audit trail** connecting every agent decision to a real-world fact.
""")

        st.markdown(
            '<div class="breaks-box">⚠️ <b>What breaks without the operational layer?</b><br>'
            'An agent using only a descriptive KG can look up facts — but its decisions vanish '
            'after every run. No record of what it decided or why. No way to ask '
            '"why did the agent recommend X?" No audit trail for compliance. No memory '
            'that survives session boundaries. Every run starts cold, with no accumulated '
            'knowledge of prior interactions.</div>',
            unsafe_allow_html=True,
        )

    # ── Tab 2: Graph Toggle ────────────────────────────────────────────────────
    with tab_graph:
        st.markdown("### See the two layers — live")

        col_ctrl, col_info = st.columns([1, 2])
        with col_ctrl:
            view = st.radio(
                "Which graph?",
                ["Descriptive KG", "Applied KG"],
                index=0,
            )
            show_notes = st.checkbox("Show teaching notes in tooltips", value=False)

        with col_info:
            if view == "Descriptive KG":
                st.info(
                    f"**Descriptive KG** — {G_domain.number_of_nodes()} nodes · "
                    f"{G_domain.number_of_edges()} edges · 10 node types\n\n"
                    "Only domain entities. Circles only. Answers 'what exists?'"
                )
            else:
                cross_count = len(get_cross_layer_edges(G_full))
                st.success(
                    f"**Applied KG** — {G_full.number_of_nodes()} nodes · "
                    f"{G_full.number_of_edges()} edges · 15 node types\n\n"
                    f"Domain + operational layer. Diamond nodes are new. "
                    f"Blue edges are cross-layer bridges ({cross_count} total)."
                )

        # Optional type filter (only available in Applied view to keep Descriptive clean)
        filter_types = None
        if view == "Applied KG":
            with st.expander("Filter by node type (optional)"):
                all_types = sorted(
                    {d.get("type") for _, d in G_full.nodes(data=True)}
                )
                selected = st.multiselect(
                    "Show only these types (empty = all)",
                    options=all_types,
                    default=[],
                    key="m01_type_filter",
                )
                filter_types = selected if selected else None

        # Build and render
        if view == "Descriptive KG":
            G_render = G_domain
        else:
            G_render = filter_graph(G_full, show_types=filter_types) if filter_types else G_full

        html = build_pyvis(G_render, height="520px", show_teaching_notes=show_notes)
        components.html(html, height=540, scrolling=False)

        if view == "Descriptive KG":
            st.caption(
                "⬤ All nodes are circles — domain entities only. "
                "Hover for properties. Drag to rearrange."
            )
        else:
            st.caption(
                "⬤ Circles = domain nodes (cool colours)  ·  "
                "◆ Diamonds = operational nodes (warm colours)  ·  "
                "Blue edges = cross-layer bridges. "
                "Hover nodes for details."
            )

        # Shortest path demo — only in full graph
        if view == "Applied KG":
            st.markdown("---")
            st.markdown("#### Shortest path — what changes when the operational layer is added?")
            st.markdown(
                "In the descriptive KG, the path from **Sanjeev** to the **battery KB article** "
                "runs through his web search (3 hops). In the applied KG, there is now also "
                "a path through the agent's evidence node (another 3 hops via AT-001 → EV-001 → KB)."
            )
            all_nodes = {d.get("label", n): n for n, d in G_full.nodes(data=True)}
            c1, c2 = st.columns(2)
            with c1:
                src_label = st.selectbox("From", list(all_nodes.keys()),
                                         index=list(all_nodes.keys()).index("Sanjeev Mohan"),
                                         key="m01_path_src")
            with c2:
                dst_label = st.selectbox("To", list(all_nodes.keys()),
                                         index=list(all_nodes.keys()).index("KB: macOS 15.3.1 Battery Drain"),
                                         key="m01_path_dst")

            if st.button("Find Path", key="m01_path_btn"):
                src_id = all_nodes[src_label]
                dst_id = all_nodes[dst_label]
                path = shortest_path_between(G_full, src_id, dst_id)
                if path:
                    labels = [G_full.nodes[n].get("label", n) for n in path]
                    st.success(" → ".join(labels))
                    html_path = build_pyvis(G_full, highlight_nodes=path,
                                            height="400px", show_teaching_notes=show_notes)
                    components.html(html_path, height=420)
                else:
                    st.warning("No path found.")

    # ── Tab 3: Side-by-Side Comparison ────────────────────────────────────────
    with tab_compare:
        st.markdown("### At a glance")

        # Metrics row
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(
                _stat_metric("Nodes", "23", color="#2471A3"),
                unsafe_allow_html=True,
            )
            st.markdown(
                _stat_metric("Nodes", "37", delta="14", color="#E67E22"),
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                _stat_metric("Edges", "29", color="#2471A3"),
                unsafe_allow_html=True,
            )
            st.markdown(
                _stat_metric("Edges", "61", delta="32", color="#E67E22"),
                unsafe_allow_html=True,
            )
        with c3:
            st.markdown(
                _stat_metric("Node types", "10", color="#2471A3"),
                unsafe_allow_html=True,
            )
            st.markdown(
                _stat_metric("Node types", "15", delta="5", color="#E67E22"),
                unsafe_allow_html=True,
            )
        with c4:
            st.markdown(
                _stat_metric("Cross-layer edges", "—", color="#2471A3"),
                unsafe_allow_html=True,
            )
            st.markdown(
                _stat_metric("Cross-layer edges", "13", delta="13", color="#E67E22"),
                unsafe_allow_html=True,
            )

        st.caption(
            "Top row (blue) = Descriptive KG · Bottom row (orange) = Applied KG"
        )

        st.markdown("---")
        st.markdown("### Node types by layer")

        col_d, col_o = st.columns(2)
        with col_d:
            st.markdown("**Descriptive KG — domain layer**")
            domain_types_count = {}
            for _, d in G_domain.nodes(data=True):
                t = d.get("type", "?")
                domain_types_count[t] = domain_types_count.get(t, 0) + 1
            for ntype, count in sorted(domain_types_count.items()):
                color = DOMAIN_NODE_COLORS.get(ntype, "#888")
                st.markdown(
                    f'<span style="background:{color};color:white;padding:2px 10px;'
                    f'border-radius:10px;font-size:12px;margin:2px;display:inline-block">'
                    f'{ntype} ({count})</span>',
                    unsafe_allow_html=True,
                )

        with col_o:
            st.markdown("**Applied KG — operational layer (new)**")
            for ntype, color in OPERATIONAL_NODE_COLORS.items():
                nodes = get_nodes_by_type(G_full, ntype)
                if nodes:
                    st.markdown(
                        f'<span style="background:{color};color:white;padding:2px 10px;'
                        f'border-radius:10px;font-size:12px;margin:2px;display:inline-block">'
                        f'◆ {ntype} ({len(nodes)})</span>',
                        unsafe_allow_html=True,
                    )

        st.markdown("---")
        st.markdown("### What questions can each graph answer?")

        header = (
            "| Question | Descriptive KG | Applied KG |\n"
            "|---|:---:|:---:|\n"
        )
        rows = ""
        for question, desc_can, applied_can in CAPABILITY_TABLE:
            d_cell = "✅" if desc_can else "❌"
            a_cell = "✅" if applied_can else "❌ → ✅"
            rows += f"| {question} | {d_cell} | {a_cell} |\n"
        st.markdown(header + rows)

        st.markdown("""
> **Key insight:** the Applied KG doesn't replace or change the descriptive KG.
> It *extends* it. Every query that worked before still works — and 9 new classes of
> questions become answerable.
""")

    # ── Tab 4: Code ────────────────────────────────────────────────────────────
    with tab_code:
        st.markdown("### Building the descriptive KG")
        st.code("""\
import json
import networkx as nx

with open("data/domain_graph.json") as f:
    data = json.load(f)

G = nx.DiGraph()
for n in data["nodes"]:
    G.add_node(n["id"], _layer="domain", **{k: v for k, v in n.items() if k != "id"})
for e in data["edges"]:
    G.add_edge(e["source"], e["target"], relation=e["relation"], label=e["label"])

print(f"Descriptive KG: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
# → Descriptive KG: 23 nodes, 29 edges
""", language="python")

        st.markdown("### Adding the operational layer")
        st.code("""\
with open("data/operational_graph.json") as f:
    ops = json.load(f)

# Add operational nodes — same graph, new node types
for n in ops["nodes"]:
    G.add_node(n["id"], _layer="operational", **{k: v for k, v in n.items() if k != "id"})

for e in ops["edges"]:
    # Infer cross-layer from source/target layers
    src_layer = G.nodes[e["source"]].get("_layer", "operational")
    tgt_layer = G.nodes[e["target"]].get("_layer", "domain")
    edge_layer = "cross" if src_layer != tgt_layer else src_layer
    G.add_edge(e["source"], e["target"],
               relation=e["relation"], label=e["label"], _layer=edge_layer)

print(f"Applied KG: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
# → Applied KG: 37 nodes, 61 edges

# Find cross-layer edges (the bridges between world and agent)
cross = [(u, v, d["relation"])
         for u, v, d in G.edges(data=True)
         if d.get("_layer") == "cross"]
print(f"Cross-layer edges: {len(cross)}")
for src, dst, rel in cross[:5]:
    print(f"  {G.nodes[src]['type']}({src}) --{rel}--> {G.nodes[dst]['type']}({dst})")
# → AgentTask(AT-001) --TRIGGERED_BY--> SupportTicket(T-7001)
# → AgentTask(AT-001) --FOR_CUSTOMER--> Customer(C-12345)
# → Evidence(EV-001)  --CITES-->         KBArticle(KB-2026-0412)
# → Evidence(EV-002)  --CITES-->         Warranty(W-C02XYZ)
# → Evidence(EV-003)  --CITES-->         SupportTicket(T-7001)
""", language="python")

        st.markdown("### New queries — only possible with the operational layer")
        st.code("""\
# Q: Why did the agent recommend a software update? (Trace DEC-001)
decision_id = "DEC-001"
evidence_ids = [dst for _, dst, d in G.out_edges(decision_id, data=True)
                if d["relation"] == "GROUNDED_BY"]

for ev_id in evidence_ids:
    ev_props = G.nodes[ev_id]["properties"]
    source   = next(dst for _, dst, d in G.out_edges(ev_id, data=True)
                    if d["relation"] == "CITES")
    print(f"  Evidence {ev_id}: confidence={ev_props['confidence']}")
    print(f"    ↳ cites: {G.nodes[source]['label']}")

# → Evidence EV-001: confidence=0.95
# →   ↳ cites: KB: macOS 15.3.1 Battery Drain
# → Evidence EV-003: confidence=1.0
# →   ↳ cites: Ticket #T-7001
# → Evidence EV-004: confidence=0.8
# →   ↳ cites: Search: MacBook battery drain fix

# Q: What has the agent remembered about Sanjeev?
memory = [src for src, _, d in G.in_edges("C-12345", data=True)
          if d["relation"] == "ABOUT"
          and G.nodes[src]["type"] == "MemorySlot"]
for m in memory:
    print(G.nodes[m]["properties"]["content"][:60])
""", language="python")

    # ── Tab 5: Quiz ─────────────────────────────────────────────────────────
    with tab_quiz:
        st.markdown("### Test your understanding")
        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio(
                "", q["options"],
                key=f"m01_q{i}", index=None,
                label_visibility="collapsed",
            )
            if choice:
                if choice == q["answer"]:
                    st.markdown(
                        f'<div class="quiz-correct">✅ Correct! {q["explanation"]}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<div class="quiz-incorrect">❌ Not quite. {q["explanation"]}</div>',
                        unsafe_allow_html=True,
                    )
            st.markdown("")
