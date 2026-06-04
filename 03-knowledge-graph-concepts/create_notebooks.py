"""
create_notebooks.py — Generate Jupyter notebooks for Project 3
===============================================================
Creates one notebook per module in the notebooks/ directory.

Run: python create_notebooks.py
"""
import io
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import nbformat
from nbformat.v4 import new_notebook, new_markdown_cell, new_code_cell


NOTEBOOKS_DIR = os.path.join(os.path.dirname(__file__), "notebooks")


def md(text: str):
    return new_markdown_cell(text)


def code(text: str):
    return new_code_cell(text.strip())


def setup_cell() -> str:
    return """
import sys, os
# Add project root to path so shared modules are importable
sys.path.insert(0, os.path.abspath(".."))
"""


# ── Notebook definitions ──────────────────────────────────────────────────────

def nb_01():
    nb = new_notebook()
    nb.cells = [
        md("# Module 1 — The Problem: Data in Silos\n\n"
           "John visits City General Hospital, is diagnosed with Type 2 Diabetes, "
           "and is prescribed Metformin. He asks his insurance company: "
           "**'Will my policy cover this medication?'**\n\n"
           "This notebook demonstrates why that simple question fails without "
           "structured semantic infrastructure."),
        code(setup_cell()),
        code("""from shared.rdf_utils import load_vocabulary
vocab = load_vocabulary()
print("Vocabulary loaded:", list(vocab.keys()))
"""),
        md("## The Two Siloed Systems"),
        code("""for sys_key, sys_data in vocab["source_systems"].items():
    print(f"\\n[{sys_data['name']}] ({sys_data['system']})")
    for term, info in sys_data["terms"].items():
        print(f"  {term:<20} -> {info['unified']:<22}  | {info['example']}")
"""),
        md("## Failed Cross-System Query"),
        code("""print("Hospital query:  SELECT * WHERE patient = 'John Smith'")
print("  -> Found: Patient John Smith, Diagnosis: Type 2 Diabetes, Drug: Metformin 500mg")
print()
print("Insurance query: SELECT * WHERE member = 'John Smith'")
print("  -> Looking for 'Patient'... NOT FOUND")
print("  -> Looking for 'Diagnosis'... NOT FOUND")
print("  -> CANNOT ANSWER THE QUESTION")
"""),
        md("## Why AI Alone Cannot Fix This\n\n"
           "An LLM can *guess* that Patient and Member might refer to the same concept. "
           "But guessing at scale is not governance. Healthcare requires certainty, "
           "auditability, and enforced correctness.\n\n"
           "The fix is a **Knowledge Graph** built layer by layer over 6 modules."),
        code("""layers = [
    (2, "Shared Vocabulary", "Patient/Member/Covered Party -> Person"),
    (3, "Taxonomy",          "Type2Diabetes is-a Diabetes is-a MedicalCondition"),
    (4, "RDF Triples",       "Machine-readable Subject-Predicate-Object facts"),
    (5, "OWL Inference",     "Metformin inferred as DiabetesMedication"),
    (6, "SHACL Validation",  "Bad data blocked at the gate"),
    (7, "Complete KG",       "SPARQL answers John's question"),
]
for mod, name, desc in layers:
    print(f"Module {mod}: {name} -> {desc}")
"""),
    ]
    return nb


def nb_02():
    nb = new_notebook()
    nb.cells = [
        md("# Module 2 — Shared Vocabulary\n\n"
           "A shared vocabulary maps local terms (Patient, Member, Drug) from different "
           "systems to unified concepts (Person, Medication). This is the governance layer "
           "that makes cross-system queries possible."),
        code(setup_cell()),
        code("""from shared.rdf_utils import load_vocabulary
vocab = load_vocabulary()
unified = vocab["unified_vocabulary"]
print(f"Unified vocabulary has {len(unified)} concepts:", list(unified.keys()))
"""),
        md("## The 6 Unified Concepts"),
        code("""for concept, details in unified.items():
    maps = ", ".join(details["maps_from"])
    print(f"\\n{concept}")
    print(f"  Definition : {details['definition']}")
    print(f"  Maps from  : {maps}")
    print(f"  Properties : {', '.join(details['key_properties'])}")
"""),
        md("## Term Mappings: Source -> Unified"),
        code("""for sys_key, sys_data in vocab["source_systems"].items():
    print(f"\\n{sys_data['name']}:")
    for term, info in sys_data["terms"].items():
        unified_concept = info["unified"]
        color = unified.get(unified_concept, {}).get("color", "?")
        print(f"  {term:<22} -> {unified_concept}")
"""),
        md("## What Shared Vocabulary Does NOT Provide\n\n"
           "A vocabulary defines what terms *mean*. It does not define how they *relate*.\n\n"
           "- It does not know Type2Diabetes **is-a** Diabetes (that's Taxonomy, Module 3)\n"
           "- It does not know Metformin **treats** Diabetes (that's Ontology + OWL, Modules 4–5)"),
        code("""# Demonstrate the vocabulary-only gap
# If JohnPolicy covers 'Diabetes' and John has 'Type2Diabetes'...
# Does the vocabulary alone know Type2Diabetes qualifies?

concept_for_type2 = unified.get("MedicalCondition", {})
print("MedicalCondition definition:", concept_for_type2.get("definition","?"))
print()
print("'Type2Diabetes' is NOT listed as a source term for MedicalCondition.")
print("The vocabulary treats it as a single level. Hierarchy requires Taxonomy (Module 3).")
"""),
    ]
    return nb


def nb_03():
    nb = new_notebook()
    nb.cells = [
        md("# Module 3 — Taxonomy\n\n"
           "A taxonomy adds the **is-a** (subClassOf) relationship. "
           "`Type2Diabetes rdfs:subClassOf Diabetes rdfs:subClassOf MedicalCondition` "
           "means anything typed as Type2Diabetes is implicitly a MedicalCondition."),
        code(setup_cell()),
        code("""from rdflib import RDFS, URIRef
from shared.rdf_utils import load_ontology, get_class_hierarchy, uri_label, KG

g = load_ontology()
hierarchy = get_class_hierarchy(g)
print(f"subClassOf relationships: {sum(len(v) for v in hierarchy.values())}")
"""),
        md("## Medical Condition Taxonomy"),
        code("""def print_tree(h, uri, indent=0):
    children = sorted(h.get(uri, []))
    connector = "|-- " if indent > 0 else ""
    print(" " * indent + connector + uri_label(uri))
    for child in children:
        print_tree(h, child, indent + 4)

print("MedicalCondition taxonomy:")
print_tree(hierarchy, str(KG) + "MedicalCondition")
"""),
        md("## Medication Taxonomy"),
        code("""print("Medication taxonomy:")
print_tree(hierarchy, str(KG) + "Medication")
"""),
        md("## Ancestry Chain — Tracing up to Root"),
        code("""def get_ancestry(g, cls_label):
    uri = str(KG) + cls_label
    chain = [cls_label]
    visited = set()
    while True:
        if uri in visited: break
        visited.add(uri)
        parents = [str(p) for p in g.objects(URIRef(uri), RDFS.subClassOf)
                   if str(p).startswith(str(KG))]
        if not parents: break
        uri = parents[0]
        chain.append(uri_label(uri))
    return chain

for cls in ["Type2Diabetes", "OralAntidiabetic", "Hypertension", "InsulinTherapy"]:
    chain = get_ancestry(g, cls)
    print(f"{cls}: {' -> '.join(chain)}")
"""),
        md("## The Coverage Implication\n\n"
           "JohnPolicy covers `kg:DiabetesMedication`. Metformin is typed as `kg:OralAntidiabetic`.\n\n"
           "The taxonomy says: `OralAntidiabetic rdfs:subClassOf DiabetesMedication`.\n\n"
           "But knowing the chain is not enough — we need OWL inference (Module 5) "
           "to **materialise** the implied type assertion in the graph."),
        code("""# Show the critical subClassOf triple
print("Critical triple:")
for s, p, o in g.triples((URIRef(str(KG) + "OralAntidiabetic"), RDFS.subClassOf, None)):
    print(f"  {uri_label(str(s))} rdfs:subClassOf {uri_label(str(o))}")

print("\\nThis is the chain OWL will traverse to infer:")
print("  kg:Metformin a kg:DiabetesMedication  (inferred)")
"""),
    ]
    return nb


def nb_04():
    nb = new_notebook()
    nb.cells = [
        md("# Module 4 — RDF Triples\n\n"
           "RDF (Resource Description Framework) encodes every fact as a "
           "**Subject -> Predicate -> Object** triple. "
           "The knowledge graph is built statement by statement."),
        code(setup_cell()),
        code("""from rdflib import RDF, Literal, URIRef
from shared.rdf_utils import load_graph, triples_as_dicts, run_sparql, uri_label, KG

g = load_graph()
print(f"Total triples in graph: {len(list(g))}")
"""),
        md("## Triple Types"),
        code("""all_triples = list(g)
type_triples    = [(s,p,o) for s,p,o in g.triples((None, RDF.type, None))]
literal_triples = [(s,p,o) for s,p,o in g if isinstance(o, Literal)]
obj_triples     = [(s,p,o) for s,p,o in g
                   if isinstance(o, URIRef) and str(p) != str(RDF.type)]

print(f"Type declaration triples   : {len(type_triples)}")
print(f"Datatype property triples  : {len(literal_triples)}")
print(f"Object property triples    : {len(obj_triples)}")
"""),
        md("## Instance Triples (no OWL/RDFS ontology triples)"),
        code("""triples = triples_as_dicts(g, exclude_ontology=True, exclude_bnodes=True)
focus = {"type","name","hasDiagnosis","hasPolicy","treats",
         "coversMedicationType","genericName","dosage","icdCode","policyNumber"}
filtered = [t for t in triples if t["p_label"] in focus]
filtered.sort(key=lambda x: (x["s_label"], x["p_label"]))

print(f"{'Subject':<22} {'Predicate':<26} {'Object'}")
print("-" * 72)
for t in filtered:
    print(f"{t['s_label']:<22} {t['p_label']:<26} {t['o_label']}")
"""),
        md("## SPARQL Queries on the Raw Graph"),
        code("""# All persons
q = '''
SELECT ?person ?name WHERE {
    ?person a kg:Person .
    ?person kg:name ?name .
}
'''
results = run_sparql(g, q)
print("Persons:")
for row in results:
    print(f"  {row['person']:<20} name: {row['name']}")
"""),
        code("""# All policies and what they cover
q = '''
SELECT ?policy ?polNum ?medType WHERE {
    ?policy a kg:InsurancePolicy .
    ?policy kg:policyNumber ?polNum .
    ?policy kg:coversMedicationType ?medType .
}
'''
results = run_sparql(g, q)
print("Insurance policies:")
for row in results:
    print(f"  Policy {row['polNum']:<16} covers: {row['medType']}")
"""),
        md("## The Coverage Gap\n\n"
           "Try querying coverage *without* inference:\n\n"
           "Metformin is `OralAntidiabetic`. JohnPolicy covers `DiabetesMedication`. "
           "The query finds no match — because `OralAntidiabetic != DiabetesMedication` "
           "without OWL inference."),
        code("""from shared.rdf_utils import ask_sparql, sparql_coverage_ask
covered = ask_sparql(g, sparql_coverage_ask())
print(f"Coverage (no inference): {covered}")
print("Expected: False - the subClassOf chain is not yet materialised")
"""),
    ]
    return nb


def nb_05():
    nb = new_notebook()
    nb.cells = [
        md("# Module 5 — OWL Inference\n\n"
           "OWL-RL (Web Ontology Language, Rule Layer) applies deductive closure "
           "to materialise all implied type assertions. "
           "This is the module where John's coverage question finally gets answered."),
        code(setup_cell()),
        code("""from rdflib import URIRef, RDF
from shared.rdf_utils import (
    load_graph, load_graph_with_inference,
    ask_sparql, run_sparql,
    sparql_coverage_ask, sparql_coverage_query,
    uri_label, KG,
)

print("Loading graphs (inference ~5-10 seconds)...")
g_plain = load_graph()
g_infer = load_graph_with_inference()
print(f"Explicit triples  : {len(list(g_plain))}")
print(f"Inferred triples  : {len(list(g_infer))}")
print(f"Added by OWL-RL   : {len(list(g_infer)) - len(list(g_plain))}")
"""),
        md("## Metformin's Types: Before vs After Inference"),
        code("""metformin = URIRef(str(KG) + "Metformin")

explicit = {uri_label(str(t)) for t in g_plain.objects(metformin, RDF.type)
            if str(t).startswith(str(KG))}
all_types = {uri_label(str(t)) for t in g_infer.objects(metformin, RDF.type)
             if str(t).startswith(str(KG))}
inferred = all_types - explicit

print("Explicit types (in instances.ttl):")
for t in sorted(explicit): print(f"  [E] {t}")

print("\\nInferred types (after OWL-RL):")
for t in sorted(inferred): print(f"  [I] {t}  <- inferred")
"""),
        md("## Coverage Query: Without vs With Inference"),
        code("""# Without inference
plain_covered = ask_sparql(g_plain, sparql_coverage_ask())
print(f"Without inference: {plain_covered}")

# With inference
infer_covered = ask_sparql(g_infer, sparql_coverage_ask())
print(f"With inference   : {infer_covered}")
"""),
        code("""# Full query result with inference
results = run_sparql(g_infer, sparql_coverage_query())
if results:
    row = results[0]
    print("ANSWER: YES - COVERED")
    print(f"  Person  : {row.get('personName','?')}")
    print(f"  Med     : {row.get('medication','?')}")
    print(f"  Type    : {row.get('medType','?')}  <- inferred by OWL")
    print(f"  Policy  : {row.get('policyNumber','?')}")
else:
    print("ANSWER: NOT COVERED (0 rows)")
"""),
        md("## All Instances — Inferred Types"),
        code("""instances = ["Metformin","Insulin","Lisinopril",
             "JohnDiagnosis","AliceDiagnosis","BobDiagnosis"]

for inst in instances:
    uri = URIRef(str(KG) + inst)
    explicit = {uri_label(str(t)) for t in g_plain.objects(uri, RDF.type)
                if str(t).startswith(str(KG))}
    inferred = {uri_label(str(t)) for t in g_infer.objects(uri, RDF.type)
                if str(t).startswith(str(KG))} - explicit
    if inferred:
        print(f"{inst}")
        print(f"  explicit : {', '.join(sorted(explicit))}")
        print(f"  inferred : {', '.join(sorted(inferred))}")
        print()
"""),
    ]
    return nb


def nb_06():
    nb = new_notebook()
    nb.cells = [
        md("# Module 6 — SHACL Validation\n\n"
           "SHACL (Shapes Constraint Language) enforces data quality rules. "
           "Every instance of a class must satisfy all shape constraints. "
           "Bad data is caught before it corrupts the graph."),
        code(setup_cell()),
        code("""from shared.rdf_utils import load_graph, load_invalid_graph, validate
print("SHACL validation module ready.")
"""),
        md("## Validate the Production Data (should pass)"),
        code("""g_valid = load_graph()
conforms, report_text, violations = validate(g_valid)
print(f"Conforms: {conforms}")
print(f"Violations: {len(violations)}")
if conforms:
    print("OK - all 3 persons, 3 medications, 3 policies pass validation")
"""),
        md("## The 5 Designed Violations"),
        code("""violations_expected = [
    ("PatientMissingName",      "PersonShape",           "kg:name missing"),
    ("PatientWithCarDiagnosis", "PersonShape",           "hasDiagnosis -> Car, not MedicalCondition"),
    ("PatientNoPolicy",         "PersonShape",           "kg:hasPolicy missing"),
    ("MedicationNoDosage",      "MedicationShape",       "kg:dosage missing"),
    ("PolicyNoNumber",          "InsurancePolicyShape",  "kg:policyNumber missing"),
]
print("Designed violations:")
for node, shape, reason in violations_expected:
    print(f"  {node:<30} {shape:<28} {reason}")
"""),
        md("## Validate the Invalid Data (should fail with 5 violations)"),
        code("""g_invalid = load_invalid_graph()
conforms, report_text, violations = validate(g_invalid)
print(f"Conforms: {conforms}")
print(f"Violations found: {len(violations)}")
print()
for i, v in enumerate(violations, 1):
    print(f"#{i}: {v['focus_node']}")
    print(f"     path    : {v['path']}")
    print(f"     message : {v['message'][:80]}")
    print()
"""),
        md("## Why inference=None?\n\n"
           "If we used `inference='rdfs'` in pyshacl, RDFS would infer types from "
           "`rdfs:domain` declarations. `kg:name rdfs:domain kg:Person` would make "
           "DrChen (who has a `kg:name`) implicitly a `kg:Person` — causing false violations.\n\n"
           "With `inference=None`, we validate only explicitly typed instances."),
        code("""# Summary
g_valid   = load_graph()
g_invalid = load_invalid_graph()

c_valid, _, v_valid = validate(g_valid)
c_invalid, _, v_invalid = validate(g_invalid)

print(f"Valid data   -> conforms: {c_valid}  (expected: True)")
print(f"Invalid data -> conforms: {c_invalid}  (expected: False)")
print(f"Violations detected: {len(v_invalid)}/5 expected")
"""),
    ]
    return nb


def nb_07():
    nb = new_notebook()
    nb.cells = [
        md("# Module 7 — The Complete Knowledge Graph\n\n"
           "All 6 layers combined. A single SPARQL query traverses the complete "
           "graph — validated by SHACL, enriched by OWL inference — "
           "to definitively answer John's question."),
        code(setup_cell()),
        code("""from rdflib import URIRef, RDF
from shared.rdf_utils import (
    load_graph, load_graph_with_inference, validate,
    ask_sparql, run_sparql, sparql_coverage_ask, uri_label, KG,
)

FULL_SPARQL = '''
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
'''
print("Graph and SPARQL query ready.")
"""),
        md("## Step 1: SHACL Validation"),
        code("""g_plain = load_graph()
conforms, _, violations = validate(g_plain)
print(f"[Layer 6] SHACL validation: conforms = {conforms}")
if conforms:
    print("  Data is clean - safe to proceed with OWL inference and querying.")
"""),
        md("## Step 2: OWL-RL Inference"),
        code("""print("Loading graph with OWL-RL inference (~5-10 seconds)...")
g_infer = load_graph_with_inference()

print(f"[Layer 5] OWL-RL closure applied.")
print(f"  Triples: {len(list(g_plain))} (explicit) -> {len(list(g_infer))} (post-inference)")

metformin = URIRef(str(KG) + "Metformin")
explicit = {uri_label(str(t)) for t in g_plain.objects(metformin, RDF.type)
            if str(t).startswith(str(KG))}
all_types = {uri_label(str(t)) for t in g_infer.objects(metformin, RDF.type)
             if str(t).startswith(str(KG))}
print(f"  Metformin explicit: {sorted(explicit)}")
print(f"  Metformin inferred: {sorted(all_types - explicit)}")
"""),
        md("## Step 3: SPARQL Answer"),
        code("""results = run_sparql(g_infer, FULL_SPARQL)
if results:
    row = results[0]
    print("=" * 50)
    print("ANSWER:", row.get("covered","?"))
    print("=" * 50)
    print(f"Person         : {row.get('personName','?')}")
    print(f"Medication     : {row.get('medicationName','?')}")
    print(f"Diagnosis code : {row.get('diagnosisCode','?')}")
    print(f"Matched type   : {row.get('medType','?')}  <- OWL inferred")
    print(f"Policy number  : {row.get('policyNumber','?')}")
    print(f"Coverage type  : {row.get('coverageType','?')}")
else:
    print("No results - check inference is applied")
"""),
        md("## Step 4: Without vs With Inference"),
        code("""plain_covered = ask_sparql(g_plain, sparql_coverage_ask())
infer_covered = ask_sparql(g_infer, sparql_coverage_ask())

print(f"Without OWL inference : {plain_covered}")
print(f"With OWL inference    : {infer_covered}")
print()
print("The gap: Metformin is OralAntidiabetic (explicit).")
print("OWL materialises: Metformin a DiabetesMedication (inferred).")
print("The SPARQL join succeeds only after inference.")
"""),
        md("## The Complete Journey\n\n"
           "| Layer | Contribution | Without it |\n"
           "|---|---|---|\n"
           "| 2 Vocabulary | Patient=Member=Person | Query can't find John in insurer |\n"
           "| 3 Taxonomy | Type2Diabetes is-a Diabetes | Hierarchy unknown |\n"
           "| 4 RDF | Machine-readable triples | No graph, no traversal |\n"
           "| 5 OWL | Infers DiabetesMedication | Coverage query returns 0 rows |\n"
           "| 6 SHACL | Validates data quality | Wrong answers, confidently |\n"
           "| 7 Complete KG | SPARQL answers John | Cannot combine layers |"),
        code("""# Final stats
print("Complete Knowledge Graph — Statistics")
print(f"  Explicit triples      : {len(list(g_plain))}")
print(f"  Post-inference triples: {len(list(g_infer))}")
print(f"  SHACL shapes          : 3")
print(f"  Taxonomy classes      : 11")
print(f"  Persons               : 3 (John, Alice, Bob)")
print(f"  John's Metformin      : COVERED YES")
"""),
    ]
    return nb


# ── Writers ───────────────────────────────────────────────────────────────────

NOTEBOOKS = [
    ("01_the_problem.ipynb",      nb_01),
    ("02_shared_vocabulary.ipynb", nb_02),
    ("03_taxonomy.ipynb",          nb_03),
    ("04_rdf_triples.ipynb",       nb_04),
    ("05_owl_inference.ipynb",     nb_05),
    ("06_shacl_validation.ipynb",  nb_06),
    ("07_complete_kg.ipynb",       nb_07),
]


def main():
    os.makedirs(NOTEBOOKS_DIR, exist_ok=True)

    for filename, builder in NOTEBOOKS:
        nb = builder()
        path = os.path.join(NOTEBOOKS_DIR, filename)
        with open(path, "w", encoding="utf-8") as f:
            nbformat.write(nb, f)
        cells = len(nb.cells)
        print(f"OK  {filename}  ({cells} cells)")

    print(f"\nAll {len(NOTEBOOKS)} notebooks written to {NOTEBOOKS_DIR}/")
    print("Run: jupyter notebook 03-knowledge-graph-concepts/notebooks/")


if __name__ == "__main__":
    main()
