"""
02 — The Applied Knowledge Graph
=================================
An interactive teaching tool showing how a Knowledge Graph evolves from
a domain description into runtime operational infrastructure for AI agents.

Based on: https://sergeyvasiliev.substack.com/p/the-applied-knowledge-graph-as-the

Run:  streamlit run 02-applied-knowledge-graph/app.py
"""
import streamlit as st

st.set_page_config(
    page_title="The Applied Knowledge Graph",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_bar="expanded",
)

# ── Placeholder ────────────────────────────────────────────────────────────────
st.title("⚙️ The Applied Knowledge Graph")
st.markdown(
    "#### How a KG becomes the runtime brain of an AI agent\n"
    "_Based on: [Sergey Vasiliev — The Applied Knowledge Graph as Runtime Infrastructure for AI Agents]"
    "(https://sergeyvasiliev.substack.com/p/the-applied-knowledge-graph-as-the)_"
)
st.info("🚧 **Under construction.** Modules are being built. Check back soon.")

st.markdown("""
### Planned modules

| Module | Title | Concepts covered |
|---|---|---|
| m01 | Descriptive vs Applied KG | The core pivot — same domain, operational layer added |
| m02 | AKG Architecture | Two-layer model: Domain nodes + Operational nodes |
| m03 | State & Memory | Runtime Functions 1 & 2 |
| m04 | Evidence Grounding | Runtime Function 3 — decisions linked to sources |
| m05 | Tool Routing & Policy | Runtime Functions 4 & 5 |
| m06 | Decision Traceability | Runtime Function 6 — full audit trail |
| m07 | End-to-End Agent Demo | Live agent that reads/writes the AKG |

**Prerequisite:** [The Semantic Stack](../01-semantic-stack/README.md) — or working knowledge of Knowledge Graphs.
""")
