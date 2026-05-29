# 02 · The Applied Knowledge Graph

> *A Knowledge Graph stops being a data asset and becomes operational infrastructure the moment it models what an agent is doing, deciding, and why — not just what exists in the domain.*
>
> — Sergey Vasiliev

An interactive teaching tool showing how a Knowledge Graph evolves from a static domain description into the runtime brain of an AI agent — tracking state, grounding decisions in evidence, encoding routing policy, and producing a full audit trail.

**Based on:** [Sergey Vasiliev — The Applied Knowledge Graph as Runtime Infrastructure for AI Agents](https://sergeyvasiliev.substack.com/p/the-applied-knowledge-graph-as-the)

**Prerequisite:** [01 · The Semantic Stack](../01-semantic-stack/README.md) — or working knowledge of Knowledge Graphs.

---

## Why this exists

A Descriptive KG answers *"what exists in the domain?"* An Applied KG answers *"what did the agent do, decide, and why?"*

The moment you add an operational layer to your KG — task state, gathered evidence, decisions, policy rules, memory slots — you gain something no log file or database can give you: a **queryable, traversable audit trail** where every decision has a provenance chain back to the source data that justified it.

This project teaches those six operational capabilities, called **Runtime Functions**, using a single end-to-end scenario: an AI support agent resolving a MacBook battery complaint in 105 seconds.

---

## The six runtime functions

| # | Function | What the graph records |
|---|---|---|
| **F1** | State Management | AgentTask node with status: PENDING → IN_PROGRESS → RESOLVED |
| **F2** | Memory Structure | MemorySlot nodes recalled (USED_MEMORY) and created (STORED_MEMORY) per run |
| **F3** | Evidence Grounding | Evidence nodes, each CITES a domain source; confidence = min(evidence scores) |
| **F4** | Tool Routing | PolicyRule nodes select and order tools via a two-pass merge algorithm |
| **F5** | Operational Policy | Graph-encoded conditions fire rules; APPLIED_POLICY edges prove what fired |
| **F6** | Decision Traceability | Decision nodes with GROUNDED_BY (inference) and REQUIRED_BY (obligation) edges |

---

## What's taught — 7 modules

| # | Module | Runtime functions | Key insight |
|---|---|---|---|
| **m01** | Descriptive vs Applied KG | — | Same domain, operational layer added — 37 nodes vs 23 |
| **m02** | AKG Architecture | — | Two layers, 11 node types, 3 cross-layer edge relations |
| **m03** | State & Memory | F1, F2 | Agent task state lives in the graph — not in the prompt or a database |
| **m04** | Evidence Grounding | F3 | Confidence = min(evidence scores) — weakest source is the bottleneck |
| **m05** | Tool Routing & Policy | F4, F5 | Two-pass merge builds the tool sequence from fired PolicyRule nodes |
| **m06** | Decision Traceability | F6 | Every decision answers WHAT, HOW, and WHY by graph traversal |
| **m07** | End-to-End Agent Demo | F1–F6 | Full AT-001 replay; optional live GPT-4o-mini with graph-backed tools |

---

## The teaching scenario — AT-001

All seven modules use one consistent scenario:

> **Sanjeev Mohan** (Gold tier, Customer C-12345) submits ticket ST-4421:
> *"My MacBook Air 13" M5 battery has been draining extremely fast since I updated the OS last week."*

| Runtime Function | What happens in AT-001 |
|---|---|
| **F1 State** | Task starts PENDING, moves to IN_PROGRESS, resolves in 105s |
| **F2 Memory** | MEM-001 (Gold tier history) and MEM-002 (recent order) recalled; MEM-003 stored after |
| **F3 Evidence** | 4 evidence nodes: KB article (95%), warranty (100%), ticket (100%), web activity (80%) |
| **F4 Routing** | customer_lookup → kb_search → warranty_check → order_lookup |
| **F5 Policy** | PR-001 fires (Battery), PR-002 fires (Gold); PR-003 correctly does NOT fire (conf ≥ 0.70) |
| **F6 Decisions** | DEC-001: firmware update (80% conf) · DEC-002: warranty coverage · DEC-003: return window |

---

## Project structure

```
02-applied-knowledge-graph/
├── app.py                      Streamlit web application (sidebar navigation)
├── requirements.txt            Python dependencies
├── .env.example                API key template
├── create_notebooks.py         Generates all 7 Jupyter notebooks
│
├── data/
│   ├── domain_graph.json       23 domain nodes — Customer, Product, Order, Warranty, …
│   ├── operational_graph.json  14 operational nodes — AgentTask, Evidence, Decision, …
│   └── policies.json           5 PolicyRule definitions + 6-tool registry
│
├── shared/
│   ├── styles.py               Color palettes, CSS, node/layer constants
│   ├── graph_utils.py          Graph builders, Pyvis renderer, AKG query functions
│   └── akg_utils.py            Confidence calc, policy evaluator, audit timeline
│
├── modules/                    Streamlit page components (one per module)
│   ├── m01_descriptive_vs_applied.py
│   ├── m02_akg_architecture.py
│   ├── m03_state_and_memory.py
│   ├── m04_evidence_grounding.py
│   ├── m05_tool_routing_policy.py
│   ├── m06_decision_traceability.py
│   └── m07_agent_demo.py       Live GPT-4o-mini agent with graph-backed tools
│
├── scripts/                    Standalone terminal scripts (no UI required)
│   ├── 01_descriptive_vs_applied.py
│   ├── 02_akg_architecture.py
│   ├── 03_state_and_memory.py
│   ├── 04_evidence_grounding.py
│   ├── 05_tool_routing_policy.py
│   ├── 06_decision_traceability.py
│   └── 07_agent_demo.py        --live flag for GPT-4o-mini
│
└── notebooks/                  Jupyter notebooks (generated by create_notebooks.py)
    ├── 01_descriptive_vs_applied.ipynb    (13 cells)
    ├── 02_akg_architecture.ipynb          (15 cells)
    ├── 03_state_and_memory.ipynb          (15 cells)
    ├── 04_evidence_grounding.ipynb        (15 cells)
    ├── 05_tool_routing_policy.ipynb       (15 cells)
    ├── 06_decision_traceability.ipynb     (19 cells)
    └── 07_agent_demo.ipynb                (19 cells)
```

---

## Setup

See the [root README](../README.md) for the shared virtual environment.

### API key (Module 7 live mode only)

```bash
copy .env.example .env
```

Open `.env` and add your key:

```
OPENAI_API_KEY=sk-your-key-here
```

Module 7 always runs in **simulation mode** without a key — it replays AT-001 from the graph data. The live agent (GPT-4o-mini with real function-calling) is optional.

---

## How to run

### Option 1 — Streamlit app (recommended for teaching / workshops)

```bash
# From repo root
streamlit run 02-applied-knowledge-graph/app.py
```

Opens at `http://localhost:8501`. Use the sidebar to navigate between modules. Each module has five tabs:

- **Concept** — plain-language explanation with key insight
- **Graph** — interactive Pyvis visualisation with domain + operational layers
- **Compare** — side-by-side contrast with the black-box alternative
- **Code** — working implementation you can copy
- **Quiz** — 2–3 questions to check understanding

### Option 2 — Standalone scripts (terminal / CI)

Each script runs independently with no UI:

```bash
cd 02-applied-knowledge-graph

python scripts/01_descriptive_vs_applied.py
python scripts/02_akg_architecture.py
python scripts/03_state_and_memory.py
python scripts/04_evidence_grounding.py
python scripts/05_tool_routing_policy.py
python scripts/06_decision_traceability.py
python scripts/07_agent_demo.py                # simulation mode
python scripts/07_agent_demo.py --live         # GPT-4o-mini (needs OPENAI_API_KEY)
```

Each script ends with a prompt to run the next one.

### Option 3 — Jupyter notebooks

Generate once, then open:

```bash
cd 02-applied-knowledge-graph
python create_notebooks.py

jupyter lab notebooks/
```

Or open a single notebook:

```bash
jupyter lab notebooks/04_evidence_grounding.ipynb
```

---

## The two-layer model

```
┌──────────────────────────────────────────────────────────────────┐
│  OPERATIONAL LAYER  (diamonds, warm colours)                      │
│                                                                    │
│   ◆ AgentTask    ◆ Evidence    ◆ Decision                         │
│   ◆ PolicyRule   ◆ MemorySlot                                     │
│                         │                                         │
│              CITES / MATCHED_ON / ABOUT  (blue cross-layer edges) │
└─────────────────────────┼────────────────────────────────────────┘
                          │
┌─────────────────────────┼────────────────────────────────────────┐
│  DOMAIN LAYER  (circles, cool colours)                            │
│                                                                    │
│   ● Customer   ● Product    ● Order     ● Warranty                │
│   ● SupportTicket   ● KBArticle   ● Address   ● Return            │
│   ● WebActivity     ● Category                                     │
└──────────────────────────────────────────────────────────────────┘
```

**Domain layer** — what exists in the world (23 nodes, 29 edges).  
**Operational layer** — what the agent did at runtime (14 nodes, 32 edges).  
**Cross-layer edges** — `CITES`, `MATCHED_ON`, `ABOUT` bridge the two layers (13 edges).

---

## Key concepts

**The bottleneck principle (F3)**  
`effective_confidence(decision) = min(evidence confidence scores)`  
DEC-001 has evidence from KB (95%), warranty (100%), and web activity (80%). Effective confidence = 0.80 — the web activity is the bottleneck. Using the minimum, not the average, ensures the decision is only as strong as its weakest justification.

**Two-pass merge algorithm (F4)**  
Pass 1: base tool sequences from fired rules, ordered by priority (most specific first).  
Pass 2: supplementary additions from secondary rules, deduplicated.  
AT-001: PR-001 contributes `[CustomerLookup, KBSearch, WarrantyCheck]`. PR-002 tries to add `WarrantyCheck` — already present, skipped.

**Provable non-firing (F5)**  
PR-003 (escalate if max confidence < 0.70) did NOT fire for AT-001. This is not an assertion — it is provable: no `APPLIED_POLICY` edge from AT-001 to PR-003 exists in the graph. Absence of an edge is a first-class queryable fact.

**GROUNDED_BY vs REQUIRED_BY (F6)**  
`GROUNDED_BY` = inference chain (agent gathered this evidence and used it to decide).  
`REQUIRED_BY` = obligation chain (this policy rule mandated this action).  
DEC-002 has both: grounded by EV-002 (warranty data) AND required by PR-002 (Gold tier policy).

---

## The graph before and after AT-001

| Metric | Before | After |
|---|---|---|
| Total nodes | 23 | 37 |
| Total edges | 29 | 61 |
| Operational nodes | 0 | 14 |
| Cross-layer edges | 0 | 13 |

The graph didn't just record the result — it recorded the reasoning. Every tool call, evidence source, policy, and decision is a node or edge, queryable forever.

---

## AKG vs Black Box

| Dimension | Black Box Agent | AKG-Backed Agent |
|---|---|---|
| State persistence | Lost on restart | AgentTask node in graph |
| Memory | Separate cache / DB | MemorySlot + ABOUT edge |
| Evidence provenance | Model weights only | Evidence CITES domain node |
| Decision confidence | Self-reported by LLM | Bottleneck-computed (F3) |
| Tool routing | LLM decides ad hoc | PolicyRule + two-pass merge |
| Policy enforcement | Prompt text | PolicyRule nodes + REQUIRED_BY |
| Audit trail | Log file (parse manually) | Graph traversal (query natively) |
| Non-firing proof | Absence of log line | Absence of APPLIED_POLICY edge |
| Cross-task analytics | Log aggregation pipeline | Graph analytics on node properties |
| Explainability | Reconstruct from logs | `explain_decision()` traversal |

---

## Graph query examples

```python
from shared.graph_utils import build_nx_graph, get_audit_trail, get_evidence_for_decision
from shared.akg_utils import compute_decision_confidence, build_audit_timeline

G = build_nx_graph(include_operational=True)

# Full audit trail for AT-001
trail = get_audit_trail(G, "AT-001")

# Effective confidence for a decision (bottleneck formula)
conf = compute_decision_confidence(G, "DEC-001")   # → 0.80

# Chronological event timeline (14 events across 7 steps)
events = build_audit_timeline(G, "AT-001")

# Evidence that grounded DEC-001
evidence = get_evidence_for_decision(G, "DEC-001")  # → [EV-001, EV-003, EV-004]

# Prove PR-003 did not fire
applied = [p["id"] for p in trail["policies"]]      # → ["PR-001", "PR-002"]
assert "PR-003" not in applied                       # passes
```

---

## Status

✅ All 7 modules complete — app, notebooks, and scripts.
