"""
03 — Knowledge Graph Concepts
==============================
Interactive teaching tool walking through every semantic layer
that transforms fragmented enterprise data into an answerable
Knowledge Graph — using John's insurance coverage question as
the thread throughout.

Based on: "Knowledge Graph" presentation deck
          https://docs.google.com/presentation/d/1Mdt9ypfWDhRQ-0gghPNjms824MBpIX2ecxSXfnSqqms

Run:  streamlit run 03-knowledge-graph-concepts/app.py
"""
import streamlit as st
from shared.styles import css, MODULE_INFO

st.set_page_config(
    page_title="Knowledge Graph Concepts",
    page_icon="🕸️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = {
    "🏠 Home":                              "home",
    "🧩  Module 1: The Problem":            "m01",
    "📖  Module 2: Shared Vocabulary":      "m02",
    "🌳  Module 3: Taxonomy":               "m03",
    "🔺  Module 4: RDF Triples":            "m04",
    "🦉  Module 5: OWL Inference":          "m05",
    "🛡️  Module 6: SHACL Validation":      "m06",
    "🕸️  Module 7: Complete Knowledge Graph": "m07",
}


def render_home():
    st.markdown(css(), unsafe_allow_html=True)
    st.title("🕸️ Knowledge Graph Concepts")
    st.markdown(
        "#### From fragmented data silos to a unified, answerable Knowledge Graph\n"
        "_Following John's question: **\"Will my insurance cover Metformin?\"**_"
    )
    st.markdown("---")

    # The driving question
    st.info(
        "**The scenario:** John visits City General Hospital. He is diagnosed with "
        "**Type 2 Diabetes** and prescribed **Metformin**. He asks his insurance company: "
        "*\"Will my policy cover this medication?\"*\n\n"
        "The hospital calls him a **Patient**. The insurer calls him a **Member**. "
        "Their systems cannot find each other. The question goes unanswered.\n\n"
        "This course builds — layer by layer — the semantic infrastructure that makes "
        "that question answerable."
    )

    st.markdown("---")
    st.markdown("### The seven layers")

    layer_descriptions = {
        1: "Two siloed systems — same person, different terms. AI alone cannot bridge this gap.",
        2: "Map Patient/Member → Person. Align terminology across systems before anything else.",
        3: "Type2Diabetes → Diabetes → MedicalCondition. Classification enables inference.",
        4: "Subject–Predicate–Object. Every fact is a triple. The graph is built statement by statement.",
        5: "OWL lets the system infer what is not explicitly stored. Without it, coverage fails.",
        6: "SHACL shapes enforce data quality. Bad data in = wrong answers out.",
        7: "All layers combined: a SPARQL traversal answers John's question in one query.",
    }

    for mod_num, info in MODULE_INFO.items():
        st.markdown(
            f'<div style="border-left:4px solid {info["color"]};padding:8px 14px;'
            f'margin:5px 0;border-radius:0 6px 6px 0;background:#f8f9fa">'
            f'<b>{info["emoji"]} Module {mod_num}: {info["name"]}</b>'
            f'<span style="color:#555;font-size:13px"> — {layer_descriptions[mod_num]}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### The semantic stack")
        st.markdown("""
```
Knowledge Graph      ← Module 7
      │
 SHACL Validation    ← Module 6
      │
 OWL Inference       ← Module 5
      │
  RDF Triples        ← Module 4
      │
   Taxonomy          ← Module 3
      │
Shared Vocabulary    ← Module 2
      │
   Raw Data          ← Module 1 (the problem)
```
Each layer builds on the one below.
Skip any layer and the system breaks in a specific, predictable way.
        """)
    with col2:
        st.markdown("### Technologies used")
        st.markdown("""
| Tool | Role |
|---|---|
| `rdflib` | Parse Turtle, run SPARQL queries |
| `owlrl` | Apply OWL-RL closure (materialise inferences) |
| `pyshacl` | Run SHACL shapes against data graphs |
| `networkx` + `pyvis` | Interactive graph visualisation |
| `plotly` | Hierarchy diagrams and charts |
| `streamlit` | Interactive teaching UI |

**Data format:** Turtle (`.ttl`) — W3C standard for RDF/OWL/SHACL
**Domain:** Healthcare — John, Alice, Bob + their conditions, medications, and policies
        """)

    st.markdown("---")
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.info("**🖥️ Streamlit App**\nThis app — navigate via sidebar.")
    with col_b:
        st.info("**📓 Notebooks**\n`notebooks/` — one notebook per module.")
    with col_c:
        st.info("**🐍 Scripts**\n`scripts/` — standalone terminal scripts.")


def main():
    with st.sidebar:
        st.markdown("## 🕸️ KG Concepts")
        st.markdown("_Building the semantic foundation_")
        st.markdown("---")
        selection = st.radio("Navigate", list(PAGES.keys()), index=0)
        st.markdown("---")
        st.markdown("**Domain:** Healthcare")
        st.markdown("**Question:** Will John's insurance cover Metformin?")
        st.markdown("---")
        st.markdown("**Project 1 →** The Semantic Stack")
        st.caption("`streamlit run 01-semantic-stack/app.py`")
        st.markdown("**Project 2 →** Applied Knowledge Graph")
        st.caption("`streamlit run 02-applied-knowledge-graph/app.py`")

    page = PAGES[selection]

    if page == "home":
        render_home()
    elif page == "m01":
        from modules.m01_the_problem import render
        render()
    elif page == "m02":
        from modules.m02_shared_vocabulary import render
        render()
    elif page == "m03":
        from modules.m03_taxonomy import render
        render()
    elif page == "m04":
        from modules.m04_rdf_triples import render
        render()
    elif page == "m05":
        from modules.m05_owl_inference import render
        render()
    elif page == "m06":
        from modules.m06_shacl_validation import render
        render()
    elif page == "m07":
        from modules.m07_complete_kg import render
        render()


if __name__ == "__main__":
    main()
