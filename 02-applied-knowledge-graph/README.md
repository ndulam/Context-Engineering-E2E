# 02 · The Applied Knowledge Graph

> *How a Knowledge Graph stops being a data asset and becomes the runtime brain of an AI agent.*

An interactive teaching tool showing how a KG evolves from domain description to operational
infrastructure — modeling agent tasks, decisions, evidence, routing policies, and full audit trails.

**Based on:** [Sergey Vasiliev — The Applied Knowledge Graph as Runtime Infrastructure for AI Agents](https://sergeyvasiliev.substack.com/p/the-applied-knowledge-graph-as-the)

**Prerequisite:** [01 · The Semantic Stack](../01-semantic-stack/README.md)

---

## Run

```bash
# From repo root (with .venv activated)
streamlit run 02-applied-knowledge-graph/app.py
```

---

## Modules

| # | Module | Key concept |
|---|---|---|
| m01 | Descriptive vs Applied KG | Same domain, operational layer added |
| m02 | AKG Architecture | Domain nodes + Operational nodes |
| m03 | State & Memory | Agent task state lives in the graph, not the prompt |
| m04 | Evidence Grounding | Every decision linked to sources + confidence scores |
| m05 | Tool Routing & Policy | Graph-encoded rules select tools — not hardcoded logic |
| m06 | Decision Traceability | Full audit trail: what, how, and why |
| m07 | End-to-End Agent Demo | Live agent reads/writes the AKG in real time |

---

## Domain

Same MacBook e-commerce domain as Project 01 — Sanjeev, Alice, Bob; MacBook Air/Pro orders,
warranties, and support tickets. The domain graph is extended with an **operational layer**:

| Operational Node | Purpose |
|---|---|
| `AgentTask` | Explicit task state (IN_PROGRESS → RESOLVED) |
| `Decision` | What the agent decided, with confidence score |
| `Evidence` | Source that grounded a decision |
| `PolicyRule` | Routing/escalation rules as graph nodes |
| `MemorySlot` | Selective connected memory across interactions |

---

## Data

```
data/
├── domain_graph.json       # Domain entities (shared with Project 01)
├── operational_graph.json  # Operational nodes — AgentTask, Decision, Evidence, PolicyRule
└── policies.json           # Tool routing rules as structured data
```

---

## Setup

See the [root README](../README.md) for shared venv setup.

Add `OPENAI_API_KEY` to `.env` (copy from `.env.example`) for the Module 07 live agent demo.

---

## Status

🚧 Under construction — modules being built sequentially.
