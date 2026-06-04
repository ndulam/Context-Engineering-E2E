"""Module 4 — RDF Triples"""
import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go

from rdflib import URIRef, Literal, RDF, RDFS

from shared.styles import css, MODULE_INFO
from shared.rdf_utils import (
    load_graph, triples_as_dicts, graph_to_networkx, build_pyvis,
    uri_label, KG, run_sparql,
)


# ── A curated list of "story" triples that build the graph step by step ──────

TRIPLE_STEPS = [
    {
        "step": 1,
        "label": "John is a Person",
        "turtle": 'kg:John  a  kg:Person .',
        "subject": "John",
        "predicate": "rdf:type",
        "object": "Person",
        "note": "The most fundamental triple: declare what type John is.",
    },
    {
        "step": 2,
        "label": "John has name 'John Smith'",
        "turtle": 'kg:John  kg:name  "John Smith" .',
        "subject": "John",
        "predicate": "name",
        "object": '"John Smith"',
        "note": "A datatype property — the object is a Literal, not a URI.",
    },
    {
        "step": 3,
        "label": "JohnDiagnosis is a Type2Diabetes",
        "turtle": 'kg:JohnDiagnosis  a  kg:Type2Diabetes .',
        "subject": "JohnDiagnosis",
        "predicate": "rdf:type",
        "object": "Type2Diabetes",
        "note": "A diagnosis instance typed to a specific class in the taxonomy.",
    },
    {
        "step": 4,
        "label": "John hasDiagnosis JohnDiagnosis",
        "turtle": 'kg:John  kg:hasDiagnosis  kg:JohnDiagnosis .',
        "subject": "John",
        "predicate": "hasDiagnosis",
        "object": "JohnDiagnosis",
        "note": "An object property — both subject and object are URIs. The graph grows.",
    },
    {
        "step": 5,
        "label": "Metformin is an OralAntidiabetic",
        "turtle": 'kg:Metformin  a  kg:OralAntidiabetic .',
        "subject": "Metformin",
        "predicate": "rdf:type",
        "object": "OralAntidiabetic",
        "note": "Metformin's explicit type. Via subClassOf, OWL will later infer it is also a DiabetesMedication.",
    },
    {
        "step": 6,
        "label": "Metformin treats JohnDiagnosis",
        "turtle": 'kg:Metformin  kg:treats  kg:JohnDiagnosis .',
        "subject": "Metformin",
        "predicate": "treats",
        "object": "JohnDiagnosis",
        "note": "Cross-node relationship — now John's condition and his medication are linked.",
    },
    {
        "step": 7,
        "label": "JohnPolicy coversMedicationType DiabetesMedication",
        "turtle": 'kg:JohnPolicy  kg:coversMedicationType  kg:DiabetesMedication .',
        "subject": "JohnPolicy",
        "predicate": "coversMedicationType",
        "object": "DiabetesMedication",
        "note": "The policy covers a medication class. Metformin is OralAntidiabetic — not DiabetesMedication… yet.",
    },
    {
        "step": 8,
        "label": "John hasPolicy JohnPolicy",
        "turtle": 'kg:John  kg:hasPolicy  kg:JohnPolicy .',
        "subject": "John",
        "predicate": "hasPolicy",
        "object": "JohnPolicy",
        "note": "All four nodes — John, his diagnosis, his medication, his policy — are now connected.",
    },
]


def _triple_table(triples: list[dict]) -> None:
    """Render a styled triple table."""
    st.markdown(
        '<table style="width:100%;border-collapse:collapse;font-size:13px">'
        '<tr style="background:#2C3E50;color:white">'
        '<th style="padding:6px 10px;text-align:left">Subject</th>'
        '<th style="padding:6px 10px;text-align:left">Predicate</th>'
        '<th style="padding:6px 10px;text-align:left">Object</th>'
        '</tr>' +
        "".join(
            f'<tr style="background:{"#f0f4f8" if i % 2 == 0 else "#fff"}">'
            f'<td style="padding:5px 10px;font-family:monospace;color:#1A5276">{t["s_label"]}</td>'
            f'<td style="padding:5px 10px;font-family:monospace;color:#6C3483">{t["p_label"]}</td>'
            f'<td style="padding:5px 10px;font-family:monospace;color:{"#1E8449" if t["o_is_uri"] else "#7D6608"}">{t["o_label"]}</td>'
            '</tr>'
            for i, t in enumerate(triples)
        ) +
        "</table>", unsafe_allow_html=True
    )
    st.markdown("")


def render():
    info = MODULE_INFO[4]
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{info["color"]}">'
        f'{info["emoji"]} Module 4 — <b>{info["name"]}</b>: {info["tagline"]}'
        f'</div>', unsafe_allow_html=True
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Concept", "🔨 Build the Graph", "📊 All Triples", "🌐 Visualise", "🧠 Quiz"
    ])

    with tab1:
        st.markdown("### What is an RDF Triple?")
        st.markdown("""
**RDF** (Resource Description Framework) is a W3C standard for encoding facts as
**Subject → Predicate → Object** statements — called *triples*.

Every node in our knowledge graph is a URI. Every fact is a triple.
The graph is built *statement by statement*, one triple at a time.
""")

        # Big triple diagram
        st.markdown(
            '<div style="display:flex;justify-content:center;align-items:center;'
            'gap:16px;padding:20px;background:#f8f9fa;border-radius:10px;margin:12px 0">'
            '<div style="background:#AED6F1;border-radius:8px;padding:12px 20px;'
            'font-size:18px;font-weight:bold;text-align:center;min-width:120px">'
            'kg:John<br><span style="font-size:11px;font-weight:normal">Subject (URI)</span></div>'
            '<div style="font-size:28px;color:#888">→</div>'
            '<div style="background:#D7BDE2;border-radius:8px;padding:12px 20px;'
            'font-size:18px;font-weight:bold;text-align:center;min-width:150px">'
            'kg:hasDiagnosis<br><span style="font-size:11px;font-weight:normal">Predicate (URI)</span></div>'
            '<div style="font-size:28px;color:#888">→</div>'
            '<div style="background:#A9DFBF;border-radius:8px;padding:12px 20px;'
            'font-size:18px;font-weight:bold;text-align:center;min-width:150px">'
            'kg:JohnDiagnosis<br><span style="font-size:11px;font-weight:normal">Object (URI)</span></div>'
            '</div>', unsafe_allow_html=True
        )

        st.markdown("""
#### The three flavours of triple

| Type | Subject | Predicate | Object | Example |
|---|---|---|---|---|
| **Type declaration** | Instance URI | `rdf:type` | Class URI | `kg:John a kg:Person` |
| **Object property** | Instance URI | Property URI | Instance URI | `kg:John kg:hasDiagnosis kg:JohnDiagnosis` |
| **Datatype property** | Instance URI | Property URI | Literal | `kg:John kg:name "John Smith"` |

#### Turtle syntax — the W3C standard format
""")
        st.code("""@prefix kg:  <http://kg-concepts.org/> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

# Type declaration — shorthand: 'a' means rdf:type
kg:John  a  kg:Person .

# Datatype property — object is a literal value
kg:John  kg:name  "John Smith" .
kg:John  kg:dateOfBirth  "1975-03-15"^^xsd:date .

# Object property — object is a URI
kg:John  kg:hasDiagnosis  kg:JohnDiagnosis .
kg:John  kg:hasPolicy     kg:JohnPolicy .

# Multiple predicates using semicolon shorthand
kg:Metformin  a  kg:OralAntidiabetic ;
    kg:genericName   "Metformin Hydrochloride" ;
    kg:dosage        "500mg twice daily" ;
    kg:treats        kg:JohnDiagnosis .
""", language="turtle")

    with tab2:
        st.markdown("### Build the graph — one triple at a time")
        st.markdown("Use the slider to add triples step by step and watch the graph grow.")

        step = st.slider("Number of triples added:", 1, len(TRIPLE_STEPS), 1)

        # Show current triple being added
        current = TRIPLE_STEPS[step - 1]
        st.markdown(
            f'<div class="triple-card">'
            f'<b>Step {step}: {current["label"]}</b><br>'
            f'<code style="font-size:14px">{current["turtle"]}</code><br>'
            f'<span style="color:#555;font-size:12px">{current["note"]}</span>'
            f'</div>', unsafe_allow_html=True
        )

        # Show all triples added so far
        st.markdown(f"**{step} triple{'s' if step > 1 else ''} in the graph:**")
        st.markdown(
            '<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">' +
            "".join(
                f'<code style="background:#{"2471A3" if t["predicate"]=="rdf:type" else "6C3483" if t["predicate"] in ("hasDiagnosis","treats","hasPolicy","coversMedicationType") else "888"};'
                f'color:white;padding:3px 8px;border-radius:4px;font-size:11px">'
                f'{t["subject"]} → {t["predicate"]} → {t["object"]}</code>'
                for t in TRIPLE_STEPS[:step]
            ) +
            '</div>', unsafe_allow_html=True
        )

        # Turtle code accumulated so far
        with st.expander("View Turtle (.ttl) for these triples"):
            accumulated = "\n".join(t["turtle"] for t in TRIPLE_STEPS[:step])
            st.code(
                "@prefix kg:  <http://kg-concepts.org/> .\n\n" + accumulated,
                language="turtle"
            )

        # Progress message
        if step == len(TRIPLE_STEPS):
            st.success(
                "**All 8 story triples loaded.** John, his diagnosis, medication, and policy are "
                "now linked. But can we answer 'Is Metformin covered?' yet?\n\n"
                "Not yet — JohnPolicy covers `DiabetesMedication`, but Metformin is typed as "
                "`OralAntidiabetic`. The link exists only via OWL inference (Module 5)."
            )
        elif step >= 6:
            st.info(
                f"**{len(TRIPLE_STEPS) - step} triple(s) left.** "
                "John's condition and medication are linked — but the policy connection is missing."
            )

    with tab3:
        st.markdown("### All triples in the knowledge graph")

        g = load_graph()
        all_triples = triples_as_dicts(g, exclude_ontology=True, exclude_bnodes=True)

        # Filter controls
        col1, col2 = st.columns(2)
        with col1:
            pred_options = sorted(set(t["p_label"] for t in all_triples))
            selected_pred = st.multiselect(
                "Filter by predicate:", pred_options,
                default=["hasDiagnosis", "hasPolicy", "treats", "coversMedicationType", "type"]
            )
        with col2:
            subj_options = sorted(set(t["s_label"] for t in all_triples))
            selected_subj = st.multiselect("Filter by subject:", subj_options)

        filtered = all_triples
        if selected_pred:
            filtered = [t for t in filtered if t["p_label"] in selected_pred]
        if selected_subj:
            filtered = [t for t in filtered if t["s_label"] in selected_subj]

        st.caption(f"Showing {len(filtered)} of {len(all_triples)} triples")
        if filtered:
            _triple_table(filtered)
        else:
            st.info("No triples match the selected filters.")

        # Triple counts
        st.markdown("---")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total triples (no OWL)", len(all_triples))
        type_triples  = [t for t in all_triples if t["p_label"] == "type"]
        data_triples  = [t for t in all_triples if not t["o_is_uri"]]
        obj_triples   = [t for t in all_triples if t["o_is_uri"] and t["p_label"] != "type"]
        col2.metric("Object property triples", len(obj_triples))
        col3.metric("Datatype property triples", len(data_triples))

    with tab4:
        st.markdown("### Graph visualisation")
        st.markdown("The 8 story nodes rendered as an interactive network. Drag nodes to explore.")

        g = load_graph()

        focus_rels = st.multiselect(
            "Show edge types:",
            ["type", "hasDiagnosis", "hasPolicy", "treats", "coversMedicationType",
             "prescribedBy", "coversConditionType", "subClassOf"],
            default=["hasDiagnosis", "hasPolicy", "treats", "coversMedicationType"],
        )
        include_lits = st.checkbox("Include literal values (names, dosages…)", value=False)

        nxg = graph_to_networkx(
            g,
            include_literals=include_lits,
            include_owl_triples=False,
            focus_relations=focus_rels if focus_rels else None,
        )
        html = build_pyvis(nxg, height="500px")
        components.html(html, height=520, scrolling=False)

    with tab5:
        st.markdown("### Quiz — Module 4")
        q1 = st.radio(
            "In the triple  `kg:John  kg:name  \"John Smith\"`,  "
            "what type of triple is this?",
            [
                "A type declaration — kg:John is a class",
                "An object property — both ends are URIs",
                "A datatype property — the object is a literal value",
                "A subClassOf triple — this is taxonomy",
            ], index=None
        )
        if q1:
            if "literal" in q1.lower():
                st.success('✅ Correct! The object `"John Smith"` is a string literal, not a URI — making this a datatype property triple.')
            else:
                st.error('❌ When the object is a quoted string (or number or date), it is a Literal. That makes it a datatype property triple, not an object property.')

        st.markdown("---")
        q2 = st.radio(
            "Why does adding all 8 story triples still NOT answer John's coverage question?",
            [
                "The SPARQL query is incorrect",
                "JohnPolicy covers DiabetesMedication, but Metformin is only typed as OralAntidiabetic — the subclass link is not yet materialised",
                "John has no diagnosis in the data",
                "RDF does not support insurance policies",
            ], index=None
        )
        if q2:
            if "OralAntidiabetic" in q2:
                st.success("✅ Correct! The taxonomy defines the chain, but the type inference has not been applied yet. That is OWL's job (Module 5).")
            else:
                st.error("❌ All data is present. The gap is that Metformin's implicit membership in DiabetesMedication (via subClassOf) has not been materialised. OWL inference closes this gap.")
