# Context Engineering — End to End

A curated collection of interactive teaching tools that build from foundational data concepts to operational AI agent infrastructure. Each project ships in three formats — a Streamlit app, Jupyter notebooks, and standalone Python scripts.

---

## Projects

### 01 · [The Semantic Stack](./01-semantic-stack/README.md)
> *From Metadata to Context — the six layers every AI system depends on*

Teaches the foundational stack that makes AI trustworthy at scale. Without it, an AI agent doesn't solve your data inconsistency problem — it scales it.

| | |
|---|---|
| **Based on** | [Sanjeev Mohan — FAQ on Metadata, Semantics, Taxonomy, Ontology, Knowledge Graphs, and Context](https://sanjmo.medium.com/faq-on-metadata-semantics-taxonomy-ontology-knowledge-graphs-and-context-c4a53bfda395) |
| **Audience** | Data engineers, analytics engineers, AI/ML engineers, architects |
| **Modules** | 6 (Metadata → Semantics → Taxonomy → Ontology → Knowledge Graph → Context) |
| **Domain** | MacBook e-commerce — customers, orders, products, warranties, support tickets |
| **Live AI** | Module 6 — GPT-4o-mini assembles context from all six layers |
| **Run** | `streamlit run 01-semantic-stack/app.py` |

```
Layer 6 — Context          Runtime assembly of situational awareness for AI agents
Layer 5 — Knowledge Graph  Populated graph of real entity instances and relationships
Layer 4 — Ontology         Formal entity/relationship model (schema of the graph)
Layer 3 — Taxonomy         Hierarchical parent-child classification
Layer 2 — Semantics        Governed meaning: definitions, metrics, business rules
Layer 1 — Metadata         Describing the data asset itself
```

---

### 02 · [The Applied Knowledge Graph](./02-applied-knowledge-graph/README.md)
> *How a Knowledge Graph becomes the runtime brain of an AI agent*

Goes deeper on the Knowledge Graph layer — showing how adding an **operational layer** (task state, evidence, decisions, policy rules, memory) turns a static domain graph into live agentic infrastructure with a full, queryable audit trail.

| | |
|---|---|
| **Based on** | [Sergey Vasiliev — The Applied Knowledge Graph as Runtime Infrastructure for AI Agents](https://sergeyvasiliev.substack.com/p/the-applied-knowledge-graph-as-the) |
| **Audience** | AI/ML engineers building agentic systems |
| **Prerequisite** | Project 01 (or working knowledge of Knowledge Graphs) |
| **Modules** | 7 (Descriptive vs Applied → Architecture → State → Evidence → Routing → Traceability → Demo) |
| **Domain** | Same MacBook domain extended with operational nodes (AgentTask, Evidence, Decision, PolicyRule, MemorySlot) |
| **Live AI** | Module 7 — GPT-4o-mini with graph-backed tools resolves AT-001 |
| **Run** | `streamlit run 02-applied-knowledge-graph/app.py` |

Six runtime functions the AKG unlocks:

```
F1 — State Management      Task state lives in the graph: PENDING → IN_PROGRESS → RESOLVED
F2 — Memory Structure      MemorySlot nodes recalled and stored with TTL across runs
F3 — Evidence Grounding    Every decision GROUNDED_BY evidence; confidence = min(scores)
F4 — Tool Routing          PolicyRule nodes select and order tools via two-pass merge
F5 — Operational Policy    Graph-encoded rules; APPLIED_POLICY edges prove what fired
F6 — Decision Traceability WHAT was decided · HOW (evidence chain) · WHY (policy obligation)
```

---

### 03 · [Knowledge Graph Concepts](./03-knowledge-graph-concepts/README.md)
> *From fragmented data silos to a unified, answerable Knowledge Graph — layer by layer*

A deep dive into the W3C semantic web stack: **RDF**, **OWL**, and **SHACL**. Follows John's insurance coverage question through 7 layers, showing exactly why each layer is necessary and what breaks without it.

| | |
|---|---|
| **Based on** | Healthcare Knowledge Graph presentation deck |
| **Audience** | Data engineers, knowledge engineers, AI/ML engineers |
| **Prerequisite** | Project 01 (helpful) or working knowledge of graphs |
| **Modules** | 7 (The Problem → Vocabulary → Taxonomy → RDF → OWL → SHACL → Complete KG) |
| **Domain** | Healthcare — John Smith, Type 2 Diabetes, Metformin, insurance coverage |
| **Live AI** | None — fully self-contained, no API keys required |
| **Run** | `streamlit run 03-knowledge-graph-concepts/app.py` |

The key teaching moment:

```
Without OWL inference:  "Is Metformin covered?" → 0 rows  ❌
With    OWL inference:  Metformin inferred as DiabetesMedication → 1 row  ✅ YES
```

Metformin is typed as `OralAntidiabetic`. The policy covers `DiabetesMedication`. The taxonomy defines `OralAntidiabetic ⊆ DiabetesMedication`. OWL-RL materialises the implied type. SPARQL finds the match. SHACL ensures the data was valid before the query ran.

---

## Learning path

```
┌───────────────────────────┐     ┌──────────────────────────────┐     ┌──────────────────────────┐
│  01 · The Semantic Stack  │     │  02 · Applied Knowledge Graph│     │  03 · KG Concepts        │
│                           │     │                              │     │                          │
│  "What are these 6 layers │────►│  "How does a KG become the   │     │  "How does RDF/OWL/SHACL │
│   and why do they matter?"│     │   runtime brain of an AI     │◄────│   actually work under    │
│                           │     │   agent?"                    │     │   the hood?"             │
│  6 modules · 3 formats    │     │  7 modules · 3 formats       │     │  7 modules · 3 formats   │
│  Prerequisite: none       │     │  Prerequisite: Project 01    │     │  Prerequisite: Project 01│
└───────────────────────────┘     └──────────────────────────────┘     └──────────────────────────┘
```

Projects 01 and 02 share the MacBook e-commerce domain (AT-001). Project 03 uses a healthcare domain to teach the W3C semantic standards that underpin all three projects.

---

## Three formats — pick what fits

| Format | Best for | Command |
|---|---|---|
| **Streamlit app** | Teaching, workshops, live demos | `streamlit run <project>/app.py` |
| **Jupyter notebooks** | Self-paced learning, experimentation | `jupyter lab <project>/notebooks/` |
| **Python scripts** | Terminal demos, CI, quick reference | `python <project>/scripts/01_*.py` |

All three formats share the same underlying data and shared utilities — the same graph, the same query functions, the same scenarios.

---

## Setup

### 1. Clone the repository

```bash
git clone <repo-url>
cd Context-Engineering-E2E
```

### 2. Create a virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
# Per-project (recommended):
pip install -r 01-semantic-stack/requirements.txt
pip install -r 02-applied-knowledge-graph/requirements.txt
pip install -r 03-knowledge-graph-concepts/requirements.txt

# Or install everything at once:
pip install streamlit networkx pyvis plotly openai python-dotenv \
            rdflib owlrl pyshacl pandas anytree nbformat
```

### 4. Configure API keys (optional — live AI demos in Projects 01 and 02 only)

```bash
# Windows
copy 01-semantic-stack\.env.example   01-semantic-stack\.env
copy 02-applied-knowledge-graph\.env.example   02-applied-knowledge-graph\.env

# macOS / Linux
cp 01-semantic-stack/.env.example   01-semantic-stack/.env
cp 02-applied-knowledge-graph/.env.example   02-applied-knowledge-graph/.env
```

Add your key to each `.env`:

```
OPENAI_API_KEY=sk-your-key-here
```

Projects 01 and 02 fall back gracefully when no key is set — all modules except the live AI demos work without one. **Project 03 requires no API key at all.**

---

## Repository structure

```
Context-Engineering-E2E/
│
├── 01-semantic-stack/              Project 1 — The Semantic Stack
│   ├── app.py                      Streamlit entry point
│   ├── modules/                    m01–m07 Streamlit pages
│   ├── scripts/                    01_metadata.py … 06_context.py
│   ├── notebooks/                  01_metadata.ipynb … 06_context.ipynb
│   ├── shared/                     styles, graph_utils, stack_diagram
│   └── data/                       macbook_metadata.json, knowledge_graph.json, ontology.ttl
│
├── 02-applied-knowledge-graph/     Project 2 — The Applied Knowledge Graph
│   ├── app.py                      Streamlit entry point
│   ├── modules/                    m01–m07 Streamlit pages
│   ├── scripts/                    01_descriptive_vs_applied.py … 07_agent_demo.py
│   ├── notebooks/                  01_descriptive_vs_applied.ipynb … 07_agent_demo.ipynb
│   ├── shared/                     styles, graph_utils, akg_utils
│   └── data/                       domain_graph.json, operational_graph.json, policies.json
│
├── 03-knowledge-graph-concepts/    Project 3 — Knowledge Graph Concepts
│   ├── app.py                      Streamlit entry point
│   ├── create_notebooks.py         Generates all 7 notebooks
│   ├── modules/                    m01–m07 Streamlit pages
│   ├── scripts/                    01_the_problem.py … 07_complete_kg.py
│   ├── notebooks/                  01_the_problem.ipynb … 07_complete_kg.ipynb
│   ├── shared/                     rdf_utils.py (rdflib/OWL/SHACL/pyvis), styles.py
│   └── data/                       ontology.ttl, instances.ttl, shapes.ttl,
│                                   invalid_instances.ttl, vocabulary.json
│
├── .venv/                          Shared virtual environment (not committed)
├── .gitignore
└── README.md                       This file
```

---

## Status

| Project | Modules | App | Notebooks | Scripts | API key |
|---|---|---|---|---|---|
| 01 · The Semantic Stack | 6 of 6 ✅ | ✅ | ✅ | ✅ | Optional (Module 6) |
| 02 · The Applied Knowledge Graph | 7 of 7 ✅ | ✅ | ✅ | ✅ | Optional (Module 7) |
| 03 · Knowledge Graph Concepts | 7 of 7 ✅ | ✅ | ✅ | ✅ | Not required |
