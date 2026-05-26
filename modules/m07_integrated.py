import streamlit as st
import streamlit.components.v1 as components
from shared.styles import css, LAYER_INFO
from shared.graph_utils import load_graph_data, build_nx_graph, build_pyvis

_SCENARIO = """
**Scenario:** Sanjeev Mohan calls customer support.
*"My MacBook Air M5 keeps dying in 4 hours. I bought it 8 days ago."*

Watch each layer of the semantic stack contribute to the agent's response.
"""

LAYER_CONTRIBUTIONS = {
    1: {
        "title": "Layer 1 — Metadata",
        "what": "The agent locates the `macbook_sales` table (certified, freshness < 1 hour, steward: Alice Chen).",
        "finds": "Table: `macbook_sales` | Last updated: 2026-05-25 06:00 | Certification: CERTIFIED",
        "without": "Agent wastes time searching across 40 tables, cannot assess data quality.",
    },
    2: {
        "title": "Layer 2 — Semantics",
        "what": "The agent looks up 'Delivered Sale' — confirming the order counts as revenue-recognised (>30d window not yet reached).",
        "finds": "Term: 'Delivered Sale' = status=DELIVERED AND return_flag=FALSE. Order #99887 qualifies.",
        "without": "Agent cannot determine if the order is within the return window — different teams use different definitions.",
    },
    3: {
        "title": "Layer 3 — Taxonomy",
        "what": "The agent classifies the device as Electronics > Laptops > Apple > MacBook Air to pull relevant KB articles.",
        "finds": "Category path: Electronics → Computers → Laptops → Apple → MacBook → MacBook Air",
        "without": "Agent searches for 'MacBook Air' literally — misses articles filed under 'MacBook' or 'Apple Laptop'.",
    },
    4: {
        "title": "Layer 4 — Ontology",
        "what": "The agent knows: Customer places Order → contains Product → covered_by Warranty. It knows to check warranty.",
        "finds": "Ontology rule: Product covered_by Warranty; Warranty owned_by Customer → pull warranty details for this customer.",
        "without": "Agent treats warranty as unrelated — doesn't know it's connected to this customer and product.",
    },
    5: {
        "title": "Layer 5 — Knowledge Graph",
        "what": "Multi-hop query: C-12345 → O-99887 → P-MBA13M5 → W-C02XYZ. Fetches real warranty data in one traversal.",
        "finds": "Sanjeev → Order #99887 → MacBook Air C02XYZ123 → AppleCare+ active until 2029-05-17",
        "without": "Three separate SQL queries with JOINs; risk of mismatched data if any table is stale.",
    },
    6: {
        "title": "Layer 6 — Context",
        "what": "Agent assembles: purchase history + warranty + open ticket T-7001 + KB-2026-0412 (known battery bug) + product docs.",
        "finds": "Known issue: macOS 15.3.1 battery drain bug. Fix: update to 15.3.2. Warranty valid → service covered if needed.",
        "without": "Agent gives generic answer: 'try restarting.' Cannot connect the software KB to this specific customer's situation.",
    },
}

FINAL_RESPONSE = """
Hi Sanjeev! Great news — your MacBook Air M5 is protected by AppleCare+ until May 2029.

**Root cause identified:** This is a known issue with macOS 15.3.1 (KB-2026-0412) that causes
increased battery drain on M5 MacBook Air models. Apple released the fix in **macOS 15.3.2**
on May 20, 2026.

**What to do:**
1. Apple menu → System Settings → General → Software Update → Install macOS 15.3.2
2. After updating, battery life should return to the rated 18 hours

If the issue persists after the update, your AppleCare+ covers battery service at no additional cost.

Your order is also within the 14-day return window if you'd prefer a replacement — Order #99887,
placed May 17, 2026.

Is there anything else I can help with?
"""


def render():
    st.markdown(css(), unsafe_allow_html=True)
    st.title("🔄 Integrated Demo — All 6 Layers in Action")
    st.markdown(_SCENARIO)

    data = load_graph_data()
    G = build_nx_graph(data)

    step = st.slider("Step through the layers (1 = Metadata, 6 = Context)", 1, 6, 1)

    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.markdown("### The Semantic Stack")
        for layer_num in range(6, 0, -1):
            info = LAYER_INFO[layer_num]
            if layer_num == step:
                bg = info["color"]
                border = "3px solid white"
                scale = "font-size:15px;font-weight:bold"
            elif layer_num < step:
                bg = info["color"] + "99"
                border = "none"
                scale = "font-size:13px"
            else:
                bg = "#555"
                border = "none"
                scale = "font-size:13px;opacity:0.5"

            st.markdown(
                f'<div style="background:{bg};border:{border};border-radius:6px;'
                f'padding:10px 16px;margin:3px 0;color:white;{scale}">'
                f'{info["emoji"]} Layer {layer_num}: {info["name"]}</div>',
                unsafe_allow_html=True,
            )

    with col_right:
        contrib = LAYER_CONTRIBUTIONS[step]
        st.markdown(f"### {contrib['title']}")
        st.markdown(f"**What this layer contributes:**\n\n{contrib['what']}")
        st.success(f"**Data retrieved:** {contrib['finds']}")
        st.warning(f"**Without this layer:** {contrib['without']}")

    if step >= 5:
        st.markdown("---")
        st.markdown("### Knowledge Graph traversal path for this scenario")
        path_nodes = ["C-12345", "O-99887", "P-MBA13M5", "W-C02XYZ"]
        html = build_pyvis(G, highlight_nodes=path_nodes, height="400px")
        components.html(html, height=420)
        st.caption("Highlighted path: Sanjeev → Order #99887 → MacBook Air → AppleCare+ Warranty")

    if step == 6:
        st.markdown("---")
        st.markdown("### Final AI Agent Response (all 6 layers assembled)")
        st.markdown(
            f'<div style="background:#0d1117;border:1px solid #30363d;border-radius:8px;'
            f'padding:20px;color:#c9d1d9;font-size:14px;line-height:1.6">{FINAL_RESPONSE}</div>',
            unsafe_allow_html=True,
        )
        st.success("All 6 layers contributed. The response is specific, accurate, and proactive — not generic.")

    st.markdown("---")
    st.markdown("### Key insight from the article")
    st.error(
        '> *"If we do not fix the semantic problem now, AI will not solve our consistency problem — '
        'it will scale it."*\n\n'
        'Each layer in the stack prevents a specific class of failure. Skip any layer and '
        'the agent confidently delivers wrong answers at scale.'
    )
