"""
Script 06 — SHACL Validation
==============================
Demonstrates SHACL data quality validation: runs shapes against both
valid production data (should pass) and intentionally broken data (5 violations).

Run: python scripts/06_shacl_validation.py
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from shared.rdf_utils import (
    load_graph, load_invalid_graph, validate,
)


def print_header(title: str):
    print("\n" + "=" * 65)
    print(f"  {title}")
    print("=" * 65)


def show_shacl_concept():
    print_header("What SHACL Does")
    print("""
  SHACL (Shapes Constraint Language) defines data quality rules for RDF.
  Every shape targets a class and specifies what valid instances MUST have.

  Our three shapes:

  PersonShape        (targets kg:Person)
    - kg:name        : exactly 1, xsd:string
    - kg:dateOfBirth : exactly 1, xsd:date
    - kg:hasDiagnosis: at least 1, class = kg:MedicalCondition
    - kg:hasPolicy   : at least 1, class = kg:InsurancePolicy

  MedicationShape    (targets kg:Medication)
    - kg:genericName : exactly 1, xsd:string
    - kg:dosage      : at least 1, xsd:string
    - kg:treats      : at least 1, class = kg:MedicalCondition

  InsurancePolicyShape (targets kg:InsurancePolicy)
    - kg:policyNumber         : exactly 1, xsd:string
    - kg:coversMedicationType : at least 1
""")


def show_shapes_turtle():
    print_header("SHACL Shapes Turtle Snippet")
    print("""
  @prefix sh: <http://www.w3.org/ns/shacl#> .
  @prefix kg: <http://kg-concepts.org/> .

  kg:PersonShape a sh:NodeShape ;
      sh:targetClass kg:Person ;

      sh:property [
          sh:path     kg:name ;
          sh:minCount 1 ; sh:maxCount 1 ;
          sh:datatype xsd:string ;
          sh:message  "Every Person must have exactly one name."
      ] ;

      sh:property [
          sh:path     kg:hasDiagnosis ;
          sh:minCount 1 ;
          sh:class    kg:MedicalCondition ;
          sh:message  "Every Person must have at least one MedicalCondition."
      ] .
""")


def validate_and_report(label: str, g, expected_violations: int = 0):
    print(f"\n  [{label}]")
    conforms, report_text, violations = validate(g)

    if conforms:
        print(f"  RESULT    : CONFORMS - True (0 violations)")
        print(f"  Expected  : {expected_violations} violations")
        if expected_violations == 0:
            print("  Status    : OK - valid data passes as expected")
        else:
            print(f"  Status    : UNEXPECTED - expected {expected_violations} violations")
    else:
        print(f"  RESULT    : CONFORMS - False ({len(violations)} violation(s))")
        print(f"  Expected  : {expected_violations} violations")

        for i, v in enumerate(violations, 1):
            print(f"\n    Violation #{i}:")
            print(f"      Node    : {v['focus_node']}")
            print(f"      Path    : {v['path']}")
            print(f"      Message : {v['message'][:80]}")

    return conforms, violations


def show_5_violations_explained():
    print_header("The 5 Designed Violations (in invalid_instances.ttl)")

    violations = [
        ("PatientMissingName",       "PersonShape",          "kg:name",
         "Person has no name — cannot be identified"),
        ("PatientWithCarDiagnosis",  "PersonShape",          "kg:hasDiagnosis",
         "hasDiagnosis points to kg:Car (not a MedicalCondition)"),
        ("PatientNoPolicy",          "PersonShape",          "kg:hasPolicy",
         "Person has no insurance policy — coverage cannot be checked"),
        ("MedicationNoDosage",       "MedicationShape",      "kg:dosage",
         "Medication has no dosage — unsafe to prescribe"),
        ("PolicyNoNumber",           "InsurancePolicyShape", "kg:policyNumber",
         "Policy has no policyNumber — cannot be referenced in claims"),
    ]

    for i, (node, shape, path, reason) in enumerate(violations, 1):
        print(f"\n  #{i}: {node}")
        print(f"    Shape   : {shape}")
        print(f"    Path    : {path}")
        print(f"    Reason  : {reason}")


def show_why_inference_none():
    print_header("Why We Use inference=None in pyshacl.validate()")
    print("""
  Calling pyshacl.validate() with inference="rdfs" would cause RDFS to
  automatically infer types from rdfs:domain declarations. For example:

    kg:name rdfs:domain kg:Person .

  This means ANY node that has a kg:name triple is inferred to be a kg:Person.
  Our HealthcareProviders (Dr. Chen, Dr. Patel) have kg:name triples.

  With inference="rdfs":
    DrChen inferred as kg:Person -> PersonShape applied -> FAILS (no dateOfBirth)

  With inference=None:
    DrChen is only a kg:HealthcareProvider -> PersonShape not applied -> OK

  The lesson: SHACL validates what you EXPLICITLY typed, not what could be inferred.
  OWL handles inference. SHACL handles validation of explicit data.
""")


def main():
    parser = argparse.ArgumentParser(description="SHACL Validation demo")
    parser.add_argument("--verbose", action="store_true", help="Show raw SHACL report")
    args = parser.parse_args()

    print("\n" + "#" * 65)
    print("  Project 3: Knowledge Graph Concepts")
    print("  Script 06 - SHACL Validation")
    print("#" * 65)

    show_shacl_concept()
    show_shapes_turtle()
    show_5_violations_explained()

    print_header("Running SHACL Validation")

    print("\n  Loading valid data (ontology + instances.ttl)...")
    g_valid = load_graph()
    conforms_valid, _ = validate_and_report(
        "Valid production data", g_valid, expected_violations=0
    )

    print("\n  Loading invalid data (ontology + invalid_instances.ttl)...")
    g_invalid = load_invalid_graph()
    conforms_invalid, violations = validate_and_report(
        "Invalid data (5 designed violations)", g_invalid, expected_violations=5
    )

    show_why_inference_none()

    print_header("Summary")
    print(f"\n  Valid data   : {'PASS' if conforms_valid  else 'FAIL'} (expected PASS)")
    print(f"  Invalid data : {'FAIL (as designed)' if not conforms_invalid else 'PASS (unexpected)'}")
    print(f"  Violations detected: {len(violations)}/5 expected")
    print("""
  Without SHACL:
    Invalid data enters the graph silently.
    OWL inference and SPARQL queries produce wrong answers — confidently.

  With SHACL:
    Data quality enforced at the gate.
    The KG only contains what it can trust.
""")

    print("\n" + "=" * 65)
    print("  Next: python scripts/07_complete_kg.py")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    main()
