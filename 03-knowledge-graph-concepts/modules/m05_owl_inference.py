"""Module 5 — OWL Inference"""
import streamlit as st
import streamlit.components.v1 as components

from rdflib import URIRef, RDF

from shared.styles import css, MODULE_INFO
from shared.rdf_utils import (
    load_graph, load_graph_with_inference,
    ask_sparql, run_sparql, sparql_coverage_ask, sparql_coverage_query,
    get_all_types_of, graph_to_networkx, build_pyvis, uri_label, KG,
)


def _count_types(g, instance_uri: str) -> list[str]:
    """All kg: types of an instance."""
    return [
        uri_label(str(t))
        for t in g.objects(URIRef(instance_uri), RDF.type)
        if str(t).startswith(str(KG))
    ]


def render():
    info = MODULE_INFO[5]
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{info["color"]}">'
        f'{info["emoji"]} Module 5 — <b>{info["name"]}</b>: {info["tagline"]}'
        f'</div>', unsafe_allow_html=True
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Concept", "🔮 Inference Toggle", "📐 Inferred Types",
        "📝 SPARQL Query", "🧠 Quiz"
    ])

    with tab1:
        st.markdown("### What is OWL Inference?")
        st.markdown("""
**OWL** (Web Ontology Language) adds formal logic to RDF.

The most important rule for our scenario is **subClassOf transitivity**:

> If **A** is a subclass of **B**, and **B** is a subclass of **C**,
> then *anything* typed as **A** is also implicitly typed as **C**.

We never stored `kg:Metformin a kg:DiabetesMedication` in our data file.
But our taxonomy (Module 3) says:
""")

        st.markdown(
            '<div style="display:flex;justify-content:center;align-items:center;gap:8px;'
            'padding:16px;background:#f0f4f8;border-radius:10px;margin:12px 0;flex-wrap:wrap">'
            '<div style="background:#3498DB;color:white;padding:8px 16px;border-radius:6px;font-weight:bold">OralAntidiabetic</div>'
            '<div style="font-size:20px;color:#555">⊆</div>'
            '<div style="background:#1E8449;color:white;padding:8px 16px;border-radius:6px;font-weight:bold">DiabetesMedication</div>'
            '<div style="font-size:20px;color:#555">⊆</div>'
            '<div style="background:#2C3E50;color:white;padding:8px 16px;border-radius:6px;font-weight:bold">Medication</div>'
            '</div>', unsafe_allow_html=True
        )

        st.markdown("""
**OWL-RL** (the rule layer we use) runs a *deductive closure* over the graph.
It reads every `rdfs:subClassOf` triple and materialises all implied types:

```
kg:Metformin  a  kg:OralAntidiabetic .   ← explicit (in instances.ttl)

After OWL-RL closure:
kg:Metformin  a  kg:DiabetesMedication . ← inferred (OralAntidiabetic ⊆ DiabetesMedication)
kg:Metformin  a  kg:Medication .         ← inferred (DiabetesMedication ⊆ Medication)
kg:Metformin  a  owl:Thing .             ← inferred (everything ⊆ owl:Thing)
```

**Why does this answer John's question?**
John's policy says `kg:coversMedicationType kg:DiabetesMedication`.
After inference, `kg:Metformin a kg:DiabetesMedication` is in the graph.
The SPARQL query finds the match. ✅
""")
        st.info(
            "**The library we use:** `owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)`\n\n"
            "This expands the graph in-place, adding all inferred triples to `g`. "
            "A graph with 62 explicit triples becomes ~500+ after closure."
        )

    with tab2:
        st.markdown("### The moment of inference — before vs after")
        st.markdown(
            "The toggle below loads the same data with or without OWL-RL closure. "
            "Watch how the coverage answer changes."
        )

        use_inference = st.toggle("🔮 Apply OWL Inference", value=False)

        if use_inference:
            g = load_graph_with_inference()
            label = "With OWL-RL inference"
            badge_color = "#27AE60"
        else:
            g = load_graph()
            label = "Without OWL inference"
            badge_color = "#E74C3C"

        st.markdown(
            f'<div style="display:inline-block;background:{badge_color};color:white;'
            f'padding:4px 14px;border-radius:20px;font-weight:bold;margin-bottom:12px">'
            f'{label}</div>', unsafe_allow_html=True
        )

        covered = ask_sparql(g, sparql_coverage_ask())

        if covered:
            st.markdown(
                '<div class="coverage-yes">✅ Metformin IS covered by John\'s policy</div>',
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                '<div class="coverage-no">❌ Metformin is NOT found in John\'s policy coverage</div>',
                unsafe_allow_html=True
            )

        st.markdown("---")
        st.markdown("#### What the graph knows about Metformin right now")

        metformin_types = _count_types(g, str(KG) + "Metformin")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Metformin's types:**")
            for t in sorted(metformin_types):
                if t == "OralAntidiabetic":
                    st.markdown(f"- `{t}` ← **explicit** (in data file)")
                else:
                    st.markdown(
                        f'<span class="inferred-fact">- `{t}` ← inferred</span>',
                        unsafe_allow_html=True
                    ) if use_inference else st.markdown(f"- ~~`{t}`~~ (not yet known)")

        with col2:
            policy_covers = [
                uri_label(str(o))
                for o in g.objects(
                    URIRef(str(KG) + "JohnPolicy"),
                    URIRef(str(KG) + "coversMedicationType")
                )
            ]
            st.markdown("**JohnPolicy covers:**")
            for c in policy_covers:
                st.markdown(f"- `{c}`")

            if use_inference:
                overlap = set(metformin_types) & set(policy_covers)
                if overlap:
                    st.success(f"Match found: `{list(overlap)[0]}` ← **covered!**")
            else:
                st.error("No overlap between Metformin's types and what JohnPolicy covers.")

        st.markdown("---")
        col1, col2, col3 = st.columns(3)
        triple_count = len(list(g))
        col1.metric("Triples in graph", triple_count)
        kg_types = len([t for t in g.objects(None, RDF.type) if str(t).startswith(str(KG))])
        col2.metric("kg: type assignments", kg_types)
        col3.metric("Coverage resolved", "YES ✅" if covered else "NO ❌")

    with tab3:
        st.markdown("### Inferred types for all instances")
        st.markdown(
            "See how OWL-RL expands the types of every instance in the graph. "
            "Inferred types are those absent from the original data file."
        )

        g_plain = load_graph()
        g_infer = load_graph_with_inference()

        INSTANCES = {
            "John":          str(KG) + "John",
            "Alice":         str(KG) + "Alice",
            "Bob":           str(KG) + "Bob",
            "JohnDiagnosis": str(KG) + "JohnDiagnosis",
            "Metformin":     str(KG) + "Metformin",
            "Insulin":       str(KG) + "Insulin",
            "Lisinopril":    str(KG) + "Lisinopril",
            "JohnPolicy":    str(KG) + "JohnPolicy",
        }

        chosen_instance = st.selectbox("Select instance:", list(INSTANCES.keys()))
        uri = INSTANCES[chosen_instance]

        explicit_types = set(_count_types(g_plain, uri))
        all_types      = set(_count_types(g_infer, uri))
        inferred_types = all_types - explicit_types

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Explicit types** (in data file):")
            for t in sorted(explicit_types):
                st.markdown(f'- `{t}`')
        with col2:
            st.markdown("**Inferred types** (after OWL-RL):")
            if inferred_types:
                for t in sorted(inferred_types):
                    st.markdown(
                        f'<span class="inferred-fact">- `{t}` ← inferred</span>',
                        unsafe_allow_html=True
                    )
            else:
                st.markdown("_(none — this instance has no subClassOf chain to traverse)_")

        # Show the subClassOf chain that produced these inferences
        if inferred_types:
            st.markdown("---")
            st.markdown("**Why?** The subClassOf chains that produced these inferences:")
            explicit_list = sorted(explicit_types)
            for e_type in explicit_list:
                if e_type not in ("Thing", "Resource"):
                    chain_items = [e_type]
                    # Walk up through inferred
                    cur = e_type
                    from rdflib import RDFS
                    temp_uri = URIRef(str(KG) + cur)
                    while True:
                        parents = [
                            uri_label(str(p))
                            for p in g_plain.objects(temp_uri, RDFS.subClassOf)
                            if str(p).startswith(str(KG))
                        ]
                        if not parents:
                            break
                        parent = parents[0]
                        chain_items.append(parent)
                        temp_uri = URIRef(str(KG) + parent)
                        if len(chain_items) > 6:
                            break
                    if len(chain_items) > 1:
                        st.code(" ⊆ ".join(chain_items), language=None)

    with tab4:
        st.markdown("### SPARQL coverage query — see the difference")
        st.markdown("""
This is the query that answers John's question. Run it with and without inference
and compare the results.
""")

        st.code(sparql_coverage_query(), language="sparql")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Without OWL inference:**")
            g_plain = load_graph()
            results_plain = run_sparql(g_plain, sparql_coverage_query())
            if results_plain:
                for row in results_plain:
                    st.markdown(
                        f'<div class="coverage-yes">Person: {row.get("personName","?")}<br>'
                        f'Medication: {row.get("medication","?")}<br>'
                        f'Matched type: {row.get("medType","?")}<br>'
                        f'Policy: {row.get("policyNumber","?")}<br>'
                        f'Status: {row.get("covered","?")}</div>',
                        unsafe_allow_html=True
                    )
            else:
                st.markdown(
                    '<div class="coverage-no">❌ 0 rows returned<br>'
                    'Metformin is OralAntidiabetic — policy covers DiabetesMedication<br>'
                    'No match without inference</div>',
                    unsafe_allow_html=True
                )

        with col2:
            st.markdown("**With OWL-RL inference:**")
            g_infer = load_graph_with_inference()
            results_infer = run_sparql(g_infer, sparql_coverage_query())
            if results_infer:
                for row in results_infer:
                    st.markdown(
                        f'<div class="coverage-yes">✅ Person: {row.get("personName","?")}<br>'
                        f'Medication: {row.get("medication","?")}<br>'
                        f'Matched type: {row.get("medType","?")}<br>'
                        f'Policy: {row.get("policyNumber","?")}<br>'
                        f'Status: {row.get("covered","?")}</div>',
                        unsafe_allow_html=True
                    )
            else:
                st.markdown(
                    '<div class="coverage-no">❌ Still 0 rows — check inference</div>',
                    unsafe_allow_html=True
                )

        st.markdown("---")
        st.markdown("#### Why this query works after inference")
        st.markdown("""
The query has this pattern:
```sparql
kg:Metformin  rdf:type     ?medType .
?policy       kg:coversMedicationType  ?medType .
```

- `kg:Metformin rdf:type ?medType` binds to **DiabetesMedication** (inferred)
- `?policy kg:coversMedicationType kg:DiabetesMedication` matches **JohnPolicy**
- The join succeeds → **COVERED** ✅

Without inference, `?medType` only binds to **OralAntidiabetic** (explicit).
No policy covers OralAntidiabetic → 0 rows.
""")

    with tab5:
        st.markdown("### Quiz — Module 5")
        q1 = st.radio(
            "What does OWL-RL inference do to the graph?",
            [
                "It validates data quality rules",
                "It deletes redundant triples",
                "It materialises all implied type assertions based on subClassOf chains",
                "It converts SPARQL queries to SQL",
            ], index=None
        )
        if q1:
            if "materialises" in q1:
                st.success("✅ Correct! OWL-RL expands the graph by deriving all implied rdf:type facts from the subClassOf hierarchy.")
            else:
                st.error("❌ OWL inference is about *deriving new facts*, not validating or deleting. It reads the taxonomy and adds implied type triples.")

        st.markdown("---")
        q2 = st.radio(
            "Without OWL inference, why does the coverage SPARQL query return 0 rows?",
            [
                "John has no policy in the graph",
                "The SPARQL syntax is wrong",
                "Metformin is only typed as OralAntidiabetic — not DiabetesMedication — so the join with JohnPolicy fails",
                "SPARQL cannot query RDF graphs",
            ], index=None
        )
        if q2:
            if "OralAntidiabetic" in q2:
                st.success("✅ Correct! The type `DiabetesMedication` is never stated explicitly for Metformin. Without inference, the join finds no match.")
            else:
                st.error("❌ All data is present. The missing piece is that `kg:Metformin a kg:DiabetesMedication` must be *inferred* from the subClassOf chain before the query can match.")
