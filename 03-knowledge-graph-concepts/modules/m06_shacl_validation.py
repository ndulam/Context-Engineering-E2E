"""Module 6 — SHACL Validation"""
import streamlit as st

from rdflib import Graph, Namespace, RDF, RDFS, OWL, XSD, Literal, URIRef

from shared.styles import css, MODULE_INFO
from shared.rdf_utils import (
    load_graph, load_invalid_graph, validate,
    uri_label, KG, SHAPES_PATH,
)


# ── Descriptions of the 5 designed violations ────────────────────────────────

VIOLATIONS_EXPLAINED = [
    {
        "id": "PatientMissingName",
        "title": "Missing required name",
        "shape": "PersonShape",
        "rule": "sh:minCount 1 on kg:name",
        "data": "kg:PatientMissingName a kg:Person ;\n    kg:dateOfBirth \"1990-01-01\"^^xsd:date ;\n    kg:hasDiagnosis kg:SomeDiagnosis ;\n    kg:hasPolicy   kg:SomePolicy .",
        "why": "Every Person must have exactly one kg:name. This person has none — it cannot be identified.",
        "violation": "Property 'name' missing — minCount 1 violated.",
    },
    {
        "id": "PatientWithCarDiagnosis",
        "title": "Wrong class for diagnosis",
        "shape": "PersonShape",
        "rule": "sh:class kg:MedicalCondition on kg:hasDiagnosis",
        "data": "kg:CarDiagnosis a kg:Car .\n\nkg:PatientWithCarDiagnosis a kg:Person ;\n    kg:name        \"Wrong Patient\" ;\n    kg:dateOfBirth \"1985-06-15\"^^xsd:date ;\n    kg:hasDiagnosis kg:CarDiagnosis ;\n    kg:hasPolicy    kg:SomePolicy .",
        "why": "The SHACL shape requires that kg:hasDiagnosis points to a MedicalCondition. A Car is not a MedicalCondition.",
        "violation": "Value class is kg:Car, not kg:MedicalCondition.",
    },
    {
        "id": "PatientNoPolicy",
        "title": "No insurance policy",
        "shape": "PersonShape",
        "rule": "sh:minCount 1 on kg:hasPolicy",
        "data": "kg:PatientNoPolicy a kg:Person ;\n    kg:name         \"Uninsured Patient\" ;\n    kg:dateOfBirth  \"1970-04-20\"^^xsd:date ;\n    kg:hasDiagnosis kg:SomeDiagnosis .",
        "why": "PersonShape requires at least one kg:hasPolicy link. Without it, no coverage can ever be determined.",
        "violation": "Property 'hasPolicy' missing — minCount 1 violated.",
    },
    {
        "id": "MedicationNoDosage",
        "title": "Medication with no dosage",
        "shape": "MedicationShape",
        "rule": "sh:minCount 1 on kg:dosage",
        "data": "kg:MedicationNoDosage a kg:Medication ;\n    kg:genericName \"Mystery Drug\" ;\n    kg:treats      kg:SomeDiagnosis .",
        "why": "MedicationShape requires dosage. A medication without dosage cannot be safely prescribed — this is a data quality risk.",
        "violation": "Property 'dosage' missing — minCount 1 violated.",
    },
    {
        "id": "PolicyNoNumber",
        "title": "Policy without a policy number",
        "shape": "InsurancePolicyShape",
        "rule": "sh:minCount 1 on kg:policyNumber",
        "data": "kg:PolicyNoNumber a kg:InsurancePolicy ;\n    kg:coversMedicationType kg:DiabetesMedication .",
        "why": "Every InsurancePolicy must have a policyNumber (the unique identifier for claims). Without it, the policy cannot be referenced.",
        "violation": "Property 'policyNumber' missing — minCount 1 violated.",
    },
]


def render():
    info = MODULE_INFO[6]
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{info["color"]}">'
        f'{info["emoji"]} Module 6 — <b>{info["name"]}</b>: {info["tagline"]}'
        f'</div>', unsafe_allow_html=True
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Concept", "📐 The Shapes", "✅ Valid Data",
        "❌ Invalid Data", "🧠 Quiz"
    ])

    with tab1:
        st.markdown("### What is SHACL?")
        st.markdown("""
**SHACL** (Shapes Constraint Language) is the W3C standard for defining *data quality rules*
for RDF Knowledge Graphs.

Where OWL says *"what can be inferred"*, SHACL says *"what must be true"*.

Without SHACL, the graph can contain:
- Persons with no name (unidentifiable)
- Medications with no dosage (unsafe)
- Policies with no policy number (unclaimmable)
- A diagnosis linked to a Car instead of a MedicalCondition

SHACL **validates** the data graph against a *shapes graph* and reports every violation.
""")
        st.success(
            "**The insight:** OWL inference can derive the right answer from incomplete data. "
            "But if the *wrong* data is in the graph, inference derives the wrong answer — "
            "confidently and at scale. SHACL prevents bad data from entering."
        )
        st.markdown("---")
        st.markdown("### The three shapes in our graph")
        st.markdown("""
| Shape | Target class | Required properties |
|---|---|---|
| **PersonShape** | `kg:Person` | `name`, `dateOfBirth`, `hasDiagnosis` (→MedicalCondition), `hasPolicy` (→InsurancePolicy) |
| **MedicationShape** | `kg:Medication` | `genericName`, `dosage`, `treats` (→MedicalCondition) |
| **InsurancePolicyShape** | `kg:InsurancePolicy` | `policyNumber`, `coversMedicationType` |

SHACL checks: **is this property present?** (minCount) and **does it point to the right class?** (sh:class)
""")
        st.markdown("---")
        st.markdown("### How SHACL works in code")
        st.code("""import pyshacl
from rdflib import Graph

# Load data graph and shapes graph
data_graph   = Graph(); data_graph.parse("instances.ttl", format="turtle")
shapes_graph = Graph(); shapes_graph.parse("shapes.ttl",  format="turtle")

# Validate — inference=None means: only check explicit types
conforms, results_graph, report = pyshacl.validate(
    data_graph,
    shacl_graph=shapes_graph,
    inference=None,
    abort_on_first=False,
)

print("Conforms:", conforms)
if not conforms:
    print(report)  # human-readable violation report
""", language="python")

    with tab2:
        st.markdown("### The SHACL shapes file")
        st.markdown("Each shape is a *node shape* targeting a class. "
                    "Every instance of that class must satisfy all constraints.")

        shape_choice = st.selectbox(
            "View shape:",
            ["PersonShape", "MedicationShape", "InsurancePolicyShape"]
        )

        shapes = {
            "PersonShape": """kg:PersonShape a sh:NodeShape ;
    sh:targetClass kg:Person ;

    sh:property [
        sh:path     kg:name ;
        sh:minCount 1 ;  sh:maxCount 1 ;
        sh:datatype xsd:string ;
        sh:message  "Every Person must have exactly one name."
    ] ;

    sh:property [
        sh:path     kg:dateOfBirth ;
        sh:minCount 1 ;  sh:maxCount 1 ;
        sh:datatype xsd:date ;
        sh:message  "Every Person must have exactly one dateOfBirth."
    ] ;

    sh:property [
        sh:path     kg:hasDiagnosis ;
        sh:minCount 1 ;
        sh:class    kg:MedicalCondition ;
        sh:message  "Every Person must have at least one MedicalCondition diagnosis."
    ] ;

    sh:property [
        sh:path     kg:hasPolicy ;
        sh:minCount 1 ;
        sh:class    kg:InsurancePolicy ;
        sh:message  "Every Person must be linked to at least one InsurancePolicy."
    ] .""",

            "MedicationShape": """kg:MedicationShape a sh:NodeShape ;
    sh:targetClass kg:Medication ;

    sh:property [
        sh:path     kg:genericName ;
        sh:minCount 1 ;  sh:maxCount 1 ;
        sh:datatype xsd:string ;
        sh:message  "Every Medication must have exactly one genericName."
    ] ;

    sh:property [
        sh:path     kg:dosage ;
        sh:minCount 1 ;
        sh:datatype xsd:string ;
        sh:message  "Every Medication must specify a dosage."
    ] ;

    sh:property [
        sh:path     kg:treats ;
        sh:minCount 1 ;
        sh:class    kg:MedicalCondition ;
        sh:message  "Every Medication must treat at least one MedicalCondition."
    ] .""",

            "InsurancePolicyShape": """kg:InsurancePolicyShape a sh:NodeShape ;
    sh:targetClass kg:InsurancePolicy ;

    sh:property [
        sh:path     kg:policyNumber ;
        sh:minCount 1 ;  sh:maxCount 1 ;
        sh:datatype xsd:string ;
        sh:message  "Every InsurancePolicy must have exactly one policyNumber."
    ] ;

    sh:property [
        sh:path     kg:coversMedicationType ;
        sh:minCount 1 ;
        # Note: NO sh:class here — policies cover medication *classes*, not instances
        sh:message  "Every InsurancePolicy must cover at least one medication type."
    ] .""",
        }

        st.code(shapes[shape_choice], language="turtle")

        if shape_choice == "InsurancePolicyShape":
            st.info(
                "**Note:** `InsurancePolicyShape` deliberately has no `sh:class` on "
                "`coversMedicationType`. Why? Policies cover medication *classes* "
                "(e.g., `kg:DiabetesMedication`) not instances — and `sh:class` checks if the "
                "object is an *instance of* that class, which would fail for class-valued links."
            )

    with tab3:
        st.markdown("### Validate the valid data")
        st.markdown(
            "Our production instances (John, Alice, Bob, their medications, policies) "
            "should all pass SHACL validation."
        )

        if st.button("Run SHACL on valid data", type="primary"):
            with st.spinner("Validating…"):
                g = load_graph()
                conforms, report_text, violations = validate(g)

            if conforms:
                st.markdown(
                    '<div class="valid-card">✅ <b>Conforms: TRUE</b> — All shapes satisfied. '
                    '0 violations found.</div>', unsafe_allow_html=True
                )
                col1, col2, col3 = st.columns(3)
                col1.metric("Persons checked", 3)
                col2.metric("Medications checked", 3)
                col3.metric("Policies checked", 3)
            else:
                st.error(f"❌ Unexpected violations found ({len(violations)}). Check the data.")
                for v in violations:
                    st.markdown(f"- **{v['focus_node']}** / `{v['path']}`: {v['message']}")

            with st.expander("View raw SHACL report"):
                st.text(report_text[:3000])

    with tab4:
        st.markdown("### Validate the intentionally broken data")
        st.markdown(
            "We have 5 intentionally invalid instances in `data/invalid_instances.ttl`. "
            "SHACL should catch exactly 5 violations."
        )

        # Explain the violations first
        chosen_violation = st.selectbox(
            "Preview a violation:",
            [v["title"] for v in VIOLATIONS_EXPLAINED]
        )
        v_details = next(v for v in VIOLATIONS_EXPLAINED if v["title"] == chosen_violation)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Shape triggered:** `{v_details['shape']}`")
            st.markdown(f"**Rule:** `{v_details['rule']}`")
            st.markdown(f"**Why it fails:** {v_details['why']}")
        with col2:
            st.markdown("**The bad Turtle data:**")
            st.code(v_details["data"], language="turtle")

        st.markdown("---")

        if st.button("Run SHACL on invalid data", type="primary"):
            with st.spinner("Validating…"):
                g_bad = load_invalid_graph()
                conforms, report_text, violations = validate(g_bad)

            if not conforms:
                st.markdown(
                    f'<div class="violation-card">❌ <b>Conforms: FALSE</b> — '
                    f'{len(violations)} violation(s) found (expected 5).</div>',
                    unsafe_allow_html=True
                )
                st.markdown("#### Violations:")
                for i, v in enumerate(violations, 1):
                    st.markdown(
                        f'<div class="violation-card">'
                        f'<b>#{i} — {v["focus_node"]}</b> | path: <code>{v["path"]}</code><br>'
                        f'{v["message"]}</div>', unsafe_allow_html=True
                    )
            else:
                st.warning("Unexpectedly 0 violations — the invalid data may not have loaded correctly.")

            with st.expander("View raw SHACL report"):
                st.text(report_text[:4000])

        st.markdown("---")
        st.markdown("#### The 5 designed violations at a glance")
        for v in VIOLATIONS_EXPLAINED:
            st.markdown(
                f'<div style="display:flex;gap:12px;align-items:flex-start;'
                f'margin:4px 0;padding:8px 12px;background:#fff8f0;'
                f'border-left:3px solid #E74C3C;border-radius:4px">'
                f'<span style="color:#E74C3C;font-size:16px">❌</span>'
                f'<div><b>{v["title"]}</b> — shape: <code>{v["shape"]}</code>'
                f'<br><span style="color:#555;font-size:12px">{v["why"]}</span></div>'
                f'</div>', unsafe_allow_html=True
            )

    with tab5:
        st.markdown("### Quiz — Module 6")
        q1 = st.radio(
            "What is the primary role of SHACL in a Knowledge Graph?",
            [
                "To run SPARQL queries faster",
                "To infer new facts from the subClassOf hierarchy",
                "To enforce data quality by validating RDF data against constraint shapes",
                "To convert Turtle files to JSON",
            ], index=None
        )
        if q1:
            if "data quality" in q1.lower():
                st.success("✅ Correct! SHACL shapes define what valid data looks like and report every violation.")
            else:
                st.error("❌ SHACL is a validation layer, not a query optimiser, inference engine, or format converter.")

        st.markdown("---")
        q2 = st.radio(
            "Why does `InsurancePolicyShape` NOT use `sh:class kg:Medication` on the "
            "`coversMedicationType` property?",
            [
                "Because SHACL doesn't support sh:class",
                "Because policies cover medication classes (e.g., kg:DiabetesMedication), not instances — and sh:class checks if the value is an instance of the named class",
                "Because it would be too slow",
                "Because coversMedicationType doesn't exist in the ontology",
            ], index=None
        )
        if q2:
            if "classes" in q2.lower() and "instances" in q2.lower():
                st.success("✅ Correct! `sh:class` checks instance membership. Policies link to classes, so the check would incorrectly fail.")
            else:
                st.error("❌ The distinction is class-valued vs instance-valued links. SHACL's `sh:class` tests whether the value is an *instance* of the named class — not a class itself.")
