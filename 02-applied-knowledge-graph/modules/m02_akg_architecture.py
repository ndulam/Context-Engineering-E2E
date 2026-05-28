"""
m02 — AKG Architecture: The Two-Layer Model
=============================================
The "map" module — covers all 15 node types and all 6 runtime functions
before learners drill into each function in m03–m06.

After this module a learner can:
  - Name every node type and its layer
  - Match each runtime function to the node type(s) that implement it
  - Read an Applied KG graph and identify what every node represents
  - Explain why the two layers need cross-layer edges to be useful
"""

import streamlit as st
import streamlit.components.v1 as components

from shared.styles import (
    css, MODULE_INFO, RUNTIME_FUNCTIONS,
    DOMAIN_NODE_COLORS, OPERATIONAL_NODE_COLORS, NODE_COLORS,
)
from shared.graph_utils import (
    build_nx_graph, filter_graph, build_pyvis,
    get_nodes_by_type, get_cross_layer_edges,
)
from shared.akg_utils import (
    build_two_layer_diagram, build_runtime_functions_fig,
)

_INFO = MODULE_INFO[2]

# ── Node type catalog ──────────────────────────────────────────────────────────
# Each entry: layer, role, key_properties, example_id, example_label,
#             runtime_functions (which of the 6 this node type powers),
#             connects_to (human-readable), teaching_note

NODE_CATALOG = {
    # ── Domain layer ─────────────────────────────────────────────────────────
    "Customer": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["Customer"], "shape": "●",
        "role": "A person who buys from and interacts with the business",
        "key_props": ["name", "tier", "total_lifetime_value", "member_since"],
        "example": "C-12345 — Sanjeev Mohan (Gold, LTV $8,750)",
        "runtime_functions": [],
        "connects_to": "places → Order, lives at → Address, submitted → SupportTicket",
        "teaching_note": "The anchor of the domain graph. Policy rules match on customer.tier; memory slots store context about this customer.",
    },
    "Product": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["Product"], "shape": "●",
        "role": "A specific SKU with hardware specs and pricing",
        "key_props": ["sku", "chip", "battery_hours", "price_usd"],
        "example": "P-MBA13M5 — MacBook Air 13\" M5 (18h battery)",
        "runtime_functions": [],
        "connects_to": "covered by → Warranty, in category → Category, ← AFFECTS ← KBArticle",
        "teaching_note": "battery_hours is the ground truth for the SLA. Evidence nodes cite KB articles that affect this product.",
    },
    "Order": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["Order"], "shape": "●",
        "role": "A purchase transaction with status and return eligibility",
        "key_props": ["date", "status", "total_usd", "return_eligible_until"],
        "example": "O-99887 — $1,299, DELIVERED, return window until 2026-05-31",
        "runtime_functions": [],
        "connects_to": "contains → Product, ships to → Address, has return → Return",
        "teaching_note": "return_eligible_until is read by the agent to determine DEC-003 (mention return window). Domain data drives operational decisions.",
    },
    "Warranty": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["Warranty"], "shape": "●",
        "role": "Coverage contract for a specific product serial",
        "key_props": ["type", "start_date", "end_date", "coverage", "active"],
        "example": "W-C02XYZ — AppleCare+ (3yr), active until 2029-05-17",
        "runtime_functions": [],
        "connects_to": "owned by → Customer, ← covered_by ← Product",
        "teaching_note": "EV-002 (Evidence) CITES this node. One warranty record drives two operational outcomes: DEC-002 (mention coverage) and DEC-003 (return window).",
    },
    "SupportTicket": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["SupportTicket"], "shape": "●",
        "role": "A customer issue with category, priority, and resolution status",
        "key_props": ["category", "priority", "status", "description"],
        "example": "T-7001 — Battery, Medium priority, OPEN",
        "runtime_functions": [],
        "connects_to": "← submitted ← Customer",
        "teaching_note": "AT-001 is TRIGGERED_BY T-7001 and PR-001 MATCHED_ON T-7001. The ticket is the entry point into the operational layer — domain event triggers agent workflow.",
    },
    "KBArticle": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["KBArticle"], "shape": "●",
        "role": "A knowledge base entry describing a known issue or policy",
        "key_props": ["title", "severity", "fix_available", "fix_version", "tags"],
        "example": "KB-2026-0412 — macOS 15.3.1 battery drain bug, fix in 15.3.2",
        "runtime_functions": [],
        "connects_to": "affects → Product, ← CITES ← Evidence",
        "teaching_note": "The KBArticle is a domain entity — it existed before the agent ran. EV-001 (Evidence) cites it, making the agent's knowledge traceable to a real document.",
    },
    "WebActivity": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["WebActivity"], "shape": "●",
        "role": "A recorded customer digital action (search query or page visit)",
        "key_props": ["type", "query", "url", "timestamp"],
        "example": "WEB-S001 — Search: 'MacBook Air M5 battery draining fast fix' (2026-05-21)",
        "runtime_functions": [],
        "connects_to": "← performed ← Customer, relates to → KBArticle",
        "teaching_note": "EV-004 cites WEB-S001 with confidence 0.80 — lower than structured records. Behavioural signals are valid evidence but carry uncertainty.",
    },
    "Return": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["Return"], "shape": "●",
        "role": "A completed product return event with reason and refund",
        "key_props": ["date", "reason", "refund_usd", "status", "within_30_days"],
        "example": "R-5001 — COMPLETED, $1,299 refund, within 30 days",
        "runtime_functions": [],
        "connects_to": "← has_return ← Order",
        "teaching_note": "Bob's return history. Useful for fraud detection agents or churn risk assessment — not used in the current scenario but present in the domain graph.",
    },
    "Address": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["Address"], "shape": "●",
        "role": "A physical shipping or residential location",
        "key_props": ["street", "city", "state", "zip"],
        "example": "ADDR-SF01 — 123 Main Street, San Francisco, CA 94105",
        "runtime_functions": [],
        "connects_to": "← lives_at ← Customer, ← ships_to ← Order",
        "teaching_note": "Enables geospatial queries and shipping validation. Not involved in the current agent run — demonstrates that the domain graph contains more than any one agent needs.",
    },
    "Category": {
        "layer": "domain", "color": DOMAIN_NODE_COLORS["Category"], "shape": "●",
        "role": "A hierarchical product classification level",
        "key_props": ["level", "parent"],
        "example": "CAT-MACBOOK — level 4, child of Laptops",
        "runtime_functions": [],
        "connects_to": "child of → Category (parent), ← in_category ← Product",
        "teaching_note": "Enables taxonomy-based KB search. An agent looking for 'MacBook Air' issues can climb to 'MacBook' or 'Laptop' to broaden results.",
    },
    # ── Operational layer ─────────────────────────────────────────────────────
    "AgentTask": {
        "layer": "operational", "color": OPERATIONAL_NODE_COLORS["AgentTask"], "shape": "◆",
        "role": "The orchestrating record of one complete agent run — its state, tools, and outcomes",
        "key_props": ["status", "started", "completed", "duration_seconds", "tools_called"],
        "example": "AT-001 — RESOLVED in 105s, tools: CustomerLookup → KBSearch → WarrantyCheck",
        "runtime_functions": [1],
        "connects_to": "TRIGGERED_BY → SupportTicket, FOR_CUSTOMER → Customer, APPLIED_POLICY → PolicyRule, GATHERED → Evidence, MADE → Decision, USED/STORED_MEMORY → MemorySlot",
        "teaching_note": "Function 1 (State Management): task status is a queryable graph property. Any system — monitoring, audit, recovery — can ask 'what is AT-001 doing right now?' without parsing logs.",
    },
    "Evidence": {
        "layer": "operational", "color": OPERATIONAL_NODE_COLORS["Evidence"], "shape": "◆",
        "role": "A specific fact retrieved during a run, with source and confidence score",
        "key_props": ["source_type", "source_id", "tool_used", "confidence", "relevance_reason"],
        "example": "EV-001 — KB-2026-0412, confidence 0.95, retrieved by KBSearch at 10:15:18",
        "runtime_functions": [3],
        "connects_to": "← GATHERED ← AgentTask, ← GROUNDED_BY ← Decision, CITES → domain node",
        "teaching_note": "Function 3 (Evidence Grounding): the CITES edge is the cross-layer bridge. It connects agent runtime (Evidence) to a real-world fact (KBArticle, Warranty, SupportTicket). Without it, the decision floats — 'trust me.'",
    },
    "Decision": {
        "layer": "operational", "color": OPERATIONAL_NODE_COLORS["Decision"], "shape": "◆",
        "role": "A specific choice the agent made, with its confidence and reasoning",
        "key_props": ["action", "value", "confidence", "made_at", "reasoning"],
        "example": "DEC-001 — recommend_software_update, confidence 0.95, made at 10:16:20",
        "runtime_functions": [6],
        "connects_to": "← MADE ← AgentTask, GROUNDED_BY → Evidence, REQUIRED_BY → PolicyRule",
        "teaching_note": "Function 6 (Decision Traceability): the GROUNDED_BY edges are the audit chain. Every 'why did the agent do X?' question traverses Decision → Evidence → domain source.",
    },
    "PolicyRule": {
        "layer": "operational", "color": OPERATIONAL_NODE_COLORS["PolicyRule"], "shape": "◆",
        "role": "A routing or escalation rule encoded as a graph node — versioned and auditable",
        "key_props": ["condition", "action", "tool_sequence", "priority", "rationale", "version"],
        "example": "PR-001 — Battery+MacBook → KBSearch first, priority 1, v2.1 (effective 2026-01-15)",
        "runtime_functions": [4, 5],
        "connects_to": "← APPLIED_POLICY ← AgentTask, MATCHED_ON → domain node, ← REQUIRED_BY ← Decision",
        "teaching_note": "Functions 4 & 5 (Tool Routing + Operational Policy): rule is a node, not text in a config file. Version and effective_date are auditable. Updating a rule doesn't redeploy the agent.",
    },
    "MemorySlot": {
        "layer": "operational", "color": OPERATIONAL_NODE_COLORS["MemorySlot"], "shape": "◆",
        "role": "A selective, structured memory entry about a customer or past interaction",
        "key_props": ["content", "source", "relevance_score", "created", "expires"],
        "example": "MEM-003 — 'T-7001 resolved via SW update' — stored after run, expires never",
        "runtime_functions": [2],
        "connects_to": "← USED/STORED_MEMORY ← AgentTask, ABOUT → Customer/Order/SupportTicket",
        "teaching_note": "Function 2 (Memory Structure): compare to flat chat history. A MemorySlot has relevance_score, expires, and is connected to the entity it's about. Future runs query graph-connected memory — not a long string.",
    },
}

# ── Cross-layer edge patterns (for Architecture tab) ──────────────────────────
CROSS_LAYER_PATTERNS = [
    ("AgentTask",  "TRIGGERED_BY", "SupportTicket", "Which domain event started this agent run"),
    ("AgentTask",  "FOR_CUSTOMER", "Customer",       "Which customer the run serves"),
    ("Evidence",   "CITES",        "KBArticle",      "KB article that grounds the evidence"),
    ("Evidence",   "CITES",        "Warranty",       "Warranty record that grounds the evidence"),
    ("Evidence",   "CITES",        "SupportTicket",  "Ticket details that confirm the issue type"),
    ("Evidence",   "CITES",        "WebActivity",    "Customer search history as a behavioural signal"),
    ("PolicyRule", "MATCHED_ON",   "SupportTicket",  "Which ticket triggered this routing rule"),
    ("PolicyRule", "MATCHED_ON",   "Customer",       "Which customer profile triggered the policy"),
    ("MemorySlot", "ABOUT",        "Customer",       "This memory is about a specific customer"),
    ("MemorySlot", "ABOUT",        "Order",          "This memory references a specific order"),
    ("MemorySlot", "ABOUT",        "SupportTicket",  "This memory records a past interaction"),
]

# ── Quiz ───────────────────────────────────────────────────────────────────────
QUIZ = [
    {
        "q": "Which operational node type serves as the 'orchestrator' — the node that connects to ALL other operational node types?",
        "options": ["Evidence", "Decision", "AgentTask", "PolicyRule"],
        "answer": "AgentTask",
        "explanation": "AgentTask connects to: PolicyRule (APPLIED_POLICY), Evidence (GATHERED), Decision (MADE), and MemorySlot (USED_MEMORY / STORED_MEMORY). It's the hub of the operational layer — everything that happened during a run traces back to an AgentTask node.",
    },
    {
        "q": "PolicyRule powers TWO runtime functions. Which two?",
        "options": [
            "State Management and Memory Structure",
            "Evidence Grounding and Decision Traceability",
            "Tool Routing and Operational Policy",
            "Memory Structure and Tool Routing",
        ],
        "answer": "Tool Routing and Operational Policy",
        "explanation": "A PolicyRule node encodes both: (4) Tool Routing — its tool_sequence property defines which tools the agent calls and in what order; (5) Operational Policy — the condition and rationale properties make the rule itself auditable and updateable without redeployment.",
    },
    {
        "q": "What is the purpose of a cross-layer edge?",
        "options": [
            "To duplicate domain data into the operational layer for faster access",
            "To connect what the agent DID (operational) to a real-world fact (domain) — making decisions traceable to sources",
            "To replace domain edges with more efficient operational equivalents",
            "To mark nodes that have been processed by the agent",
        ],
        "answer": "To connect what the agent DID (operational) to a real-world fact (domain) — making decisions traceable to sources",
        "explanation": "Example: EV-001 (Evidence, operational) → CITES → KB-2026-0412 (KBArticle, domain). Without this edge the evidence node says 'I found something' but can't prove it. The cross-layer edge is the chain of custody connecting the agent's claim to the source document.",
    },
]


# ── Helpers ────────────────────────────────────────────────────────────────────

def _render_node_card(ntype: str, info: dict, expanded: bool = False):
    """Render one node type as a styled expander card."""
    layer_chip = (
        f'<span class="layer-chip {"domain-chip" if info["layer"] == "domain" else "operational-chip"}">'
        f'{"⬤" if info["layer"] == "domain" else "◆"} {info["layer"].upper()}</span>'
    )
    fn_chips = "".join(
        f'<span style="background:{RUNTIME_FUNCTIONS[fn]["color"]};color:white;'
        f'padding:1px 8px;border-radius:8px;font-size:11px;margin:1px">'
        f'F{fn}: {RUNTIME_FUNCTIONS[fn]["name"]}</span>'
        for fn in info.get("runtime_functions", [])
    )
    color = info["color"]

    with st.expander(
        f'{info["shape"]} **{ntype}** — {info["role"]}',
        expanded=expanded,
    ):
        st.markdown(
            f'{layer_chip} {fn_chips}',
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**Key properties:** `{'`, `'.join(info['key_props'])}`")
            st.markdown(f"**Example:** {info['example']}")
        with c2:
            st.markdown(f"**Connects to:** {info['connects_to']}")
        if info.get("teaching_note"):
            st.markdown(
                f'<div class="teaching-note">💡 {info["teaching_note"]}</div>',
                unsafe_allow_html=True,
            )


def _graph_stats(G) -> str:
    """Return a one-line stats summary for a graph."""
    from collections import Counter
    types = Counter(d.get("type", "?") for _, d in G.nodes(data=True))
    return f"{G.number_of_nodes()} nodes · {G.number_of_edges()} edges · types: {dict(types)}"


# ── Main render ────────────────────────────────────────────────────────────────

def render():
    st.markdown(css(), unsafe_allow_html=True)
    color = _INFO["color"]
    st.markdown(
        f'<div class="module-banner" style="background:{color}">'
        f'{_INFO["emoji"]} Module 2 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    G_full   = build_nx_graph(include_operational=True)
    G_domain = build_nx_graph(include_operational=False)

    tab_arch, tab_functions, tab_explorer, tab_code, tab_quiz = st.tabs(
        ["Architecture", "Runtime Functions", "Graph Explorer", "Code", "Quiz"]
    )

    # ── Tab 1: Architecture ────────────────────────────────────────────────────
    with tab_arch:
        st.markdown("### The two-layer model")
        fig = build_two_layer_diagram()
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("""
The Applied KG is always **two layers merged into one graph**.
No two separate databases — one graph, every node tagged with `_layer`.

| | Domain layer | Operational layer |
|---|---|---|
| **What it models** | World facts that exist independent of any agent | What the agent did, decided, and remembered |
| **Who writes it** | Data engineers, ETL, business systems | The agent itself, at runtime |
| **When it changes** | When business data changes (orders, tickets, KB articles) | Every time the agent runs |
| **Node shapes** | ⬤ Circle | ◆ Diamond |
| **Colour palette** | Cool blues and greens | Warm oranges and reds |
| **Node count (this app)** | 23 | 14 |
| **Edge count (this app)** | 29 | 32 (+13 cross-layer) |
""")

        st.markdown("---")
        st.markdown("### Domain layer — 10 node types")
        st.caption("Click any card to expand details and teaching notes.")
        domain_types = [k for k, v in NODE_CATALOG.items() if v["layer"] == "domain"]
        for ntype in domain_types:
            _render_node_card(ntype, NODE_CATALOG[ntype])

        st.markdown("---")
        st.markdown("### Operational layer — 5 node types")
        st.caption("Each type powers one or more of the 6 runtime functions.")
        op_types = [k for k, v in NODE_CATALOG.items() if v["layer"] == "operational"]
        for ntype in op_types:
            _render_node_card(ntype, NODE_CATALOG[ntype], expanded=True)

        st.markdown("---")
        st.markdown("### Cross-layer edges — the bridges")
        st.markdown(
            f"There are **{len(get_cross_layer_edges(G_full))} cross-layer edges** in this graph. "
            "Every one is a bridge from an agent action to a real-world fact."
        )

        header = "| Operational node | Relation | Domain node | What it means |\n|---|---|---|---|\n"
        rows = "".join(
            f"| `{op}` | `{rel}` | `{dom}` | {meaning} |\n"
            for op, rel, dom, meaning in CROSS_LAYER_PATTERNS
        )
        st.markdown(header + rows)

    # ── Tab 2: Runtime Functions ───────────────────────────────────────────────
    with tab_functions:
        st.markdown("### The 6 runtime functions — overview")
        fig2 = build_runtime_functions_fig()
        st.plotly_chart(fig2, use_container_width=True)

        st.markdown("---")
        st.markdown("### Drill into a function")
        st.caption("Select a function to see the node type that implements it, the article quote, and an example from our scenario.")

        fn_options = {
            f"F{n}: {info['name']}": n
            for n, info in RUNTIME_FUNCTIONS.items()
        }
        selected_label = st.radio(
            "Select runtime function",
            list(fn_options.keys()),
            horizontal=True,
            key="m02_fn_select",
        )
        fn_num = fn_options[selected_label]
        fn_info = RUNTIME_FUNCTIONS[fn_num]

        # Find the operational node type(s) for this function
        fn_node_types = [
            ntype for ntype, cat in NODE_CATALOG.items()
            if fn_num in cat.get("runtime_functions", [])
        ]

        col_l, col_r = st.columns([1, 1])
        with col_l:
            st.markdown(
                f'<div class="function-card" style="border-color:{fn_info["color"]};'
                f'background:{fn_info["color"]}18">'
                f'<div style="font-size:28px">{fn_info["emoji"]}</div>'
                f'<div style="font-size:18px;font-weight:bold;color:{fn_info["color"]}">'
                f'Function {fn_num}: {fn_info["name"]}</div>'
                f'<div style="margin:8px 0;font-size:14px">{fn_info["tagline"]}</div>'
                f'<div style="border-top:1px solid {fn_info["color"]}44;padding-top:8px;'
                f'font-size:12px;color:#555;font-style:italic">'
                f'"{fn_info["article_quote"]}"<br>— Sergey Vasiliev</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        with col_r:
            for ntype in fn_node_types:
                cat = NODE_CATALOG[ntype]
                st.markdown(
                    f'<div style="border:2px solid {cat["color"]};border-radius:8px;'
                    f'padding:12px;margin:6px 0">'
                    f'<div style="font-weight:bold;color:{cat["color"]}">'
                    f'{cat["shape"]} Node type: <code>{ntype}</code></div>'
                    f'<div style="font-size:13px;margin:6px 0">{cat["role"]}</div>'
                    f'<div style="font-size:12px;color:#555"><b>Example:</b> {cat["example"]}</div>'
                    f'<div style="font-size:12px;color:#555;margin-top:4px">'
                    f'<b>Key props:</b> <code>{"</code>, <code>".join(cat["key_props"])}</code></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            if not fn_node_types:
                st.info("No dedicated node type — this function is a property of the graph structure.")

        # Show teaching note from the example operational node for this function
        st.markdown("#### What this looks like in our scenario")
        for ntype in fn_node_types:
            example_nodes = get_nodes_by_type(G_full, ntype)
            if example_nodes:
                # Show the first example node in detail
                ex = example_nodes[0]
                props = ex.get("properties", {})
                note = props.get("_teaching_note", "")
                st.markdown(
                    f'<div class="teaching-note">'
                    f'<b>{ex.get("label", ex["id"])}</b><br>'
                    + "".join(
                        f'<span style="color:#555">{k}: <b>{v}</b></span><br>'
                        for k, v in list(props.items())[:5]
                        if not k.startswith("_")
                    )
                    + (f'<div style="margin-top:6px">💡 {note}</div>' if note else "")
                    + f'</div>',
                    unsafe_allow_html=True,
                )

        # Show the function's nodes highlighted in graph
        st.markdown("#### Highlighted in the graph")
        highlight_ids = [
            n["id"] for ntype in fn_node_types
            for n in get_nodes_by_type(G_full, ntype)
        ]
        # Also include the domain nodes they cite/connect to
        extra_highlight = []
        for nid in highlight_ids:
            for _, dst, attrs in G_full.out_edges(nid, data=True):
                if G_full.nodes[dst].get("_layer") == "domain":
                    extra_highlight.append(dst)

        html = build_pyvis(
            G_full,
            height="460px",
            highlight_nodes=highlight_ids,
            dim_nodes=[
                n for n in G_full.nodes
                if n not in highlight_ids and n not in extra_highlight
            ],
            show_teaching_notes=True,
        )
        components.html(html, height=480)
        st.caption(
            f"Highlighted (gold border): {len(highlight_ids)} {', '.join(fn_node_types)} node(s). "
            "Dimmed: unrelated nodes. Hover for teaching notes."
        )

    # ── Tab 3: Graph Explorer ──────────────────────────────────────────────────
    with tab_explorer:
        st.markdown("### Explore the graph by layer")

        col_ctrl, col_stat = st.columns([1, 2])
        with col_ctrl:
            view_mode = st.radio(
                "View",
                ["Domain layer only", "Operational layer only", "Full combined graph"],
                index=2,
                key="m02_view",
            )
            show_notes_exp = st.checkbox("Show teaching notes", value=False, key="m02_notes")

        if view_mode == "Domain layer only":
            G_render = G_domain
            layer_filter = ["domain"]
        elif view_mode == "Operational layer only":
            G_render = filter_graph(G_full, show_layers=["operational"])
        else:
            G_render = G_full
            layer_filter = None

        # Type filter
        with col_ctrl:
            available_types = sorted({d.get("type") for _, d in G_render.nodes(data=True)})
            chosen_types = st.multiselect(
                "Filter node types",
                available_types,
                default=[],
                key="m02_types",
            )
            if chosen_types:
                G_render = filter_graph(G_render, show_types=chosen_types)

        with col_stat:
            from collections import Counter
            type_counts = Counter(
                d.get("type", "?") for _, d in G_render.nodes(data=True)
            )
            layer_counts = Counter(
                d.get("_layer", "?") for _, d in G_render.nodes(data=True)
            )
            edge_layer_counts = Counter(
                d.get("_layer", "?") for _, _, d in G_render.edges(data=True)
            )

            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.metric("Nodes", G_render.number_of_nodes())
                st.metric("Domain nodes", layer_counts.get("domain", 0))
            with col_b:
                st.metric("Edges", G_render.number_of_edges())
                st.metric("Operational nodes", layer_counts.get("operational", 0))
            with col_c:
                st.metric("Node types", len(type_counts))
                st.metric("Cross-layer edges", edge_layer_counts.get("cross", 0))

            # Type breakdown chips
            for ntype, count in sorted(type_counts.items()):
                chip_color = NODE_COLORS.get(ntype, "#888")
                shape = "◆" if ntype in OPERATIONAL_NODE_COLORS else "⬤"
                st.markdown(
                    f'<span style="background:{chip_color};color:white;'
                    f'padding:2px 9px;border-radius:10px;font-size:11px;'
                    f'margin:2px;display:inline-block">{shape} {ntype} ({count})</span>',
                    unsafe_allow_html=True,
                )

        html = build_pyvis(G_render, height="500px", show_teaching_notes=show_notes_exp)
        components.html(html, height=520)

        caption_parts = [
            "⬤ Circles = domain nodes",
            "◆ Diamonds = operational nodes",
            "Blue edges = cross-layer bridges",
            "Hover nodes for details",
        ]
        if view_mode != "Domain layer only":
            st.caption(" · ".join(caption_parts))
        else:
            st.caption("⬤ Domain entities only. All circles. Hover for properties.")

    # ── Tab 4: Code ────────────────────────────────────────────────────────────
    with tab_code:
        st.markdown("### The `_layer` attribute — how the two layers merge")
        st.code("""\
from shared.graph_utils import build_nx_graph

G = build_nx_graph(include_operational=True)

# Every node has a _layer attribute: 'domain' or 'operational'
for node_id, attrs in list(G.nodes(data=True))[:4]:
    print(f"{node_id}: _layer={attrs['_layer']}, type={attrs['type']}")

# Output:
# C-12345:  _layer=domain,      type=Customer
# P-MBA13M5: _layer=domain,     type=Product
# AT-001:   _layer=operational,  type=AgentTask
# EV-001:   _layer=operational,  type=Evidence
""", language="python")

        st.markdown("### Query nodes by layer")
        st.code("""\
# All domain nodes
domain_nodes = [
    (nid, d["type"], d.get("label",""))
    for nid, d in G.nodes(data=True)
    if d.get("_layer") == "domain"
]
print(f"Domain nodes: {len(domain_nodes)}")  # 23

# All operational nodes
op_nodes = [
    (nid, d["type"], d.get("label",""))
    for nid, d in G.nodes(data=True)
    if d.get("_layer") == "operational"
]
print(f"Operational nodes: {len(op_nodes)}")  # 14

# Cross-layer edges — the bridges
cross_edges = [
    (src, dst, attrs["relation"])
    for src, dst, attrs in G.edges(data=True)
    if attrs.get("_layer") == "cross"
]
print(f"Cross-layer edges: {len(cross_edges)}")  # 13
""", language="python")

        st.markdown("### Query operational nodes by type")
        st.code("""\
from shared.graph_utils import get_nodes_by_type

# All AgentTask nodes with their status
tasks = get_nodes_by_type(G, "AgentTask")
for task in tasks:
    props = task["properties"]
    print(f"{task['id']}: {props['status']} in {props['duration_seconds']}s")
# → AT-001: RESOLVED in 105s

# All Evidence nodes with confidence scores
evidence = get_nodes_by_type(G, "Evidence")
for ev in sorted(evidence, key=lambda e: e["properties"]["confidence"], reverse=True):
    props = ev["properties"]
    print(f"{ev['id']}: confidence={props['confidence']} | source={props['source_id']}")
# → EV-002: confidence=1.0  | source=W-C02XYZ
# → EV-003: confidence=1.0  | source=T-7001
# → EV-001: confidence=0.95 | source=KB-2026-0412
# → EV-004: confidence=0.8  | source=WEB-S001
""", language="python")

        st.markdown("### Inspect a PolicyRule node — rules as data")
        st.code("""\
# PolicyRules are just nodes — readable, queryable, updateable
rules = get_nodes_by_type(G, "PolicyRule")
for rule in rules:
    p = rule["properties"]
    print(f"\\n{rule['id']}: {p['name']} (priority {p['priority']}, v{p['version']})")
    print(f"  condition:     {p['condition']}")
    print(f"  tool_sequence: {p.get('tool_sequence', p.get('required_actions'))}")
    print(f"  rationale:     {p['rationale'][:60]}...")

# Output:
# PR-001: Battery Issue KB-First Routing (priority 1, v2.1)
#   condition:     ticket.category == 'Battery' AND product.type == 'MacBook'
#   tool_sequence: ['CustomerLookup', 'KBSearch', 'WarrantyCheck']
#   rationale:     Battery issues on Apple Silicon MacBooks frequently have...

# PR-002: Gold Tier Proactive Service (priority 2, v1.4)
#   condition:     customer.tier == 'Gold'
#   tool_sequence: ['WarrantyCheck']
#   rationale:     Gold tier customers have higher LTV and churn sensitivity...

# PR-003: Low Confidence Escalation (priority 0, v3.0)
#   condition:     max(decision.confidence) < 0.70
#   tool_sequence: []  →  route_to_human_agent
""", language="python")

        st.markdown("### Read the `_teaching_note` from operational nodes")
        st.code("""\
# Teaching notes are stored in the properties dict of each operational node
for nid, attrs in G.nodes(data=True):
    note = attrs.get("properties", {}).get("_teaching_note")
    if note:
        print(f"[{attrs['type']}] {nid}:")
        print(f"  {note[:80]}...")

# Output:
# [AgentTask] AT-001:
#   State Management (Function 1): task status is queryable from the graph...
# [Evidence] EV-001:
#   Evidence Grounding (Function 3): every decision traces back to a source...
# [Decision] DEC-001:
#   Decision Traceability (Function 6): confidence flows from the evidence...
# [PolicyRule] PR-001:
#   Tool Routing (Function 4): the sequence CustomerLookup → KBSearch...
# [MemorySlot] MEM-001:
#   Memory Structure (Function 2): this is not a flat chat summary...
""", language="python")

    # ── Tab 5: Quiz ─────────────────────────────────────────────────────────────
    with tab_quiz:
        st.markdown("### Test your understanding")
        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i + 1}. {q['q']}**")
            choice = st.radio(
                "", q["options"],
                key=f"m02_q{i}", index=None,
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
