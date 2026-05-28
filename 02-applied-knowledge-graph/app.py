"""
02 — The Applied Knowledge Graph
=================================
An interactive teaching tool showing how a Knowledge Graph evolves from
a domain description into runtime operational infrastructure for AI agents.

Based on: https://sergeyvasiliev.substack.com/p/the-applied-knowledge-graph-as-the

Run:  streamlit run 02-applied-knowledge-graph/app.py
"""
import streamlit as st
from shared.styles import css, MODULE_INFO
from shared.graph_utils import build_nx_graph
from shared.akg_utils import build_two_layer_diagram, build_runtime_functions_fig

st.set_page_config(
    page_title="The Applied Knowledge Graph",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = {
    "🏠 Home":                          "home",
    "🔄  Module 1: Descriptive vs Applied KG": "m01",
    "🏗️  Module 2: AKG Architecture":   "m02",
    "⚙️  Module 3: State & Memory":     "m03",
    "🔍  Module 4: Evidence Grounding": "m04",
    "🔀  Module 5: Tool Routing & Policy": "m05",
    "🔎  Module 6: Decision Traceability": "m06",
    "🤖  Module 7: End-to-End Agent Demo": "m07",
}

_COMING_SOON: set[str] = set()  # all modules complete


def render_home():
    st.markdown(css(), unsafe_allow_html=True)
    st.title("⚙️ The Applied Knowledge Graph")
    st.markdown(
        "#### How a KG becomes the runtime brain of an AI agent\n"
        "_Based on: [Sergey Vasiliev — The Applied Knowledge Graph as Runtime "
        "Infrastructure for AI Agents]"
        "(https://sergeyvasiliev.substack.com/p/the-applied-knowledge-graph-as-the)_"
    )
    st.markdown(
        "> **Prerequisite:** [The Semantic Stack](../01-semantic-stack/README.md) "
        "— or working knowledge of Knowledge Graphs."
    )
    st.markdown("---")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("### The two-layer model")
        fig = build_two_layer_diagram()
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("### 6 Runtime Functions")
        fig2 = build_runtime_functions_fig()
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    st.markdown("### The core argument")
    st.error(
        "> *\"A Knowledge Graph stops being a data asset and becomes operational "
        "infrastructure the moment it models what an agent is doing, deciding, and why "
        "— not just what exists in the domain.\"*\n\n"
        "**Sergey Vasiliev**, The Applied Knowledge Graph as Runtime Infrastructure for AI Agents"
    )

    st.markdown("---")
    st.markdown("### Modules")
    for mod_num, info in MODULE_INFO.items():
        status = "🚧 Coming soon" if f"m{mod_num:02d}" in _COMING_SOON else "✅ Ready"
        fns = info.get("runtime_functions", [])
        fn_str = f" · Functions {', '.join(str(f) for f in fns)}" if fns else ""
        st.markdown(
            f'<div style="border-left:4px solid {info["color"]};padding:8px 14px;'
            f'margin:5px 0;border-radius:0 6px 6px 0;background:#f8f9fa">'
            f'<b>{info["emoji"]} Module {mod_num}: {info["name"]}</b>'
            f'<span style="color:#888;font-size:12px"> — {info["tagline"]}{fn_str}</span>'
            f'<span style="float:right;font-size:12px;color:#666">{status}</span></div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown("### Domain used throughout")
    G = build_nx_graph(include_operational=True)
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("""
**Same MacBook e-commerce domain as Project 01:**
- Customers: Sanjeev Mohan (Gold), Alice Chen (Silver), Bob Smith (Standard)
- Products: MacBook Air 13" M5, MacBook Air 15" M4, MacBook Pro 14"
- Orders, Addresses, Warranties, Returns, Support Tickets, KB Articles
""")
    with col_b:
        st.markdown(f"""
**Extended with the operational layer:**
- `AgentTask` — task AT-001: resolved Sanjeev's battery complaint
- `Evidence` — 4 evidence nodes gathered during the run
- `Decision` — 3 decisions made (update, warranty, return window)
- `PolicyRule` — 3 routing/escalation rules
- `MemorySlot` — 3 memory slots (2 used, 1 stored after the run)

**Combined graph: {G.number_of_nodes()} nodes · {G.number_of_edges()} edges**
""")

    st.markdown("---")
    col_x, col_y, col_z = st.columns(3)
    with col_x:
        st.info("**🖥️ Streamlit App**\nNavigate with the sidebar. Each module has Concept, Graph, Compare, Code, and Quiz tabs.")
    with col_y:
        st.info("**📓 Notebooks**\n`notebooks/` — one notebook per module (coming soon).")
    with col_z:
        st.info("**🐍 Scripts**\n`scripts/` — standalone Python scripts per module (coming soon).")


def render_coming_soon(module_key: str):
    mod_num = int(module_key[1:])
    info = MODULE_INFO.get(mod_num, {})
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{info.get("color","#555")}">'
        f'{info.get("emoji","⚙️")} Module {mod_num} — <b>{info.get("name","")}</b>: '
        f'{info.get("tagline","")}</div>',
        unsafe_allow_html=True,
    )
    st.info("🚧 **Coming soon.** This module is being built. Check back after Module 1 is complete.")


def main():
    with st.sidebar:
        st.markdown("## ⚙️ Applied KG")
        st.markdown("_Runtime Infrastructure for AI Agents_")
        st.markdown("---")
        selection = st.radio("Navigate", list(PAGES.keys()), index=0)
        st.markdown("---")
        st.markdown("**Domain:** MacBook E-Commerce")
        st.markdown("**AI:** OpenAI GPT-4o-mini")
        st.caption("Set OPENAI_API_KEY in .env for Module 7 live agent demo")
        st.markdown("---")
        st.markdown("**Project 1 →** The Semantic Stack")
        st.caption("`streamlit run 01-semantic-stack/app.py`")

    page = PAGES[selection]

    if page == "home":
        render_home()
    elif page == "m01":
        from modules.m01_descriptive_vs_applied import render
        render()
    elif page == "m02":
        from modules.m02_akg_architecture import render
        render()
    elif page == "m03":
        from modules.m03_state_and_memory import render
        render()
    elif page == "m04":
        from modules.m04_evidence_grounding import render
        render()
    elif page == "m05":
        from modules.m05_tool_routing_policy import render
        render()
    elif page == "m06":
        from modules.m06_decision_traceability import render
        render()
    elif page == "m07":
        from modules.m07_agent_demo import render
        render()
    elif page in _COMING_SOON:
        render_coming_soon(page)


if __name__ == "__main__":
    main()
