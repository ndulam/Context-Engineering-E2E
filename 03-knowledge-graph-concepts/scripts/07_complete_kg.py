"""
Script 07 — The Complete Knowledge Graph
=========================================
Puts all 6 layers together and runs the full SPARQL traversal
that answers John's coverage question.

Run:
  python scripts/07_complete_kg.py
  python scripts/07_complete_kg.py --all-patients   # show coverage for Alice and Bob too
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from rdflib import URIRef, RDF
from shared.rdf_utils import (
    load_graph, load_graph_with_inference, validate,
    ask_sparql, run_sparql,
    sparql_coverage_ask, sparql_coverage_query,
    uri_label, KG,
)


FULL_SPARQL = """
PREFIX kg:   <http://kg-concepts.org/>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?personName ?medicationName ?diagnosisCode
       ?medType ?policyNumber ?coverageType ?covered
WHERE {
    kg:John  kg:name           ?personName .
    kg:John  kg:hasDiagnosis   ?diagnosis .
    ?diagnosis  kg:icdCode     ?diagnosisCode .
    kg:John  kg:hasPolicy      ?policy .
    ?policy  kg:policyNumber   ?policyNumber .
    ?policy  kg:coverageType   ?coverageType .

    kg:Metformin  rdf:type     ?medType .
    ?policy       kg:coversMedicationType  ?medType .

    kg:Metformin  rdfs:label   ?medicationName .

    BIND ("YES - COVERED" AS ?covered)
}
LIMIT 1
"""

ALL_PATIENTS_SPARQL = """
PREFIX kg:   <http://kg-concepts.org/>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?personName ?medication ?diagCode ?medType ?polNum ?covered
WHERE {
    ?person  a               kg:Person .
    ?person  kg:name         ?personName .
    ?person  kg:hasDiagnosis ?diag .
    ?diag    kg:icdCode      ?diagCode .
    ?person  kg:hasPolicy    ?policy .
    ?policy  kg:policyNumber ?polNum .

    ?med     rdf:type        ?medType .
    ?policy  kg:coversMedicationType  ?medType .
    ?med     kg:treats       ?diag .
    ?med     rdfs:label      ?medication .

    BIND ("COVERED" AS ?covered)
}
ORDER BY ?personName
"""


def print_header(title: str):
    print("\n" + "=" * 65)
    print(f"  {title}")
    print("=" * 65)


def show_layer_recap():
    print_header("The Complete Semantic Stack — Layer Recap")

    layers = [
        (1, "Raw Data",          "Hospital + Insurance in isolation"),
        (2, "Shared Vocabulary", "Patient/Member -> Person across systems"),
        (3, "Taxonomy",          "Type2Diabetes subClassOf Diabetes subClassOf MedicalCondition"),
        (4, "RDF Triples",       "Every fact as Subject-Predicate-Object"),
        (5, "OWL Inference",     "Metformin inferred as DiabetesMedication"),
        (6, "SHACL Validation",  "Bad data blocked before it corrupts the graph"),
        (7, "Complete KG",       "SPARQL answers John's question"),
    ]

    for num, name, desc in layers:
        print(f"\n  Layer {num}: {name}")
        print(f"    -> {desc}")


def step1_validate(g):
    print_header("Step 1/4: SHACL Validation (Layer 6)")
    conforms, _, violations = validate(g)

    if conforms:
        print("\n  [PASS] Data conforms to all SHACL shapes.")
        print("         Proceeding to inference and query.")
    else:
        print(f"\n  [FAIL] {len(violations)} SHACL violation(s) found!")
        for v in violations:
            print(f"         - {v['focus_node']}: {v['message'][:60]}")
        print("  WARNING: Querying invalid data may produce incorrect results.")

    return conforms


def step2_inference(g_plain, g_infer):
    print_header("Step 2/4: OWL-RL Inference (Layer 5)")

    plain_count = len(list(g_plain))
    infer_count = len(list(g_infer))

    print(f"\n  Triples before inference : {plain_count}")
    print(f"  Triples after inference  : {infer_count}")
    print(f"  Inferred triples added   : {infer_count - plain_count}")

    # Show Metformin's new types
    metformin_uri = URIRef(str(KG) + "Metformin")
    explicit = {
        uri_label(str(t))
        for t in g_plain.objects(metformin_uri, RDF.type)
        if str(t).startswith(str(KG))
    }
    inferred = {
        uri_label(str(t))
        for t in g_infer.objects(metformin_uri, RDF.type)
        if str(t).startswith(str(KG))
    } - explicit

    print(f"\n  Metformin's explicit types : {', '.join(sorted(explicit))}")
    print(f"  Metformin's inferred types : {', '.join(sorted(inferred))}")
    print("\n  Key inference: Metformin a DiabetesMedication <- enables coverage match")


def step3_query(g_infer):
    print_header("Step 3/4: SPARQL Traversal (Layer 7)")

    print("\n  Running coverage query for John...")
    results = run_sparql(g_infer, FULL_SPARQL)

    if results:
        row = results[0]
        print(f"\n  ANSWER: {row.get('covered','?')}")
        print(f"\n  Evidence trail:")
        print(f"    Person         : {row.get('personName','?')}")
        print(f"    Diagnosis code : {row.get('diagnosisCode','?')}")
        print(f"    Medication     : {row.get('medicationName','?')}")
        print(f"    Matched type   : {row.get('medType','?')}  <- inferred by OWL")
        print(f"    Policy number  : {row.get('policyNumber','?')}")
        print(f"    Coverage type  : {row.get('coverageType','?')}")
        return True
    else:
        print("\n  ANSWER: NOT COVERED (0 rows returned)")
        print("  This should not happen with inference applied.")
        return False


def step4_compare(g_plain, g_infer):
    print_header("Step 4/4: Before vs After Comparison")

    plain_covered = ask_sparql(g_plain, sparql_coverage_ask())
    infer_covered = ask_sparql(g_infer, sparql_coverage_ask())

    print(f"\n  Without OWL inference : {'COVERED' if plain_covered else 'NOT COVERED'}")
    print(f"  With OWL inference    : {'COVERED' if infer_covered else 'NOT COVERED'}")
    print(f"\n  The difference: Metformin's inferred type DiabetesMedication")
    print(f"  makes the SPARQL join succeed. Without it, 0 rows.")


def show_all_patients(g_infer):
    print_header("Coverage for All Patients (--all-patients)")

    results = run_sparql(g_infer, ALL_PATIENTS_SPARQL)

    if results:
        print(f"\n  {'Person':<20} {'Medication':<22} {'ICD':<6} {'Type':<26} {'Policy':<14} {'Status'}")
        print("  " + "-" * 100)
        for row in results:
            print(
                f"  {row.get('personName','?'):<20}"
                f" {row.get('medication','?'):<22}"
                f" {row.get('diagCode','?'):<6}"
                f" {row.get('medType','?'):<26}"
                f" {row.get('polNum','?'):<14}"
                f" {row.get('covered','?')}"
            )
    else:
        print("\n  No covered medications found.")


def show_final_stats(g_plain, g_infer):
    print_header("Complete KG Statistics")

    print(f"\n  Explicit triples        : {len(list(g_plain))}")
    print(f"  Post-inference triples  : {len(list(g_infer))}")
    print(f"  Classes in taxonomy     : 11")
    print(f"  Persons in graph        : 3 (John, Alice, Bob)")
    print(f"  Medications             : 3 (Metformin, Insulin, Lisinopril)")
    print(f"  SHACL shapes            : 3")
    print(f"  SPARQL query latency    : ~milliseconds (after closure)")


def main():
    parser = argparse.ArgumentParser(description="Complete Knowledge Graph demo")
    parser.add_argument("--all-patients", action="store_true",
                        help="Show coverage for all 3 patients")
    args = parser.parse_args()

    print("\n" + "#" * 65)
    print("  Project 3: Knowledge Graph Concepts")
    print("  Script 07 - The Complete Knowledge Graph")
    print("#" * 65)

    show_layer_recap()

    print("\n  Loading graphs (inference ~5-10s)...")
    g_plain = load_graph()
    g_infer = load_graph_with_inference()
    print("  Done.")

    step1_validate(g_plain)
    step2_inference(g_plain, g_infer)
    step3_query(g_infer)
    step4_compare(g_plain, g_infer)

    if args.all_patients:
        show_all_patients(g_infer)

    show_final_stats(g_plain, g_infer)

    print("\n" + "=" * 65)
    print("  Complete! Run the Streamlit app for interactive exploration:")
    print("  streamlit run 03-knowledge-graph-concepts/app.py")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    main()
