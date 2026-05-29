# Context Engineering — End to End

A curated collection of interactive teaching tools that build from foundational data concepts to operational AI agent infrastructure. Each project ships in three formats — a Streamlit app, Jupyter notebooks, and standalone Python scripts — all using the same MacBook e-commerce domain throughout.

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

## Learning path

```
┌─────────────────────────────┐        ┌──────────────────────────────────┐
│  01 · The Semantic Stack    │        │  02 · The Applied Knowledge Graph│
│                             │        │                                  │
│  "What are these 6 concepts │ ──────► │  "How does a KG become the       │
│   and why do they matter?"  │        │   runtime brain of an AI agent?" │
│                             │        │                                  │
│  6 modules · 3 formats      │        │  7 modules · 3 formats           │
│  Prerequisite: none         │        │  Prerequisite: Project 01        │
└─────────────────────────────┘        └──────────────────────────────────┘
```

Both projects use the same domain so every concept connects across the series:
Sanjeev Mohan's MacBook battery complaint (AT-001) is the thread from Layer 1 metadata all the way to a graph-backed AI agent resolving it in 105 seconds.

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

Project 1 requirements are a superset of common packages. Install once:

```bash
pip install -r 01-semantic-stack/requirements.txt
pip install -r 02-applied-knowledge-graph/requirements.txt
```

Or install both in one pass:

```bash
pip install streamlit networkx pyvis plotly openai python-dotenv \
            rdflib pandas anytree nbformat
```

### 4. Configure API keys (optional — live AI demos only)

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

Both projects fall back gracefully when no key is set — all modules except the live AI demos work without one.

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
├── .venv/                          Shared virtual environment (not committed)
├── .gitignore
└── README.md                       This file
```

---

## Status

| Project | Modules | App | Notebooks | Scripts |
|---|---|---|---|---|
| 01 · The Semantic Stack | 6 of 6 ✅ | ✅ | ✅ | ✅ |
| 02 · The Applied Knowledge Graph | 7 of 7 ✅ | ✅ | ✅ | ✅ |
