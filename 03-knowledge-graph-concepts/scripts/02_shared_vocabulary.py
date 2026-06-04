"""
Script 02 — Shared Vocabulary
==============================
Demonstrates the unified vocabulary layer: mapping local terms from
hospital and insurance systems to 6 shared concepts.

Run: python scripts/02_shared_vocabulary.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from shared.rdf_utils import load_vocabulary


def print_header(title: str):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def show_unified_vocabulary(vocab: dict):
    print_header("The 6 Unified Concepts")

    for concept, details in vocab["unified_vocabulary"].items():
        maps = ", ".join(details["maps_from"])
        props = ", ".join(details["key_properties"])
        print(f"\n  {concept}")
        print(f"    Definition   : {details['definition']}")
        print(f"    Maps from    : {maps}")
        print(f"    Key props    : {props}")


def show_term_mappings(vocab: dict):
    print_header("Term Mappings: Source Systems -> Unified Vocabulary")

    for sys_key, sys_data in vocab["source_systems"].items():
        print(f"\n  [{sys_data['name']}] -> Unified")
        print(f"  {'Local Term':<22} {'Unified Concept':<22} {'Example'}")
        print("  " + "-" * 70)
        for term, info in sys_data["terms"].items():
            print(f"  {term:<22} {info['unified']:<22} {info['example']}")


def show_cross_system_query(vocab: dict):
    print_header("Cross-System Query — After Shared Vocabulary")

    print("\n  Question: 'Is John a Person?'")
    print("\n  Hospital system:")
    print("    John is stored as 'Patient'")
    print("    'Patient' maps to -> Person")
    print("    Result: YES, John is a Person")

    print("\n  Insurance system:")
    print("    John is stored as 'Member'")
    print("    'Member' maps to -> Person")
    print("    Result: YES, John is a Person")

    print("\n  -> Both systems now agree: John is a Person.")
    print("     Cross-system query SUCCEEDS.")


def show_vocabulary_limits():
    print_header("What Shared Vocabulary Does NOT Solve")

    gaps = [
        ("Classification",
         "Vocabulary knows 'Type2Diabetes' means MedicalCondition.",
         "It does NOT know Type2Diabetes IS-A Diabetes IS-A MedicalCondition.",
         "-> Taxonomy (Module 3) solves this."),
        ("Relationships",
         "Vocabulary knows 'Drug' maps to Medication.",
         "It does NOT know Metformin TREATS Diabetes.",
         "-> Ontology + RDF (Modules 4-5) solve this."),
        ("Coverage inference",
         "Vocabulary knows JohnPolicy exists.",
         "It does NOT know Metformin qualifies under DiabetesMedication coverage.",
         "-> OWL Inference (Module 5) solves this."),
    ]

    for i, (name, knows, not_knows, fix) in enumerate(gaps, 1):
        print(f"\n  Gap {i}: {name}")
        print(f"    Knows : {knows}")
        print(f"    NOT   : {not_knows}")
        print(f"    {fix}")


def main():
    print("\n" + "#" * 60)
    print("  Project 3: Knowledge Graph Concepts")
    print("  Script 02 - Shared Vocabulary")
    print("#" * 60)

    vocab = load_vocabulary()

    show_unified_vocabulary(vocab)
    show_term_mappings(vocab)
    show_cross_system_query(vocab)
    show_vocabulary_limits()

    print("\n" + "=" * 60)
    print("  Next: python scripts/03_taxonomy.py")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
