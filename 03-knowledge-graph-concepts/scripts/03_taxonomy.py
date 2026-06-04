"""
Script 03 — Taxonomy
=====================
Demonstrates the is-a hierarchy: how rdfs:subClassOf chains classify
conditions and medications, enabling parent-level coverage queries.

Run: python scripts/03_taxonomy.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from rdflib import RDFS, URIRef
from shared.rdf_utils import load_ontology, get_class_hierarchy, uri_label, KG


def print_header(title: str):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def print_tree(hierarchy: dict, uri: str, indent: int = 0, prefix: str = ""):
    label = uri_label(uri)
    connector = "|-- " if indent > 0 else ""
    print(" " * indent + prefix + connector + label)
    children = sorted(hierarchy.get(uri, []))
    for i, child in enumerate(children):
        last = (i == len(children) - 1)
        new_prefix = prefix + ("    " if last else "|   ")
        print_tree(hierarchy, child, indent + 4, new_prefix if indent > 0 else "")


def show_condition_taxonomy(hierarchy: dict):
    print_header("Medical Condition Taxonomy")
    root = str(KG) + "MedicalCondition"
    print()
    print_tree(hierarchy, root)
    print()
    print("  Reading: Type2Diabetes IS-A Diabetes IS-A MedicalCondition")
    print("  John's diagnosis (Type2Diabetes) qualifies under all parent classes.")


def show_medication_taxonomy(hierarchy: dict):
    print_header("Medication Taxonomy")
    root = str(KG) + "Medication"
    print()
    print_tree(hierarchy, root)
    print()
    print("  Reading: OralAntidiabetic IS-A DiabetesMedication IS-A Medication")
    print("  Metformin (OralAntidiabetic) qualifies under DiabetesMedication.")
    print("  JohnPolicy covers DiabetesMedication -> Metformin is covered (via OWL).")


def show_ancestry(g, instance_uri: str, label: str):
    """Walk the subClassOf chain from a class URI up to root."""
    print(f"\n  Ancestry chain for {label}:")
    uri = instance_uri
    chain = []
    visited = set()
    while True:
        if uri in visited:
            break
        visited.add(uri)
        chain.append(uri_label(uri))
        parents = [
            str(p) for p in g.objects(URIRef(uri), RDFS.subClassOf)
            if str(p).startswith(str(KG))
        ]
        if not parents:
            break
        uri = parents[0]
    print("  " + " -> ".join(chain))


def show_taxonomy_value(g):
    print_header("Taxonomy Value: Why Classification Matters")

    instances = [
        (str(KG) + "Type2Diabetes",    "Type2Diabetes    (John's diagnosis)"),
        (str(KG) + "Type1Diabetes",    "Type1Diabetes    (Alice's diagnosis)"),
        (str(KG) + "Hypertension",     "Hypertension     (Bob's diagnosis)"),
        (str(KG) + "OralAntidiabetic", "OralAntidiabetic (Metformin's class)"),
        (str(KG) + "InsulinTherapy",   "InsulinTherapy   (Insulin's class)"),
        (str(KG) + "CardiacMedication","CardiacMedication (Lisinopril's class)"),
    ]

    for uri, label in instances:
        show_ancestry(g, uri, label)


def show_coverage_logic():
    print_header("How Taxonomy Enables Coverage Queries")

    print("""
  JohnPolicy covers: DiabetesMedication  (parent class)
  Metformin is:      OralAntidiabetic    (leaf class)

  Without taxonomy:  OralAntidiabetic != DiabetesMedication -> NOT covered
  With taxonomy:     OralAntidiabetic IS-A DiabetesMedication -> COVERED

  But this still requires OWL inference to materialise the implied type.
  Taxonomy provides the CHAIN. OWL (Module 5) TRAVERSES it.

  Query pattern:
    kg:Metformin  rdf:type  ?medType .   <- binds OralAntidiabetic (explicit)
                                            + DiabetesMedication (inferred by OWL)
    ?policy  kg:coversMedicationType  ?medType .  <- matches DiabetesMedication
    -> Coverage CONFIRMED
""")


def show_rdfs_triples(g):
    print_header("The Actual rdfs:subClassOf Triples (from ontology.ttl)")

    subclass_triples = [
        (str(s), str(o))
        for s, _, o in g.triples((None, RDFS.subClassOf, None))
        if str(s).startswith(str(KG)) and str(o).startswith(str(KG))
    ]

    print(f"\n  {'Subclass':<28} rdfs:subClassOf  {'Parent'}")
    print("  " + "-" * 60)
    for s, o in sorted(subclass_triples):
        print(f"  {uri_label(s):<28} rdfs:subClassOf  {uri_label(o)}")


def main():
    print("\n" + "#" * 60)
    print("  Project 3: Knowledge Graph Concepts")
    print("  Script 03 - Taxonomy")
    print("#" * 60)

    g = load_ontology()
    hierarchy = get_class_hierarchy(g)

    show_condition_taxonomy(hierarchy)
    show_medication_taxonomy(hierarchy)
    show_taxonomy_value(g)
    show_rdfs_triples(g)
    show_coverage_logic()

    print("\n" + "=" * 60)
    print("  Next: python scripts/04_rdf_triples.py")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
