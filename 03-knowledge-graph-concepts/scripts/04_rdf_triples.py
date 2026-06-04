"""
Script 04 — RDF Triples
========================
Demonstrates the RDF layer: loading the graph, inspecting triples,
and showing how Subject-Predicate-Object encodes every fact.

Run: python scripts/04_rdf_triples.py
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from rdflib import RDF, RDFS, URIRef, Literal
from shared.rdf_utils import (
    load_graph, triples_as_dicts, run_sparql, uri_label, KG,
)


def print_header(title: str):
    print("\n" + "=" * 65)
    print(f"  {title}")
    print("=" * 65)


def show_triple_format():
    print_header("The RDF Triple Format: Subject -> Predicate -> Object")

    examples = [
        ("kg:John",        "rdf:type",           "kg:Person",          "type declaration"),
        ("kg:John",        "kg:name",            '"John Smith"',        "datatype property (literal)"),
        ("kg:John",        "kg:hasDiagnosis",    "kg:JohnDiagnosis",   "object property (URI)"),
        ("kg:Metformin",   "rdf:type",           "kg:OralAntidiabetic","type declaration"),
        ("kg:Metformin",   "kg:treats",          "kg:JohnDiagnosis",   "object property (URI)"),
        ("kg:JohnPolicy",  "kg:coversMedicationType", "kg:DiabetesMedication", "object property (URI)"),
        ("kg:John",        "kg:hasPolicy",       "kg:JohnPolicy",      "object property (URI)"),
    ]

    print(f"\n  {'Subject':<22} {'Predicate':<28} {'Object':<26} Type")
    print("  " + "-" * 85)
    for s, p, o, t in examples:
        print(f"  {s:<22} {p:<28} {o:<26} {t}")


def show_turtle_syntax():
    print_header("Turtle (.ttl) Syntax — W3C Standard for RDF")

    print("""
  @prefix kg:  <http://kg-concepts.org/> .
  @prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
  @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

  # Type declaration — 'a' is shorthand for rdf:type
  kg:John  a  kg:Person .

  # Datatype properties — literal values
  kg:John  kg:name         "John Smith" .
  kg:John  kg:dateOfBirth  "1975-03-15"^^xsd:date .

  # Object properties — links to other URIs
  kg:John  kg:hasDiagnosis  kg:JohnDiagnosis .
  kg:John  kg:hasPolicy     kg:JohnPolicy .

  # Semicolon shorthand for multiple predicates on same subject
  kg:Metformin  a  kg:OralAntidiabetic ;
      kg:genericName   "Metformin Hydrochloride" ;
      kg:dosage        "500mg twice daily" ;
      kg:treats        kg:JohnDiagnosis .
""")


def show_graph_stats(g):
    print_header("Graph Statistics (ontology + instances, no inference)")

    all_triples = list(g)
    type_triples = [(s, p, o) for s, p, o in g.triples((None, RDF.type, None))]
    literal_triples = [(s, p, o) for s, p, o in g if isinstance(o, Literal)]
    object_triples = [
        (s, p, o) for s, p, o in g
        if isinstance(o, URIRef) and str(p) != str(RDF.type)
    ]

    print(f"\n  Total triples          : {len(all_triples)}")
    print(f"  Type declarations      : {len(type_triples)}")
    print(f"  Datatype prop triples  : {len(literal_triples)}")
    print(f"  Object prop triples    : {len(object_triples)}")
    print(f"  (excludes OWL ontology triples in counts)")


def show_instance_triples(g):
    print_header("Instance Triples (key facts — no ontology)")

    triples = triples_as_dicts(g, exclude_ontology=True, exclude_bnodes=True)

    # Show most interesting predicates
    focus_preds = {"type", "name", "hasDiagnosis", "hasPolicy", "treats",
                   "coversMedicationType", "coversConditionType", "genericName",
                   "dosage", "prescribedBy", "icdCode", "policyNumber"}

    filtered = [t for t in triples if t["p_label"] in focus_preds]

    print(f"\n  {'Subject':<22} {'Predicate':<26} {'Object'}")
    print("  " + "-" * 72)
    for t in sorted(filtered, key=lambda x: (x["s_label"], x["p_label"])):
        print(f"  {t['s_label']:<22} {t['p_label']:<26} {t['o_label']}")


def show_sparql_demo(g):
    print_header("SPARQL Queries on the Raw Triple Graph")

    queries = [
        (
            "All persons and their names",
            """SELECT ?person ?name WHERE {
    ?person a kg:Person .
    ?person kg:name ?name .
}"""
        ),
        (
            "All medications and their diagnoses they treat",
            """SELECT ?med ?dosage ?diag WHERE {
    ?med a ?medClass .
    ?med kg:dosage ?dosage .
    ?med kg:treats ?diag .
}"""
        ),
        (
            "Coverage: what does each policy cover?",
            """SELECT ?policy ?polNum ?medType WHERE {
    ?policy a kg:InsurancePolicy .
    ?policy kg:policyNumber ?polNum .
    ?policy kg:coversMedicationType ?medType .
}"""
        ),
    ]

    for label, query in queries:
        print(f"\n  Query: {label}")
        print("  " + "-" * 55)
        results = run_sparql(g, query)
        if results:
            # Print header row
            headers = list(results[0].keys())
            print("  " + " | ".join(f"{h:<20}" for h in headers))
            print("  " + "-" * (len(headers) * 22))
            for row in results:
                print("  " + " | ".join(f"{row.get(h,''):<20}" for h in headers))
        else:
            print("  (no results)")


def main():
    parser = argparse.ArgumentParser(description="RDF Triples demo")
    parser.add_argument("--sparql", action="store_true", help="Run SPARQL demos")
    args = parser.parse_args()

    print("\n" + "#" * 65)
    print("  Project 3: Knowledge Graph Concepts")
    print("  Script 04 - RDF Triples")
    print("#" * 65)

    g = load_graph()

    show_triple_format()
    show_turtle_syntax()
    show_graph_stats(g)
    show_instance_triples(g)

    if args.sparql:
        show_sparql_demo(g)
    else:
        print("\n  Tip: run with --sparql to see SPARQL query demos.")

    print("\n" + "=" * 65)
    print("  Next: python scripts/05_owl_inference.py")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    main()
