import streamlit as st
from shared.styles import css, LAYER_INFO
from shared.stack_diagram import build_stack_figure, build_ecl_flow

st.set_page_config(
    page_title="The Semantic Stack",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = {
    "🏠 Home — The Semantic Stack":   "home",
    "🏷️  Layer 1: Metadata":           "m01",
    "💬  Layer 2: Semantics":          "m02",
    "🌳  Layer 3: Taxonomy":           "m03",
    "🔗  Layer 4: Ontology":           "m04",
    "🕸️  Layer 5: Knowledge Graph":    "m05",
    "🧠  Layer 6: Context":            "m06",
    "🔄  Integrated Demo":             "m07",
}


def render_home():
    st.markdown(css(), unsafe_allow_html=True)
    st.title("🧠 The Semantic Stack")
    st.markdown(
        "#### From Metadata to Context — an end-to-end interactive guide\n"
        "_Based on: [FAQ on Metadata, Semantics, Taxonomy, Ontology, Knowledge Graphs, and Context]"
        "(https://sanjmo.medium.com/faq-on-metadata-semantics-taxonomy-ontology-knowledge-graphs-and-context-c4a53bfda395)_"
    )
    st.markdown("---")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("### The 6-layer stack")
        fig = build_stack_figure()
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("### What each layer does")
        for layer_num, info in LAYER_INFO.items():
            st.markdown(
                f'<div style="border-left:4px solid {info["color"]};padding:8px 14px;'
                f'margin:6px 0;border-radius:0 6px 6px 0;background:#f8f9fa">'
                f'<b>{info["emoji"]} Layer {layer_num}: {info["name"]}</b><br>'
                f'<span style="color:#666;font-size:13px">{info["tagline"]}</span></div>',
                unsafe_allow_html=True,
            )

    st.markdown("---")
    st.markdown("### The ECL Pattern — how context is assembled at runtime")
    fig2 = build_ecl_flow()
    st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    st.error(
        "### The core argument\n"
        "> *\"If we do not fix the semantic problem now, AI will not solve our consistency problem — "
        "it will **scale** it.\"*\n\n"
        "Human users reconcile three different revenue numbers through conversation. "
        "AI agents cannot — they process orders of magnitude more requests with no ability to clarify. "
        "The semantic stack is what makes AI agents trustworthy at scale."
    )

    st.markdown("---")
    st.markdown("### How to use this guide")
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.info("**🖥️ Streamlit App**\nNavigate using the sidebar. Each layer has Concept, Demo, Code, and Quiz tabs.")
    with col_b:
        st.info("**📓 Jupyter Notebooks**\nRun `python create_notebooks.py` to generate one notebook per layer.")
    with col_c:
        st.info("**🐍 Standalone Scripts**\nRun `python scripts/01_metadata.py` through `06_context.py` independently.")

    st.markdown("---")
    st.markdown("### Domain used throughout")
    st.markdown("""
All 6 layers use a consistent **MacBook e-commerce** domain:
- Customers: Sanjeev Mohan, Alice Chen, Bob Smith
- Products: MacBook Air 13" M5, MacBook Air 15" M4, MacBook Pro 14" M4 Pro
- Orders, Addresses, Warranties, Returns, and Support Tickets

This lets you see exactly how each layer builds on the previous one.
    """)


def main():
    with st.sidebar:
        st.markdown("## 🧠 Semantic Stack")
        st.markdown("_Interactive Learning Guide_")
        st.markdown("---")
        selection = st.radio("Navigate", list(PAGES.keys()), index=0)
        st.markdown("---")
        st.markdown("**Domain:** MacBook E-Commerce")
        st.markdown("**AI:** OpenAI GPT-4o-mini")
        st.caption("Set OPENAI_API_KEY in .env for Layer 6 live demo")

    page = PAGES[selection]

    if page == "home":
        render_home()
    elif page == "m01":
        from modules.m01_metadata import render; render()
    elif page == "m02":
        from modules.m02_semantics import render; render()
    elif page == "m03":
        from modules.m03_taxonomy import render; render()
    elif page == "m04":
        from modules.m04_ontology import render; render()
    elif page == "m05":
        from modules.m05_knowledge_graph import render; render()
    elif page == "m06":
        from modules.m06_context import render; render()
    elif page == "m07":
        from modules.m07_integrated import render; render()


if __name__ == "__main__":
    main()
