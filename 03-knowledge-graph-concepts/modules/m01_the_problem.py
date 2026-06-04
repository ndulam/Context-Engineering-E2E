"""Module 1 — The Problem: Data in Silos"""
import streamlit as st
import plotly.graph_objects as go
import json, os

from shared.styles import css, MODULE_INFO
from shared.rdf_utils import load_vocabulary


def _silo_diagram() -> go.Figure:
    fig = go.Figure()

    # Hospital box
    fig.add_shape(type="rect", x0=0, x1=3.5, y0=1, y1=4,
                  fillcolor="#D6EAF8", line=dict(color="#2471A3", width=2))
    fig.add_annotation(x=1.75, y=3.7, text="<b>City General Hospital</b><br><i>Epic EHR</i>",
                       showarrow=False, font=dict(size=12, color="#1A5276"))

    # Insurance box
    fig.add_shape(type="rect", x0=6.5, x1=10, y0=1, y1=4,
                  fillcolor="#D5F5E3", line=dict(color="#1E8449", width=2))
    fig.add_annotation(x=8.25, y=3.7, text="<b>HealthFirst Insurance</b><br><i>Facets</i>",
                       showarrow=False, font=dict(size=12, color="#145A32"))

    # Hospital terms
    hospital_terms = [("Patient", 2.0), ("Diagnosis", 1.9), ("Drug", 1.8), ("Visit", 1.7)]
    for term, y in hospital_terms:
        fig.add_trace(go.Scatter(x=[1.75], y=[y + (2 - y)],
                                 mode="markers+text",
                                 marker=dict(size=12, color="#2471A3"),
                                 text=[term], textposition="middle right",
                                 textfont=dict(size=11), showlegend=False))

    insurance_terms = [("Member", 2.0), ("Condition", 1.9), ("Prescription", 1.8), ("Claim", 1.7)]
    for term, y in insurance_terms:
        fig.add_trace(go.Scatter(x=[8.25], y=[y + (2 - y)],
                                 mode="markers+text",
                                 marker=dict(size=12, color="#1E8449"),
                                 text=[term], textposition="middle right",
                                 textfont=dict(size=11), showlegend=False))

    # Barrier
    fig.add_shape(type="line", x0=5, x1=5, y0=0.5, y1=4.5,
                  line=dict(color="#E74C3C", width=4, dash="dot"))
    fig.add_annotation(x=5, y=4.8, text="<b>❌ Cannot communicate</b>",
                       showarrow=False, font=dict(size=13, color="#E74C3C"))
    fig.add_annotation(x=5, y=0.2, text="Different terms, no shared meaning",
                       showarrow=False, font=dict(size=11, color="#888"))

    fig.update_layout(
        title=dict(text="The Silo Problem: Two Systems, No Common Language",
                   font=dict(size=15, color="#2C3E50"), x=0.5),
        xaxis=dict(visible=False, range=[-0.5, 11]),
        yaxis=dict(visible=False, range=[-0.2, 5.5]),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        height=320, margin=dict(l=10, r=10, t=50, b=10),
    )
    return fig


def _failed_query_demo(vocab: dict):
    st.markdown("#### 🔍 Cross-System Query: \"Is John's Metformin covered?\"")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            '<div class="violation-card">'
            '<b>Hospital query</b><br>'
            '<code>SELECT * WHERE patient = "John Smith"</code><br>'
            '→ Found: Patient John Smith<br>'
            '→ Diagnosis: Type 2 Diabetes<br>'
            '→ Drug: Metformin 500mg'
            '</div>', unsafe_allow_html=True
        )
    with col2:
        st.markdown(
            '<div class="violation-card">'
            '<b>Insurance query</b><br>'
            '<code>SELECT * WHERE member = "John Smith"</code><br>'
            '→ Looking for "Patient"... <b>not found</b><br>'
            '→ Looking for "Diagnosis"... <b>not found</b><br>'
            '→ <b>Cannot answer the question</b>'
            '</div>', unsafe_allow_html=True
        )
    st.error(
        "**Result:** Query fails. The hospital knows John. The insurer knows John. "
        "But the computers cannot recognise they are talking about the same person — "
        "because one says *Patient* and the other says *Member*."
    )


def render():
    info = MODULE_INFO[1]
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{info["color"]}">'
        f'{info["emoji"]} Module 1 — <b>{info["name"]}</b>: {info["tagline"]}'
        f'</div>', unsafe_allow_html=True
    )

    tab1, tab2, tab3, tab4 = st.tabs(["📋 Concept", "🔍 The Silos", "⚖️ Compare", "🧠 Quiz"])

    with tab1:
        st.markdown("### The problem: data without shared meaning")
        st.markdown("""
John visits **City General Hospital**. The doctor diagnoses him with **Type 2 Diabetes**
and prescribes **Metformin**. John asks his insurance company HealthFirst:
*"Will my policy cover this medication?"*

This should be a simple yes/no query. But it fails — because:
""")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
**City General Hospital (Epic EHR)**
| Their term | Concept |
|---|---|
| Patient | The person |
| Diagnosis | The condition |
| Drug | The medication |
| Visit | The encounter |
""")
        with col2:
            st.markdown("""
**HealthFirst Insurance (Facets)**
| Their term | Concept |
|---|---|
| Member | The person |
| Condition | The condition |
| Prescription | The medication |
| Claim | The encounter |
""")
        st.warning(
            "**Same John. Same disease. Same drug. — But the computers don't know that.**\n\n"
            "Each system was built independently, in isolation, with no shared vocabulary. "
            "The data exists. The answer exists. But it cannot be assembled."
        )
        st.markdown("---")
        st.markdown("### Why AI alone cannot solve this")
        st.markdown("""
A Large Language Model can *guess* that Patient and Member might be the same concept —
but it cannot be *certain*, and it cannot *enforce* that certainty across thousands of
queries per day. Guessing at scale is not governance.

The solution is not a smarter model. The solution is **structured, governed semantics**:

1. **Shared Vocabulary** — agree that Patient, Member, and Covered Party all mean *Person*
2. **Taxonomy** — Type 2 Diabetes *is-a* Diabetes *is-a* Medical Condition
3. **Ontology** — Metformin *treats* Diabetes; Policy *covers* Medication types
4. **RDF Triples** — encode these facts as machine-readable statements
5. **OWL Inference** — derive what is not explicitly stored
6. **SHACL Validation** — enforce data quality so answers remain trustworthy
""")

    with tab2:
        fig = _silo_diagram()
        st.plotly_chart(fig, use_container_width=True)

        vocab = load_vocabulary()
        _failed_query_demo(vocab)

        st.markdown("---")
        st.markdown("#### The two systems")
        col1, col2 = st.columns(2)
        for system_key, col in [("hospital", col1), ("insurance", col2)]:
            sys_data = vocab["source_systems"][system_key]
            with col:
                st.markdown(f"**{sys_data['name']}** ({sys_data['system']})")
                for local_term, info_dict in sys_data["terms"].items():
                    st.markdown(
                        f'<div class="vocab-card">'
                        f'<b>{local_term}</b> — <i>{info_dict["example"]}</i>'
                        f'</div>', unsafe_allow_html=True
                    )

    with tab3:
        st.markdown("### Siloed data vs Knowledge Graph")
        rows = [
            ("Question",                    "Siloed Systems",         "Knowledge Graph"),
            ("─"*30,                        "─"*28,                   "─"*30),
            ("Same person, diff. term",     "Systems cannot join",    "Unified vocabulary maps both"),
            ("Cross-system query",          "Returns empty/wrong",    "Traverses the graph"),
            ("AI + siloed data",            "Scales inconsistency",   "Scales accuracy"),
            ("Terminology change",          "Break all integrations", "Update vocabulary mapping"),
            ("New data source added",       "New ETL pipeline",       "Map to unified vocabulary"),
            ("Audit: who is covered?",      "Report per system",      "Single graph query"),
            ("Answering John's question",   "Fails — unknown 'Drug'", "✅ SPARQL traversal"),
        ]
        st.markdown("")
        for label, silo, kg in rows:
            st.markdown(f"`{label:<30}` | `{silo:<28}` | `{kg}`")

    with tab4:
        st.markdown("### Quiz — Module 1")
        q1 = st.radio(
            "Why does a cross-system query for John's coverage fail in siloed systems?",
            [
                "John's data is not stored in either system",
                "The hospital and insurer use different terms for the same concepts",
                "The insurance system is offline",
                "John has not paid his premium",
            ], index=None
        )
        if q1:
            if "different terms" in q1:
                st.success("✅ Correct! 'Patient' (hospital) and 'Member' (insurance) refer to the same person, but the systems don't know that.")
            else:
                st.error("❌ Both systems have John's data. The problem is that 'Patient' ≠ 'Member' to a computer without shared vocabulary.")

        st.markdown("---")
        q2 = st.radio(
            "Why can't a Large Language Model fully solve the silo problem on its own?",
            [
                "LLMs are too slow for real-time queries",
                "LLMs can guess semantic equivalence but cannot enforce governed certainty at scale",
                "LLMs cannot read JSON",
                "LLMs require internet access",
            ], index=None
        )
        if q2:
            if "cannot enforce" in q2:
                st.success("✅ Correct! A KG provides governed, structured semantics — not probabilistic guesses.")
            else:
                st.error("❌ The issue is governance. Guessing that Patient ≈ Member is not the same as definitively knowing it.")
