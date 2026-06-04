"""Module 2 — Shared Vocabulary"""
import streamlit as st
import plotly.graph_objects as go

from shared.styles import css, MODULE_INFO
from shared.rdf_utils import load_vocabulary


def _mapping_sankey(vocab: dict) -> go.Figure:
    systems = vocab["source_systems"]
    unified = vocab["unified_vocabulary"]

    # Build source terms → unified concepts
    hospital_terms = list(systems["hospital"]["terms"].keys())
    insurance_terms = list(systems["insurance"]["terms"].keys())
    unified_concepts = list(unified.keys())

    all_labels = hospital_terms + insurance_terms + unified_concepts
    idx = {label: i for i, label in enumerate(all_labels)}

    sources, targets, values, colors = [], [], [], []
    link_colors = []

    for term, data in systems["hospital"]["terms"].items():
        u = data["unified"]
        if u in idx:
            sources.append(idx[term])
            targets.append(idx[u])
            values.append(1)
            link_colors.append("rgba(36,113,163,0.4)")

    for term, data in systems["insurance"]["terms"].items():
        u = data["unified"]
        if u in idx:
            sources.append(idx[term])
            targets.append(idx[u])
            values.append(1)
            link_colors.append("rgba(30,132,73,0.4)")

    node_colors = (
        ["#AED6F1"] * len(hospital_terms) +
        ["#A9DFBF"] * len(insurance_terms) +
        ["#F9E79F"] * len(unified_concepts)
    )

    fig = go.Figure(go.Sankey(
        node=dict(label=all_labels, color=node_colors, pad=20, thickness=18),
        link=dict(source=sources, target=targets, value=values, color=link_colors),
    ))
    fig.update_layout(
        title=dict(text="Term Harmonisation: Hospital + Insurance → Unified Vocabulary",
                   font=dict(size=14, color="#2C3E50"), x=0.5),
        height=380, margin=dict(l=10, r=10, t=50, b=10),
        font_size=12,
    )
    return fig


def render():
    info = MODULE_INFO[2]
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{info["color"]}">'
        f'{info["emoji"]} Module 2 — <b>{info["name"]}</b>: {info["tagline"]}'
        f'</div>', unsafe_allow_html=True
    )

    vocab = load_vocabulary()

    tab1, tab2, tab3, tab4 = st.tabs(["📋 Concept", "🗺️ Term Mapping", "⚖️ Compare", "🧠 Quiz"])

    with tab1:
        st.markdown("### What is a shared vocabulary?")
        st.markdown("""
A **shared vocabulary** is the first semantic layer — a curated set of unified concepts
that all systems agree to map their local terms onto.

Before any graph can be built, before any triple can be written, the terminology must be
harmonised. This is not a technical problem — it is a **governance** problem.
""")
        st.success(
            "**The fix for Module 1's silo problem:**\n\n"
            "Define that `Patient` (hospital), `Member` (insurance), and `Covered Party` "
            "all map to the unified concept **Person**. Now both systems speak the same language."
        )
        st.markdown("---")
        st.markdown("### The unified vocabulary (6 concepts)")
        for concept, details in vocab["unified_vocabulary"].items():
            color = details.get("color", "#888")
            maps  = ", ".join(f"`{t}`" for t in details["maps_from"])
            st.markdown(
                f'<div class="vocab-card">'
                f'<b style="color:{color}">{concept}</b> — {details["definition"]}<br>'
                f'<span style="font-size:12px;color:#666">Maps from: {maps}</span>'
                f'</div>', unsafe_allow_html=True
            )
        st.markdown("---")
        st.markdown("### What a shared vocabulary does NOT do")
        st.warning(
            "A shared vocabulary alone tells you **what terms mean** — "
            "but it does NOT tell you **how concepts relate to each other**.\n\n"
            "It doesn't know that Type 2 Diabetes is *a kind of* Diabetes. "
            "That requires a **Taxonomy** (Module 3).\n\n"
            "It doesn't know that Metformin *treats* Diabetes. "
            "That requires an **Ontology** (Module 4)."
        )

    with tab2:
        fig = _mapping_sankey(vocab)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")
        # Interactive: pick a concept, see all source terms
        st.markdown("#### Explorer: pick a unified concept")
        concept_choice = st.selectbox(
            "Which concept?", list(vocab["unified_vocabulary"].keys())
        )
        details = vocab["unified_vocabulary"][concept_choice]
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Definition:**  \n{details['definition']}")
            st.markdown(f"**Key properties:** {', '.join(f'`{p}`' for p in details['key_properties'])}")
        with col2:
            st.markdown("**Maps from these source terms:**")
            for term in details["maps_from"]:
                # Find which system uses this term
                source = "—"
                for sys_key, sys_data in vocab["source_systems"].items():
                    if term in sys_data["terms"]:
                        source = sys_data["name"]
                        break
                st.markdown(f"- `{term}` ← {source}")

        st.markdown("---")
        st.markdown("#### Both systems — side by side")
        col1, col2 = st.columns(2)
        for sys_key, col in [("hospital", col1), ("insurance", col2)]:
            sys_data = vocab["source_systems"][sys_key]
            with col:
                st.markdown(f"**{sys_data['name']}**")
                for local_term, term_info in sys_data["terms"].items():
                    u = term_info["unified"]
                    color = vocab["unified_vocabulary"].get(u, {}).get("color", "#888")
                    st.markdown(
                        f'<div class="vocab-card">'
                        f'<code>{local_term}</code> → '
                        f'<b style="color:{color}">{u}</b><br>'
                        f'<span style="font-size:11px;color:#666">{term_info["example"]}</span>'
                        f'</div>', unsafe_allow_html=True
                    )

    with tab3:
        st.markdown("### Before and after shared vocabulary")
        rows = [
            ("Scenario",                     "Before (silos)",           "After (shared vocab)"),
            ("─"*28,                         "─"*26,                     "─"*28),
            ("Query by 'Patient'",           "Only hospital responds",   "Maps to Person → both respond"),
            ("Query by 'Member'",            "Only insurer responds",    "Maps to Person → both respond"),
            ("New system added",             "Learn new schema from scratch", "Map to unified vocabulary"),
            ("Terminology audit",            "Per-system reports",       "Single unified concept list"),
            ("Does 'Drug' = 'Prescription'?","Unknown without lookup",   "Both map to Medication"),
            ("LLM context quality",          "Inconsistent terminology", "Consistent concepts fed to LLM"),
        ]
        st.markdown("")
        for label, before, after in rows:
            st.markdown(f"`{label:<28}` | `{before:<26}` | `{after}`")

    with tab4:
        st.markdown("### Quiz — Module 2")
        q1 = st.radio(
            "What problem does a shared vocabulary primarily solve?",
            [
                "It speeds up database queries",
                "It maps different local terms to unified concepts across systems",
                "It stores RDF triples in a graph database",
                "It validates data quality constraints",
            ], index=None
        )
        if q1:
            if "unified concepts" in q1:
                st.success("✅ Correct! A shared vocabulary harmonises terminology so systems can communicate.")
            else:
                st.error("❌ A shared vocabulary is about governance of meaning — not performance or storage.")

        st.markdown("---")
        q2 = st.radio(
            "What does a shared vocabulary NOT provide?",
            [
                "A definition for the term 'Person'",
                "The information that Metformin treats Type 2 Diabetes",
                "The list of terms that map to 'MedicalCondition'",
                "A common concept for Patient and Member",
            ], index=None
        )
        if q2:
            if "Metformin treats" in q2:
                st.success("✅ Correct! Relationships between concepts (treats, hasDiagnosis) require an Ontology, not just a vocabulary.")
            else:
                st.error("❌ Vocabularies define terms and mappings. They don't encode relationships like 'treats' — that's the ontology's job.")
