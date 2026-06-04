"""
Script 05 — OWL Inference
==========================
Demonstrates OWL-RL deductive closure: how subClassOf chains are materialised,
and why the coverage query fails without inference and succeeds with it.

Run: python scripts/05_owl_inference.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from rdflib import RDF, RDFS, URIRef
from shared.rdf_utils import (
    load_graph, load_graph_with_inference,
    ask_sparql, run_sparql,
    sparql_coverage_ask, sparql_coverage_query,
    uri_label, KG,
)


def print_header(title: str):
    print("\n" + "=" * 65)
    print(f"  {title}")
    print("=" * 65)


def show_owl_concept():
    print_header("What OWL Inference Does")
    print("""
  OWL (Web Ontology Language) adds formal logic to RDF.
  The key rule for us is subClassOf transitivity:

    If A rdfs:subClassOf B, and B rdfs:subClassOf C,
    then anything typed as A is ALSO implicitly typed as C.

  Our taxonomy says:
    OralAntidiabetic  rdfs:subClassOf  DiabetesMedication
    DiabetesMedication rdfs:subClassOf  Medication

  After OWL-RL closure (DeductiveClosure):
    kg:Metformin  a  kg:OralAntidiabetic .   <- explicit
    kg:Metformin  a  kg:DiabetesMedication . <- inferred
    kg:Metformin  a  kg:Medication .         <- inferred
    kg:Metformin  a  owl:Thing .             <- inferred
""")


def compare_graph_sizes(g_plain, g_infer):
    print_header("Graph Size: Before vs After OWL-RL Closure")

    plain_count = len(list(g_plain))
    infer_count = len(list(g_infer))
    gained = infer_count - plain_count

    print(f"\n  Explicit triples (no inference) : {plain_count}")
    print(f"  After OWL-RL closure            : {infer_count}")
    print(f"  Inferred triples added          : {gained}")
    print(f"  Inference expansion ratio       : {infer_count/plain_count:.1f}x")


def show_metformin_types(g_plain, g_infer):
    print_header("Metformin's Types: Before vs After Inference")

    metformin_uri = URIRef(str(KG) + "Metformin")

    explicit = {
        uri_label(str(t))
        for t in g_plain.objects(metformin_uri, RDF.type)
        if str(t).startswith(str(KG))
    }
    all_types = {
        uri_label(str(t))
        for t in g_infer.objects(metformin_uri, RDF.type)
        if str(t).startswith(str(KG))
    }
    inferred = all_types - explicit

    print("\n  Explicit types (in instances.ttl):")
    for t in sorted(explicit):
        print(f"    [E] {t}")

    print("\n  Inferred types (after OWL-RL):")
    for t in sorted(inferred):
        print(f"    [I] {t}  <- inferred via subClassOf")

    print("\n  JohnPolicy covers: DiabetesMedication")
    overlap_explicit = explicit & {"DiabetesMedication"}
    overlap_inferred = all_types & {"DiabetesMedication"}

    if overlap_explicit:
        print("  [EXPLICIT] Metformin is explicitly a DiabetesMedication -> MATCH")
    elif overlap_inferred:
        print("  [INFERRED] Metformin is inferred as a DiabetesMedication -> MATCH OK")
    else:
        print("  [NONE] No match found even with inference -> NOT COVERED")


def show_inference_for_all(g_plain, g_infer):
    print_header("Inferred Types for All Key Instances")

    instances = [
        "Metformin", "Insulin", "Lisinopril",
        "JohnDiagnosis", "AliceDiagnosis", "BobDiagnosis",
    ]

    for inst in instances:
        uri = URIRef(str(KG) + inst)
        explicit = {
            uri_label(str(t))
            for t in g_plain.objects(uri, RDF.type)
            if str(t).startswith(str(KG))
        }
        all_types = {
            uri_label(str(t))
            for t in g_infer.objects(uri, RDF.type)
            if str(t).startswith(str(KG))
        }
        inferred = all_types - explicit

        if inferred:
            print(f"\n  {inst}")
            print(f"    Explicit : {', '.join(sorted(explicit))}")
            print(f"    Inferred : {', '.join(sorted(inferred))}")
        else:
            print(f"\n  {inst}")
            print(f"    Explicit : {', '.join(sorted(explicit))}")
            print(f"    Inferred : (none — no subClassOf chain above)")


def run_coverage_query(g, label: str):
    print(f"\n  [{label}]")
    covered = ask_sparql(g, sparql_coverage_ask())
    results = run_sparql(g, sparql_coverage_query())

    if covered and results:
        row = results[0]
        print(f"  RESULT  : YES — COVERED")
        print(f"  Person  : {row.get('personName','?')}")
        print(f"  Med     : {row.get('medication','?')}")
        print(f"  MedType : {row.get('medType','?')}  <- the matched type")
        print(f"  Policy  : {row.get('policyNumber','?')}")
    else:
        print("  RESULT  : NOT COVERED (0 rows returned)")
        print("  Reason  : Metformin is OralAntidiabetic, policy covers DiabetesMedication")
        print("           -> No matching type without inference")


def show_coverage_comparison(g_plain, g_infer):
    print_header("Coverage Query: Without vs With OWL Inference")

    print("""
  SPARQL ASK query:
    ASK {
        kg:John      kg:hasPolicy              ?policy .
        kg:Metformin rdf:type                  ?medType .
        ?policy      kg:coversMedicationType   ?medType .
    }
""")
    run_coverage_query(g_plain, "Without OWL inference")
    run_coverage_query(g_infer,  "With OWL-RL inference")


def show_python_code():
    print_header("The Python Code That Runs OWL Inference")

    print("""
  import owlrl
  from rdflib import Graph

  # Load ontology + instances
  g = Graph()
  g.parse("ontology.ttl", format="turtle")
  g.parse("instances.ttl", format="turtle")

  print("Before inference:", len(list(g)), "triples")

  # Apply OWL-RL deductive closure (in-place)
  owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)

  print("After inference:", len(list(g)), "triples")

  # Now Metformin has rdf:type DiabetesMedication (inferred)
""")


def main():
    print("\n" + "#" * 65)
    print("  Project 3: Knowledge Graph Concepts")
    print("  Script 05 - OWL Inference")
    print("#" * 65)

    print("\n  Loading graphs (inference takes ~5-10 seconds)...")
    g_plain = load_graph()
    g_infer = load_graph_with_inference()
    print("  Done.")

    show_owl_concept()
    compare_graph_sizes(g_plain, g_infer)
    show_metformin_types(g_plain, g_infer)
    show_inference_for_all(g_plain, g_infer)
    show_coverage_comparison(g_plain, g_infer)
    show_python_code()

    print("\n" + "=" * 65)
    print("  Next: python scripts/06_shacl_validation.py")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    main()
