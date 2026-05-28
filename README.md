# Context Engineering — End to End

A curated collection of interactive teaching tools that build from foundational data concepts
to operational AI agent infrastructure. Each project is self-contained with a Streamlit app,
Jupyter notebooks, and standalone Python scripts.

---

## Projects

### 01 · [The Semantic Stack](./01-semantic-stack/README.md)
> *From Metadata to Context — the 6 layers every AI system depends on*

An interactive guide to the six foundational concepts that underpin reliable AI:
Metadata → Semantics → Taxonomy → Ontology → Knowledge Graph → Context.

| | |
|---|---|
| **Based on** | [Sanjeev Mohan — FAQ on Metadata, Semantics, Taxonomy, Ontology, Knowledge Graphs, and Context](https://sanjmo.medium.com/faq-on-metadata-semantics-taxonomy-ontology-knowledge-graphs-and-context-c4a53bfda395) |
| **Audience** | Data engineers, architects, anyone building with AI |
| **Domain** | MacBook e-commerce (customers, orders, products, warranties, support tickets) |
| **Run** | `streamlit run 01-semantic-stack/app.py` |

---

### 02 · [The Applied Knowledge Graph](./02-applied-knowledge-graph/README.md)
> *How a Knowledge Graph becomes the runtime brain of an AI agent*

A deeper look at how KGs evolve from domain description to operational infrastructure —
modeling agent tasks, decisions, evidence, policies, and full audit trails.

| | |
|---|---|
| **Based on** | [Sergey Vasiliev — The Applied Knowledge Graph as Runtime Infrastructure for AI Agents](https://sergeyvasiliev.substack.com/p/the-applied-knowledge-graph-as-the) |
| **Audience** | AI/ML engineers building agentic systems |
| **Prerequisite** | Project 01 (or working knowledge of Knowledge Graphs) |
| **Domain** | MacBook e-commerce — same domain, operational layer added |
| **Run** | `streamlit run 02-applied-knowledge-graph/app.py` |

---

## Setup

```bash
# Clone and create shared virtual environment
git clone <repo-url>
cd Context-Engineering-E2E

python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# Install dependencies (covers both projects)
pip install -r 01-semantic-stack/requirements.txt
```

### API Keys

Both projects use OpenAI for live AI demos. Copy the example file and add your key:

```bash
# Project 1
copy 01-semantic-stack\.env.example 01-semantic-stack\.env

# Project 2
copy 02-applied-knowledge-graph\.env.example 02-applied-knowledge-graph\.env
```

Add `OPENAI_API_KEY=sk-...` to each `.env` file.

---

## Learning Path

```
Start here                                          Go deeper
    │                                                   │
    ▼                                                   ▼
01-semantic-stack              ──────────►  02-applied-knowledge-graph
"What are these 6 concepts                 "How does a KG become operational
 and why do they matter?"                   for autonomous AI agents?"
```

---

## Structure

```
Context-Engineering-E2E/
├── 01-semantic-stack/          # Project 1 — The Semantic Stack
├── 02-applied-knowledge-graph/ # Project 2 — The Applied Knowledge Graph
├── .venv/                      # Shared Python virtual environment
├── .gitignore
└── README.md                   # This file
```
