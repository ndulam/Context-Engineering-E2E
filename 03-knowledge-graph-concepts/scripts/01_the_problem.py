"""
Script 01 — The Problem: Data in Silos
=======================================
Demonstrates the core problem: two healthcare systems with incompatible
terminology that cannot answer a simple cross-system question.

Run: python scripts/01_the_problem.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from shared.rdf_utils import load_vocabulary


def print_header(title: str):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def show_two_systems(vocab: dict):
    print_header("Module 1: The Two Siloed Systems")

    for sys_key, sys_data in vocab["source_systems"].items():
        print(f"\n  [{sys_data['name']}] ({sys_data['system']})")
        print("  " + "-" * 40)
        for term, info in sys_data["terms"].items():
            print(f"    {term:<20} -> {info['unified']:<22} | {info['example']}")


def simulate_failed_query():
    print_header("Failed Cross-System Query: 'Is John's Metformin covered?'")

    print("\n  Hospital query:")
    print('    SELECT * WHERE patient = "John Smith"')
    print("    -> Found: Patient John Smith")
    print("    -> Diagnosis: Type 2 Diabetes")
    print("    -> Drug: Metformin 500mg")

    print("\n  Insurance query:")
    print('    SELECT * WHERE member = "John Smith"')
    print('    -> Looking for "Patient"... NOT FOUND')
    print('    -> Looking for "Diagnosis"... NOT FOUND')
    print("    -> CANNOT ANSWER THE QUESTION")

    print("\n  [!] Result: Query fails.")
    print("      The hospital knows John. The insurer knows John.")
    print("      But the computers cannot recognise they are talking")
    print("      about the same person: one says 'Patient', one says 'Member'.")


def show_why_ai_alone_fails():
    print_header("Why AI Alone Cannot Solve This")

    reasons = [
        ("Guessing is not governance",
         "An LLM can guess Patient~=Member but cannot enforce it at scale."),
        ("Probabilistic != certain",
         "A KG definitively states: Patient, Member, Covered Party = Person."),
        ("Consistency",
         "Thousands of queries/day require consistent, not probabilistic, answers."),
        ("Auditability",
         "Healthcare requires: WHY was this answer given? LLM guesses have no provenance."),
    ]
    for i, (title, detail) in enumerate(reasons, 1):
        print(f"\n  {i}. {title}")
        print(f"     {detail}")


def show_solution_layers():
    print_header("The 6 Solution Layers")

    layers = [
        (2, "Shared Vocabulary", "Patient/Member/Covered Party -> Person"),
        (3, "Taxonomy",          "Type2Diabetes is-a Diabetes is-a MedicalCondition"),
        (4, "RDF Triples",       "John hasDiagnosis JohnDiagnosis (machine-readable)"),
        (5, "OWL Inference",     "Metformin inferred as DiabetesMedication"),
        (6, "SHACL Validation",  "Bad data rejected before it corrupts answers"),
        (7, "Complete KG",       "SPARQL query answers John's question in one step"),
    ]

    for mod, name, desc in layers:
        print(f"\n  Module {mod}: {name}")
        print(f"    -> {desc}")


def main():
    print("\n" + "#" * 60)
    print("  Project 3: Knowledge Graph Concepts")
    print("  Script 01 - The Problem: Data in Silos")
    print("#" * 60)

    vocab = load_vocabulary()

    show_two_systems(vocab)
    simulate_failed_query()
    show_why_ai_alone_fails()
    show_solution_layers()

    print("\n" + "=" * 60)
    print("  Next: python scripts/02_shared_vocabulary.py")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
