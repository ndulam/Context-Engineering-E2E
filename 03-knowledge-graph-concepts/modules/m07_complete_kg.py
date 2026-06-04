"""Module 7 — The Complete Knowledge Graph"""
import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go

from rdflib import URIRef, RDF

from shared.styles import css, MODULE_INFO
from shared.rdf_utils import (
    load_graph, load_graph_with_inference,
    ask_sparql, run_sparql, validate,
    sparql_coverage_query, sparql_coverage_ask,
    graph_to_networkx, build_pyvis,
    uri_label, KG,
)


FULL_SPARQL_TRAVERSAL = """PREFIX kg:   <http://kg-concepts.org/>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

# Question: Is John's Metformin covered by his insurance?
# Layers used: Vocabulary (Person/Medication), Taxonomy (subClassOf),
#              RDF (triples), OWL (inferred medType), SHACL (data was valid)

SELECT ?personName ?medicationName ?diagnosisCode
       ?medType ?policyNumber ?coverageType ?covered
WHERE {
    # Layer 2 — Shared Vocabulary: John is a Person
    kg:John  kg:name           ?personName .

    # Layer 3 — Taxonomy: JohnDiagnosis is a Type2Diabetes (is-a Diabetes is-a MedicalCondition)
    kg:John  kg:hasDiagnosis   ?diagnosis .
    ?diagnosis  kg:icdCode     ?diagnosisCode .

    # Layer 4 — RDF: triples connect John → policy → medication type
    kg:John  kg:hasPolicy      ?policy .
    ?policy  kg:policyNumber   ?policyNumber .
    ?policy  kg:coverageType   ?coverageType .

    # Layer 5 — OWL Inference: Metformin rdf:type DiabetesMedication (inferred via subClassOf)
    kg:Metformin  rdf:type     ?medType .
    ?policy       kg:coversMedicationType  ?medType .

    kg:Metformin  rdfs:label   ?medicationName .

    # The answer
    BIND ("YES — COVERED ✅" AS ?covered)
}
LIMIT 1"""


def _layer_stack_fig() -> go.Figure:
    """Stacked layer diagram showing all 7 layers as a pyramid."""
    layers = [
        (1, "Raw Data (Silos)",      "#E74C3C", "Hospital + Insurance — no shared meaning"),
        (2, "Shared Vocabulary",     "#E67E22", "Patient/Member → Person"),
        (3, "Taxonomy",              "#F1C40F", "Type2Diabetes ⊆ Diabetes ⊆ MedicalCondition"),
        (4, "RDF Triples",           "#2ECC71", "Subject → Predicate → Object"),
        (5, "OWL Inference",         "#1ABC9C", "Metformin inferred as DiabetesMedication"),
        (6, "SHACL Validation",      "#3498DB", "Data quality enforced before query"),
        (7, "Knowledge Graph",       "#9B59B6", "SPARQL answers John's question ✅"),
    ]

    fig = go.Figure()
    for i, (num, name, color, desc) in enumerate(layers):
        fig.add_shape(
            type="rect", x0=0.5 - i*0.04, x1=0.5 + i*0.04 + 0.3,
            y0=i * 0.14, y1=i * 0.14 + 0.12,
            fillcolor=color, line=dict(color="white", width=1),
            opacity=0.85,
        )
        fig.add_annotation(
            x=0.5 + i*0.02 + 0.15, y=i * 0.14 + 0.06,
            text=f"<b>Layer {num}: {name}</b>",
            showarrow=False, font=dict(size=11, color="white"),
            xanchor="center",
        )

    fig.update_layout(
        xaxis=dict(visible=False, range=[0, 1]),
        yaxis=dict(visible=False, range=[-0.05, 1.05]),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        height=340, margin=dict(l=10, r=10, t=10, b=10),
    )
    return fig


def _journey_table():
    """Render the layer journey as a styled table."""
    rows = [
        ("Layer", "What it contributes", "Without it…"),
        ("─"*20, "─"*40, "─"*36),
        ("1 — Raw Data",         "The facts exist in silos",              "No data at all"),
        ("2 — Vocabulary",       "Patient=Member=Person across systems",  "Query can't find John in insurer"),
        ("3 — Taxonomy",         "Type2Diabetes ⊆ Diabetes ⊆ MedCond",   "Coverage hierarchy unknown"),
        ("4 — RDF Triples",      "Machine-readable statements",           "No graph, no traversal"),
        ("5 — OWL Inference",    "Metformin inferred as DiabetesMed",     "Coverage query returns 0 rows"),
        ("6 — SHACL Validation", "Bad data blocked before entry",         "Wrong answers, confidently"),
        ("7 — Complete KG",      "SPARQL answers John's question",        "Cannot combine all layers"),
    ]
    for label, contrib, without in rows:
        st.markdown(f"`{label:<22}` | `{contrib:<40}` | `{without}`")


def render():
    info = MODULE_INFO[7]
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{info["color"]}">'
        f'{info["emoji"]} Module 7 — <b>{info["name"]}</b>: {info["tagline"]}'
        f'</div>', unsafe_allow_html=True
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 The Journey", "🕸️ Full Graph", "🔍 SPARQL Answer",
        "🛡️ Final Validation", "🧠 Quiz"
    ])

    with tab1:
        st.markdown("### From fragmented data to an answerable Knowledge Graph")
        st.markdown("""
We started with a simple question John could not get answered:

> *"Will my insurance cover Metformin?"*

Seven layers later, a single SPARQL query answers it in milliseconds.
Each layer contributed something the previous could not provide.
""")

        fig = _layer_stack_fig()
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")
        st.markdown("### What each layer contributed")
        _journey_table()

        st.markdown("---")
        st.markdown("### The technologies")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
| Technology | Role |
|---|---|
| `rdflib` | Parse Turtle, run SPARQL |
| `owlrl` | OWL-RL closure (inference) |
| `pyshacl` | SHACL validation |
| Turtle (.ttl) | W3C RDF/OWL/SHACL format |
""")
        with col2:
            st.markdown("""
| Technology | Role |
|---|---|
| `networkx` | Graph topology |
| `pyvis` | Interactive visualisation |
| `plotly` | Hierarchy diagrams |
| `streamlit` | Teaching UI |
""")

        st.success(
            "**The key insight for AI systems:**\n\n"
            "An LLM can *guess* that Patient ≈ Member. A Knowledge Graph *knows* it — "
            "and enforces that knowledge at every query, at any scale, with auditable certainty.\n\n"
            "KG + LLM = grounded, trustworthy, governable AI."
        )

    with tab2:
        st.markdown("### The complete graph — all nodes and relationships")

        col1, col2, col3 = st.columns(3)
        include_inference = col1.checkbox("Apply OWL inference", value=True)
        include_subclass  = col2.checkbox("Show subClassOf edges", value=False)
        include_literals  = col3.checkbox("Include literals", value=False)

        if include_inference:
            g = load_graph_with_inference()
        else:
            g = load_graph()

        relations = ["hasDiagnosis", "hasPolicy", "treats", "coversMedicationType",
                     "coversConditionType", "prescribedBy"]
        if include_subclass:
            relations.append("subClassOf")

        nxg = graph_to_networkx(
            g,
            include_literals=include_literals,
            include_owl_triples=False,
            focus_relations=relations,
        )

        # Highlight the coverage path
        coverage_path = [
            str(KG) + "John",
            str(KG) + "JohnPolicy",
            str(KG) + "Metformin",
            str(KG) + "JohnDiagnosis",
        ]
        if include_inference:
            highlight = coverage_path
        else:
            highlight = [str(KG) + "John", str(KG) + "JohnPolicy"]

        html = build_pyvis(nxg, height="560px", highlight_nodes=highlight)
        components.html(html, height=580, scrolling=False)

        st.caption(
            f"Graph has {nxg.number_of_nodes()} nodes and {nxg.number_of_edges()} edges. "
            "Gold-bordered nodes = John's coverage path."
            + (" Inferred types added." if include_inference else "")
        )

        # Stats
        st.markdown("---")
        g_plain = load_graph()
        g_infer = load_graph_with_inference()
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Explicit triples", len(list(g_plain)))
        col2.metric("After OWL closure", len(list(g_infer)))
        col3.metric("Inferred triples", len(list(g_infer)) - len(list(g_plain)))
        col4.metric("SHACL shapes", 3)

    with tab3:
        st.markdown("### The SPARQL query that answers John's question")
        st.markdown(
            "This single query traverses all 6 semantic layers — "
            "vocabulary, taxonomy, RDF structure, OWL inference, and validated data — "
            "to produce a definitive yes/no with full provenance."
        )

        st.code(FULL_SPARQL_TRAVERSAL, language="sparql")

        if st.button("Execute query (with OWL inference)", type="primary"):
            with st.spinner("Loading graph and running OWL-RL closure…"):
                g = load_graph_with_inference()
                results = run_sparql(g, FULL_SPARQL_TRAVERSAL)

            if results:
                row = results[0]
                st.markdown("### ✅ Answer: John's Metformin IS covered")

                col1, col2, col3 = st.columns(3)
                col1.markdown(
                    f'<div class="coverage-yes">'
                    f'<b>Person</b><br>{row.get("personName","?")}</div>',
                    unsafe_allow_html=True
                )
                col2.markdown(
                    f'<div class="coverage-yes">'
                    f'<b>Medication</b><br>{row.get("medicationName","?")}</div>',
                    unsafe_allow_html=True
                )
                col3.markdown(
                    f'<div class="coverage-yes">'
                    f'<b>Status</b><br>{row.get("covered","?")}</div>',
                    unsafe_allow_html=True
                )

                st.markdown("---")
                st.markdown("#### Full result row — complete provenance")
                st.markdown(
                    '<table style="width:100%;border-collapse:collapse;font-size:13px">'
                    '<tr style="background:#27AE60;color:white">'
                    '<th style="padding:8px 12px">Variable</th>'
                    '<th style="padding:8px 12px">Value</th>'
                    '<th style="padding:8px 12px">Layer</th>'
                    '</tr>' +
                    "".join(
                        f'<tr style="background:#{"f0fff4" if i%2==0 else "#fff"}">'
                        f'<td style="padding:6px 12px;font-family:monospace">?{var}</td>'
                        f'<td style="padding:6px 12px"><b>{row.get(var,"?")}</b></td>'
                        f'<td style="padding:6px 12px;color:#555">{layer}</td></tr>'
                        for i, (var, layer) in enumerate([
                            ("personName",   "Layer 2 — Vocabulary (Person)"),
                            ("medicationName","Layer 4 — RDF (rdfs:label)"),
                            ("diagnosisCode", "Layer 3 — Taxonomy (ICD code)"),
                            ("medType",       "Layer 5 — OWL Inference (DiabetesMedication)"),
                            ("policyNumber",  "Layer 4 — RDF (policyNumber)"),
                            ("coverageType",  "Layer 4 — RDF (coverageType)"),
                            ("covered",       "Layer 7 — Complete KG"),
                        ])
                    ) +
                    "</table>", unsafe_allow_html=True
                )
            else:
                st.error(
                    "❌ 0 rows returned. Check that OWL inference is running "
                    "and the graph loaded correctly."
                )

        st.markdown("---")
        st.markdown("#### Compare: without vs with inference")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**No inference**")
            g_plain = load_graph()
            r_plain = run_sparql(g_plain, FULL_SPARQL_TRAVERSAL)
            if r_plain:
                st.success(f"Rows: {len(r_plain)} ✅")
            else:
                st.markdown(
                    '<div class="coverage-no">0 rows — coverage chain broken</div>',
                    unsafe_allow_html=True
                )
        with col2:
            st.markdown("**With OWL-RL inference**")
            g_infer = load_graph_with_inference()
            r_infer = run_sparql(g_infer, FULL_SPARQL_TRAVERSAL)
            if r_infer:
                st.markdown(
                    f'<div class="coverage-yes">✅ {len(r_infer)} row — COVERED</div>',
                    unsafe_allow_html=True
                )
            else:
                st.error("0 rows — unexpected")

    with tab4:
        st.markdown("### Final SHACL validation pass")
        st.markdown(
            "Before trusting any answer from the KG, confirm the data is valid. "
            "Run SHACL against both the valid and invalid datasets."
        )

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Production data (should pass)**")
            if st.button("Validate production data"):
                with st.spinner("Validating…"):
                    g = load_graph()
                    conforms, _, violations = validate(g)
                if conforms:
                    st.markdown(
                        '<div class="valid-card">✅ <b>CONFORMS</b><br>'
                        '0 violations — safe to query</div>',
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f'<div class="violation-card">❌ {len(violations)} violation(s)</div>',
                        unsafe_allow_html=True
                    )

        with col2:
            st.markdown("**Invalid data (should fail)**")
            if st.button("Validate invalid data"):
                with st.spinner("Validating…"):
                    from shared.rdf_utils import load_invalid_graph
                    g_bad = load_invalid_graph()
                    conforms, _, violations = validate(g_bad)
                if not conforms:
                    st.markdown(
                        f'<div class="violation-card">❌ <b>{len(violations)} violations detected</b>'
                        f'<br>Bad data rejected — as designed</div>',
                        unsafe_allow_html=True
                    )
                    for v in violations:
                        st.caption(f"• {v['focus_node']}: {v['message'][:80]}")
                else:
                    st.warning("Unexpectedly no violations")

        st.markdown("---")
        st.markdown("### The complete semantic stack — in one diagram")
        st.markdown("""
```
                    ┌──────────────────────────────────────────────┐
                    │  Layer 7 — KNOWLEDGE GRAPH                   │
                    │  SPARQL answers: "YES, Metformin is covered"  │
                    └──────────────────┬───────────────────────────┘
                                       │ all layers combined
                    ┌──────────────────▼───────────────────────────┐
                    │  Layer 6 — SHACL VALIDATION                  │
                    │  Bad data rejected before it enters the graph  │
                    └──────────────────┬───────────────────────────┘
                                       │ clean data only
                    ┌──────────────────▼───────────────────────────┐
                    │  Layer 5 — OWL INFERENCE                     │
                    │  Metformin a DiabetesMedication  (inferred)   │
                    └──────────────────┬───────────────────────────┘
                                       │ + subClassOf chains
                    ┌──────────────────▼───────────────────────────┐
                    │  Layer 4 — RDF TRIPLES                       │
                    │  John → hasDiagnosis → JohnDiagnosis         │
                    │  Metformin → treats → JohnDiagnosis          │
                    │  JohnPolicy → coversMedicationType → DiabMed  │
                    └──────────────────┬───────────────────────────┘
                                       │ triples encode the hierarchy
                    ┌──────────────────▼───────────────────────────┐
                    │  Layer 3 — TAXONOMY                          │
                    │  Type2Diabetes ⊆ Diabetes ⊆ MedicalCondition │
                    │  OralAntidiabetic ⊆ DiabetesMedication        │
                    └──────────────────┬───────────────────────────┘
                                       │ hierarchy gives terms meaning
                    ┌──────────────────▼───────────────────────────┐
                    │  Layer 2 — SHARED VOCABULARY                 │
                    │  Patient / Member / Covered Party → Person   │
                    └──────────────────┬───────────────────────────┘
                                       │ unified terms
                    ┌──────────────────▼───────────────────────────┐
                    │  Layer 1 — RAW DATA                          │
                    │  Hospital (Epic EHR) ‖ Insurance (Facets)    │
                    └──────────────────────────────────────────────┘
```
""")

    with tab5:
        st.markdown("### Quiz — Module 7")
        q1 = st.radio(
            "Which layer is responsible for the fact that querying `kg:DiabetesMedication` "
            "also matches Metformin (an OralAntidiabetic)?",
            [
                "Layer 2 — Shared Vocabulary (term mapping)",
                "Layer 4 — RDF Triples (the explicit data)",
                "Layer 5 — OWL Inference (subClassOf closure materialises the type)",
                "Layer 6 — SHACL Validation (constraint enforcement)",
            ], index=None
        )
        if q1:
            if "OWL Inference" in q1:
                st.success("✅ Correct! OWL-RL materialises `kg:Metformin a kg:DiabetesMedication` from the subClassOf chain.")
            else:
                st.error("❌ The taxonomy (Layer 3) defines the chain. OWL Inference (Layer 5) materialises the implied type. The query then finds the match.")

        st.markdown("---")
        q2 = st.radio(
            "What would happen if SHACL validation (Layer 6) were removed from the stack?",
            [
                "SPARQL queries would stop working",
                "OWL inference would produce no results",
                "Invalid data could enter the graph — wrong facts would produce wrong answers, confidently",
                "The taxonomy would be lost",
            ], index=None
        )
        if q2:
            if "wrong" in q2.lower() and "confidently" in q2.lower():
                st.success("✅ Correct! Without SHACL, a medication without a dosage or a policy without a number could enter. The KG would produce answers from corrupted data — and those answers would look just as authoritative as correct ones.")
            else:
                st.error("❌ SHACL protects data quality. Without it, bad data enters silently. The KG would still query — but its answers could be based on corrupt facts.")

        st.markdown("---")
        q3 = st.radio(
            "Complete this sentence: A Knowledge Graph with all 7 layers gives AI systems ___.",
            [
                "Faster matrix multiplication",
                "Governed, structured, auditable semantics — not probabilistic guesses",
                "A replacement for neural networks",
                "Automatic data collection from the internet",
            ], index=None
        )
        if q3:
            if "Governed" in q3:
                st.success("✅ Correct! This is the core value proposition. LLMs guess. Knowledge Graphs know — with provenance, governance, and enforced data quality.")
            else:
                st.error("❌ The value of a KG is not speed or replacement of models — it is *governed, auditable, structured semantics* that ground AI answers in verified facts.")
