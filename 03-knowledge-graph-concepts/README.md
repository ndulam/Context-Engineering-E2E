# 03 — Knowledge Graph Concepts

**Interactive teaching tool** walking through every semantic layer that transforms fragmented enterprise data into a unified, answerable Knowledge Graph.

> _"Will my insurance cover Metformin?"_ — John's simple question, unanswerable in siloed data, answered in one SPARQL query after 7 semantic layers.

---

## The scenario

John visits City General Hospital. He is diagnosed with **Type 2 Diabetes** and prescribed **Metformin**. He asks his insurer HealthFirst: _"Will my policy cover this medication?"_

The hospital calls him a **Patient**. The insurer calls him a **Member**. Their systems cannot find each other. The question goes unanswered.

This project builds — layer by layer — the semantic infrastructure that makes that question answerable.

---

## The seven layers

```
Knowledge Graph      ← Module 7  SPARQL traversal answers John
      │
 SHACL Validation    ← Module 6  bad data blocked at the gate
      │
 OWL Inference       ← Module 5  Metformin inferred as DiabetesMedication
      │
  RDF Triples        ← Module 4  Subject → Predicate → Object
      │
   Taxonomy          ← Module 3  Type2Diabetes ⊆ Diabetes ⊆ MedicalCondition
      │
Shared Vocabulary    ← Module 2  Patient / Member → Person
      │
   Raw Data          ← Module 1  hospital + insurance in isolation
```

Each layer builds on the one below. Skip any and the system breaks in a specific, predictable way.

---

## Technologies

| Tool | Role |
|---|---|
| `rdflib` | Parse Turtle files, run SPARQL queries |
| `owlrl` | OWL-RL deductive closure (materialise inferences) |
| `pyshacl` | SHACL shapes validation against data graphs |
| `networkx` + `pyvis` | Interactive graph visualisation |
| `plotly` | Hierarchy trees and Sankey diagrams |
| `streamlit` | Interactive teaching UI |

**Data format:** Turtle (`.ttl`) — W3C standard for RDF/OWL/SHACL  
**Domain:** Healthcare — John, Alice, Bob + their conditions, medications, and policies  
**Namespace:** `kg: <http://kg-concepts.org/>`

---

## The key teaching moment (Module 5)

```
John's policy:  kg:JohnPolicy  kg:coversMedicationType  kg:DiabetesMedication .
Metformin:      kg:Metformin   a  kg:OralAntidiabetic .   ← explicit

Taxonomy:       OralAntidiabetic rdfs:subClassOf DiabetesMedication .

WITHOUT OWL inference:  coverage query → 0 rows  ❌
WITH    OWL inference:  Metformin a DiabetesMedication (inferred)
                         coverage query → 1 row   ✅  YES — COVERED
```

The taxonomy defines the chain. OWL-RL traverses it. SPARQL finds the match.

---

## Quick start

```bash
# From the project root:
cd 03-knowledge-graph-concepts
pip install -r requirements.txt

# Streamlit app (recommended)
streamlit run app.py

# Terminal scripts
python scripts/01_the_problem.py
python scripts/05_owl_inference.py
python scripts/07_complete_kg.py --all-patients

# Jupyter notebooks
python create_notebooks.py
jupyter notebook notebooks/
```

---

## Modules

| # | Module | Core concept | Key output |
|---|---|---|---|
| 1 | **The Problem** | Siloed data — same person, different terms | Failed cross-system query demo |
| 2 | **Shared Vocabulary** | Patient / Member → Person — 6 unified concepts | Sankey mapping diagram |
| 3 | **Taxonomy** | `rdfs:subClassOf` — classification hierarchy | Two-tree visualisation |
| 4 | **RDF Triples** | Subject → Predicate → Object — all facts as triples | Interactive graph builder |
| 5 | **OWL Inference** | Deductive closure materialises implied types | Coverage query: False → True |
| 6 | **SHACL Validation** | Data quality shapes — 5 designed violations caught | Valid vs invalid comparison |
| 7 | **Complete KG** | All layers combined — SPARQL answers John | Full provenance result row |

---

## Project structure

```
03-knowledge-graph-concepts/
│
├── app.py                  ← Streamlit app (8-page navigation)
├── create_notebooks.py     ← generates notebooks/ from Python
├── requirements.txt
├── .env.example
│
├── data/
│   ├── ontology.ttl        ← OWL class hierarchy + properties
│   ├── instances.ttl       ← John, Alice, Bob + medications + policies
│   ├── shapes.ttl          ← SHACL shapes (3 shapes, 9 constraints)
│   ├── invalid_instances.ttl ← 5 intentional violations for demos
│   └── vocabulary.json     ← Module 2 unified vocabulary
│
├── shared/
│   ├── rdf_utils.py        ← all rdflib/OWL/SHACL/NetworkX helpers
│   └── styles.py           ← CSS, MODULE_INFO, NODE_COLORS, EDGE_COLORS
│
├── modules/
│   ├── m01_the_problem.py
│   ├── m02_shared_vocabulary.py
│   ├── m03_taxonomy.py
│   ├── m04_rdf_triples.py
│   ├── m05_owl_inference.py
│   ├── m06_shacl_validation.py
│   └── m07_complete_kg.py
│
├── scripts/
│   ├── 01_the_problem.py
│   ├── 02_shared_vocabulary.py
│   ├── 03_taxonomy.py
│   ├── 04_rdf_triples.py       (--sparql flag for SPARQL demos)
│   ├── 05_owl_inference.py
│   ├── 06_shacl_validation.py
│   └── 07_complete_kg.py       (--all-patients flag)
│
└── notebooks/
    ├── 01_the_problem.ipynb
    ├── 02_shared_vocabulary.ipynb
    ├── 03_taxonomy.ipynb
    ├── 04_rdf_triples.ipynb
    ├── 05_owl_inference.ipynb
    ├── 06_shacl_validation.ipynb
    └── 07_complete_kg.ipynb
```

---

## Data: instances at a glance

**Persons**

| Person | Condition | ICD | Medication | Policy covers |
|---|---|---|---|---|
| John Smith | Type2Diabetes | E11 | Metformin (OralAntidiabetic) | DiabetesMedication |
| Alice Johnson | Type1Diabetes | E10 | Insulin (InsulinTherapy) | InsulinTherapy |
| Bob Williams | Hypertension | I10 | Lisinopril (CardiacMedication) | CardiacMedication |

**Taxonomy (conditions)**
```
MedicalCondition
├── Diabetes
│   ├── Type2Diabetes
│   └── Type1Diabetes
└── HeartDisease
    └── Hypertension
```

**Taxonomy (medications)**
```
Medication
├── DiabetesMedication
│   ├── OralAntidiabetic   ← Metformin is this
│   └── InsulinTherapy
└── CardiacMedication
```

---

## SHACL shapes summary

| Shape | Target | Required properties |
|---|---|---|
| PersonShape | `kg:Person` | `name` (1), `dateOfBirth` (1), `hasDiagnosis` (→ MedicalCondition), `hasPolicy` |
| MedicationShape | `kg:Medication` | `genericName` (1), `dosage`, `treats` (→ MedicalCondition) |
| InsurancePolicyShape | `kg:InsurancePolicy` | `policyNumber` (1), `coversMedicationType` |

**5 designed violations** in `invalid_instances.ttl`:
1. Patient with no name
2. Patient diagnosed with a Car (wrong class)
3. Patient with no insurance policy
4. Medication with no dosage
5. Policy with no policy number

---

## Graph statistics

| Metric | Value |
|---|---|
| Explicit triples (ontology + instances) | ~195 |
| After OWL-RL inference | ~616 |
| Inferred triples added | ~421 |
| SHACL shapes | 3 |
| Taxonomy classes | 11 |
| Object properties | 6 |
| Datatype properties | 9 |

---

## Relation to other projects

| | **Project 1** | **Project 2** | **Project 3** |
|---|---|---|---|
| Name | Semantic Stack | Applied KG | KG Concepts |
| Focus | 6-layer teaching tool | AI agent routing with KG | RDF/OWL/SHACL fundamentals |
| Domain | Healthcare (abstract) | Customer service (live AI) | Healthcare (John's coverage) |
| Technologies | plotly, networkx | LangChain, nx, OpenAI | rdflib, owlrl, pyshacl |
| Run | `streamlit run 01-semantic-stack/app.py` | `streamlit run 02-applied-knowledge-graph/app.py` | `streamlit run 03-knowledge-graph-concepts/app.py` |
