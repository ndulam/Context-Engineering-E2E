"""
create_notebooks.py — generates 7 Jupyter notebooks for 02-applied-knowledge-graph

Run from repo root:
    python 02-applied-knowledge-graph/create_notebooks.py

Output:
    02-applied-knowledge-graph/notebooks/01_descriptive_vs_applied.ipynb
    02-applied-knowledge-graph/notebooks/02_akg_architecture.ipynb
    02-applied-knowledge-graph/notebooks/03_state_and_memory.ipynb
    02-applied-knowledge-graph/notebooks/04_evidence_grounding.ipynb
    02-applied-knowledge-graph/notebooks/05_tool_routing_policy.ipynb
    02-applied-knowledge-graph/notebooks/06_decision_traceability.ipynb
    02-applied-knowledge-graph/notebooks/07_agent_demo.ipynb

Each notebook:
  - Runs without the Streamlit app (no st.* calls)
  - Imports from shared/ utilities (build_nx_graph, etc.)
  - Uses print() for output — works in any Jupyter environment
  - Teaches the same concepts as the corresponding Streamlit module
"""
import os
import nbformat as nbf

HERE       = os.path.dirname(os.path.abspath(__file__))
NB_DIR     = os.path.join(HERE, "notebooks")
SERIES_TAG = "Part of the Applied Knowledge Graph teaching series."

os.makedirs(NB_DIR, exist_ok=True)

# ── Shared setup snippet (injected into every notebook) ───────────────────────
_SETUP = """\
import sys, os, json
# Add the project root so shared/ modules can be imported from notebooks/
sys.path.insert(0, os.path.abspath('..'))

from shared.graph_utils import (
    build_nx_graph, load_policies,
    get_nodes_by_type, get_agent_task, get_decisions_for_task,
    get_evidence_for_decision, get_evidence_for_task,
    get_domain_source_for_evidence, get_memory_for_customer,
    get_audit_trail, get_cross_layer_edges,
)
from shared.akg_utils import (
    compute_decision_confidence, compute_task_max_confidence,
    confidence_color, build_audit_timeline,
    evaluate_policies, get_tool_sequence_for_scenario,
)

G = build_nx_graph(include_operational=True)
print(f"Graph: {G.number_of_nodes()} nodes · {G.number_of_edges()} edges")
print(f"Domain nodes:      {sum(1 for _, d in G.nodes(data=True) if d.get('_layer')=='domain')}")
print(f"Operational nodes: {sum(1 for _, d in G.nodes(data=True) if d.get('_layer')=='operational')}")
"""

# ── Notebook definitions ──────────────────────────────────────────────────────

NOTEBOOKS = [

    # ── nb01 ─────────────────────────────────────────────────────────────────
    {
        "filename": "01_descriptive_vs_applied.ipynb",
        "title":    "Module 1: Descriptive vs Applied Knowledge Graph",
        "description": (
            "A descriptive KG models *what exists* — entities and domain facts. "
            "An Applied KG models *what an agent is doing, deciding, and why* — "
            "adding an operational layer on top. Same domain data; fundamentally "
            "different runtime capability."
        ),
        "sections": [
            (
                "Load both graph variants",
                """\
# Domain-only (descriptive KG)
G_domain = build_nx_graph(include_operational=False)

# Full AKG (domain + operational layer)
G_full   = build_nx_graph(include_operational=True)

print("=== Descriptive KG (domain-only) ===")
print(f"  Nodes: {G_domain.number_of_nodes()}")
print(f"  Edges: {G_domain.number_of_edges()}")

print()
print("=== Applied KG (domain + operational) ===")
print(f"  Nodes: {G_full.number_of_nodes()}")
print(f"  Edges: {G_full.number_of_edges()}")
print(f"  Added by operational layer: "
      f"{G_full.number_of_nodes() - G_domain.number_of_nodes()} nodes, "
      f"{G_full.number_of_edges() - G_domain.number_of_edges()} edges")
""",
            ),
            (
                "Node type inventory — what each KG contains",
                """\
from collections import Counter

def type_counts(G):
    return Counter(d.get('type','?') for _, d in G.nodes(data=True))

domain_types = type_counts(G_domain)
full_types   = type_counts(G_full)
op_only      = {k: v for k, v in full_types.items() if k not in domain_types}

print("Domain node types:")
for t, c in sorted(domain_types.items()):
    print(f"  {t:<20} {c}")

print()
print("Operational-only node types (not in descriptive KG):")
for t, c in sorted(op_only.items()):
    print(f"  {t:<20} {c}  ← new in Applied KG")
""",
            ),
            (
                "What questions can each KG answer?",
                """\
CAPABILITY_TABLE = [
    # (question, descriptive?, applied?)
    ("Who is Sanjeev Mohan?",                          True,  True),
    ("What products does he own?",                     True,  True),
    ("Does he have an open support ticket?",           True,  True),
    ("What KB article matched his battery symptom?",   False, True),
    ("Which tool ran first — and why?",                False, True),
    ("What decision was made with what confidence?",   False, True),
    ("Which evidence grounded that decision?",         False, True),
    ("Did the agent consider escalation?",             False, True),
    ("What should the next agent session know?",       False, True),
]

print(f"{'Question':<48} {'Descriptive':^12} {'Applied':^10}")
print("-" * 72)
for q, desc, appl in CAPABILITY_TABLE:
    d_str = "✅" if desc else "❌"
    a_str = "✅" if appl else "❌"
    print(f"{q:<48} {d_str:^12} {a_str:^10}")
""",
            ),
            (
                "Cross-layer edges — what makes it 'applied'",
                """\
cross_edges = get_cross_layer_edges(G_full)
print(f"{len(cross_edges)} cross-layer edges bridge operational → domain nodes:")
print()
for e in cross_edges:
    print(f"  {e['source']:<10} ({e['src_type']:<12}) "
          f"──{e['relation']:─<18}──► "
          f"{e['target']:<12} ({e['dst_type']})")
""",
            ),
            (
                "The core shift — key insight",
                """\
print("The core argument (Sergey Vasiliev):")
print()
print('  "A Knowledge Graph stops being a data asset and becomes')
print('   operational infrastructure the moment it models what an')
print('   agent is doing, deciding, and why — not just what exists')
print('   in the domain."')
print()
print("In this project:")
print("  Descriptive  → 10 node types, domain facts only")
print("  Applied      → 15 node types, + AgentTask / Evidence /")
print("                 Decision / PolicyRule / MemorySlot")
print()
print("Next: Module 2 — the two-layer architecture in detail.")
""",
            ),
        ],
    },

    # ── nb02 ─────────────────────────────────────────────────────────────────
    {
        "filename": "02_akg_architecture.ipynb",
        "title":    "Module 2: AKG Architecture — The Two-Layer Model",
        "description": (
            "The Applied KG has two distinct layers: a **domain layer** (world facts — "
            "customers, products, orders) and an **operational layer** (agent activity — "
            "tasks, evidence, decisions, policies, memory). Cross-layer edges bridge them."
        ),
        "sections": [
            (
                "Layer inventory — every node grouped by layer and type",
                """\
from collections import defaultdict

layers = defaultdict(lambda: defaultdict(list))
for nid, attrs in G.nodes(data=True):
    layer = attrs.get('_layer', 'unknown')
    ntype = attrs.get('type', '?')
    layers[layer][ntype].append(nid)

for layer in ('domain', 'operational'):
    print(f"=== {layer.upper()} LAYER ===")
    for ntype, ids in sorted(layers[layer].items()):
        print(f"  {ntype:<20} ({len(ids)}) : {', '.join(ids)}")
    print()
""",
            ),
            (
                "Domain layer nodes — a closer look",
                """\
# Pick one node from each domain type and show its properties
domain_types = [
    'Customer', 'Product', 'Order', 'Warranty', 'SupportTicket',
    'KBArticle', 'WebActivity',
]

for ntype in domain_types:
    nodes = [n for n, d in G.nodes(data=True) if d.get('type') == ntype]
    if not nodes:
        continue
    nid    = nodes[0]
    attrs  = G.nodes[nid]
    props  = attrs.get('properties', {})
    # pick 2-3 key properties to display
    kvs = list(props.items())[:3]
    kv_str = ' | '.join(f'{k}={v!r}' for k, v in kvs)
    print(f"[{ntype:<14}] {nid:<12}  {kv_str}")
""",
            ),
            (
                "Operational layer nodes with teaching notes",
                """\
op_types = ['AgentTask', 'Evidence', 'Decision', 'PolicyRule', 'MemorySlot']

for ntype in op_types:
    print(f"─── {ntype} ───")
    for nid, attrs in G.nodes(data=True):
        if attrs.get('type') != ntype:
            continue
        props = attrs.get('properties', {})
        note  = props.get('_teaching_note', '')
        print(f"  {nid}: {attrs.get('label','')}")
        if note:
            # wrap at 70 chars
            import textwrap
            for line in textwrap.wrap(note, width=70):
                print(f"    ↳ {line}")
    print()
""",
            ),
            (
                "Cross-layer edge catalog — the bridges",
                """\
cross = get_cross_layer_edges(G)
print(f"Total cross-layer edges: {len(cross)}")
print()

# Group by relation type
from collections import Counter
rel_counts = Counter(e['relation'] for e in cross)
print("By relation type:")
for rel, cnt in rel_counts.most_common():
    print(f"  {rel:<20} {cnt}x")

print()
print("All cross-layer edges:")
for e in cross:
    print(f"  {e['source']:>8} ({e['src_type']:<12}) "
          f"─{e['relation']:─>16}─► "
          f"{e['target']:<12} ({e['dst_type']})")
""",
            ),
            (
                "The 6 runtime functions — which node type powers each",
                """\
RUNTIME_FUNCTIONS = {
    1: ("State Management",     "AgentTask",  "Task status is queryable, not buried in a prompt"),
    2: ("Memory Structure",     "MemorySlot", "Selective, expiring, connected memory"),
    3: ("Evidence Grounding",   "Evidence",   "Every decision linked to its source + confidence"),
    4: ("Tool Routing",         "PolicyRule", "tool_sequence field selects tools from the graph"),
    5: ("Operational Policy",   "PolicyRule", "condition/rationale/version — executable rules"),
    6: ("Decision Traceability","Decision",   "GROUNDED_BY + REQUIRED_BY edges = full audit trail"),
}

print(f"{'F#':<4} {'Function':<26} {'Node type':<14} {'What it replaces'}")
print("-" * 80)
for fn, (name, node, tagline) in RUNTIME_FUNCTIONS.items():
    print(f"F{fn:<3} {name:<26} {node:<14} {tagline}")
""",
            ),
            (
                "The two-layer principle — summary",
                """\
print("TWO-LAYER AKG MODEL")
print("=" * 60)
print()
print("DOMAIN LAYER  (cool blues/greens — circles in visualization)")
print("  Facts about the world, independent of any agent run.")
print("  Stable. Queryable. Authoritative.")
print("  Examples: Customer C-12345, Warranty W-C02XYZ, Ticket T-7001")
print()
print("OPERATIONAL LAYER  (warm oranges/reds — diamonds)")
print("  Facts about what the agent DID — for one specific task.")
print("  Created during execution. Queryable after. Auditable forever.")
print("  Examples: AT-001, EV-001, DEC-001, PR-001, MEM-003")
print()
print("CROSS-LAYER EDGES  (blue — the bridge)")
print("  GATHERED, MADE, APPLIED_POLICY  → intra-operational")
print("  CITES, MATCHED_ON, ABOUT        → operational→domain")
print("  These edges are what make a KG 'Applied'.")
""",
            ),
        ],
    },

    # ── nb03 ─────────────────────────────────────────────────────────────────
    {
        "filename": "03_state_and_memory.ipynb",
        "title":    "Module 3: State Management & Memory Structure (F1 + F2)",
        "description": (
            "**F1 — State Management:** The AgentTask node makes task state explicit "
            "and queryable. **F2 — Memory Structure:** MemorySlot nodes provide "
            "selective, connected, expiring memory — not a flat chat history."
        ),
        "sections": [
            (
                "F1: AT-001 task node — state in the graph",
                """\
task = get_agent_task(G, 'AT-001')
props = task.get('properties', {})

print(f"Task ID    : {props.get('task_id')}")
print(f"Name       : {props.get('name')}")
print(f"Status     : {props.get('status')}")
print(f"Started    : {props.get('started')}")
print(f"Completed  : {props.get('completed')}")
print(f"Duration   : {props.get('duration_seconds')}s")
print(f"Tools used : {props.get('tools_called')}")
print(f"Model      : {props.get('model')}")
print(f"Trigger    : {props.get('trigger')}")
""",
            ),
            (
                "State machine — what each status means for operations",
                """\
TASK_STATES = {
    'PENDING':     ('⏳', 'Created, not yet picked up. Safe to re-queue.'),
    'IN_PROGRESS': ('🔄', 'Agent actively working. Monitor for stall > SLA.'),
    'RESOLVED':    ('✅', 'Completed. MEM-003 should be stored. Read-only.'),
    'ESCALATED':   ('🆘', 'Handed to human. PR-003 threshold was triggered.'),
}

print("State transitions: PENDING → IN_PROGRESS → RESOLVED | ESCALATED")
print()
for state, (icon, desc) in TASK_STATES.items():
    print(f"{icon} {state:<12} : {desc}")

print()
print("AT-001 current state:", G.nodes['AT-001'].get('properties', {}).get('status'))
print()
print("Why this matters for F1 (State Management):")
print("  • PENDING   → if agent crashes, restart without re-processing")
print("  • IN_PROGRESS → deduplication guard: don't start a second AT for T-7001")
print("  • RESOLVED  → audit-safe: all decisions are now immutable")
print("  • ESCALATED → provable: the graph records WHY (PR-003 confidence < 0.70)")
""",
            ),
            (
                "F2: Memory slots — structured, connected, expiring",
                """\
from datetime import date

TODAY = date(2026, 5, 28)

mem_nodes = [
    {'id': nid, **attrs}
    for nid, attrs in G.nodes(data=True)
    if attrs.get('type') == 'MemorySlot'
]

# Find role from AT-001 edges
role_map = {}
for _, dst, attrs in G.out_edges('AT-001', data=True):
    rel = attrs.get('relation', '')
    if rel == 'USED_MEMORY':    role_map[dst] = 'READ'
    elif rel == 'STORED_MEMORY': role_map[dst] = 'WRITE'

for mem in sorted(mem_nodes, key=lambda m: m['id']):
    props = mem.get('properties', {})
    role  = role_map.get(mem['id'], '?')
    exp   = props.get('expires')
    if exp:
        delta = (date.fromisoformat(exp) - TODAY).days
        exp_str = f"expires {exp} ({delta:+d} days from today)"
    else:
        exp_str = "no expiry"

    print(f"[{role}] {mem['id']}  relevance={props.get('relevance_score')}")
    print(f"  Content : {props.get('content','')[:80]}...")
    print(f"  Expiry  : {exp_str}")
    print(f"  Source  : {props.get('source')}")
    print()
""",
            ),
            (
                "Expiry filtering — simulate different dates",
                """\
from datetime import date

def recall_memory(G, customer_id: str, today: date) -> list[dict]:
    \"\"\"Return non-expired memory slots ABOUT this customer, sorted by relevance.\"\"\"
    slots = get_memory_for_customer(G, customer_id)
    valid = []
    for mem in slots:
        props = mem.get('properties', {})
        exp   = props.get('expires')
        if exp and date.fromisoformat(exp) < today:
            continue  # expired
        valid.append(mem)
    return sorted(valid, key=lambda m: m.get('properties',{}).get('relevance_score',0), reverse=True)

# MEM-002 expires 2026-05-31 — test straddling the date
for sim_date_str in ['2026-05-28', '2026-05-31', '2026-06-01']:
    sim_date = date.fromisoformat(sim_date_str)
    valid    = recall_memory(G, 'C-12345', today=sim_date)
    ids      = [m['id'] for m in valid]
    print(f"Date {sim_date_str}: {len(valid)} valid memory slots → {ids}")

print()
print("Teaching note:")
print("  MEM-002 expires on the return window close date (2026-05-31).")
print("  On 2026-06-01 it is filtered out automatically — no manual cleanup needed.")
""",
            ),
            (
                "Flat text vs structured memory — the comparison",
                """\
FLAT_MEMORY = \"\"\"
2026-05-22 10:16:45 — Agent resolved T-7001 for Sanjeev Mohan.
Recommended updating macOS to 15.3.2 to fix battery drain. Customer
is on Gold tier with AppleCare+. Order #99887 is within return window.
\"\"\"

print("=== Flat chat history ===")
print(FLAT_MEMORY)
print("Problems:")
print("  - No structure: tier, warranty, return window are buried in text")
print("  - No expiry:    return window closes 2026-05-31 — invisible here")
print("  - Not queryable: 'find all Gold tier memories with active return windows'")
print()
print("=== AKG MemorySlots ===")
for mem_id in ['MEM-001', 'MEM-002', 'MEM-003']:
    props = G.nodes[mem_id].get('properties', {})
    print(f"  {mem_id}: relevance={props.get('relevance_score')} "
          f"expires={props.get('expires','never')} "
          f"source={props.get('source')}")
    print(f"    {props.get('content','')[:70]}...")
    print()
print("Queryable: G.nodes['MEM-002']['properties']['expires']  →  '2026-05-31'")
""",
            ),
            (
                "Code patterns: create task, update status, store memory",
                """\
# These patterns show how to WRITE to the AKG — creating operational nodes.
# In production these would add nodes to a live graph database.

def create_agent_task(G, task_id: str, ticket_id: str, customer_id: str,
                      model: str = 'gpt-4o-mini') -> str:
    import networkx as nx
    G.add_node(task_id, type='AgentTask', _layer='operational',
               label=f'Task: Resolve {ticket_id}',
               properties={'task_id': task_id, 'status': 'PENDING',
                           'model': model, 'trigger': 'incoming_chat',
                           'tools_called': []})
    G.add_edge(task_id, ticket_id,   relation='TRIGGERED_BY', _layer='cross')
    G.add_edge(task_id, customer_id, relation='FOR_CUSTOMER', _layer='cross')
    return task_id

def update_task_status(G, task_id: str, status: str):
    G.nodes[task_id]['properties']['status'] = status
    print(f"  {task_id}: status → {status}")

def store_memory(G, task_id: str, mem_id: str, content: str,
                 relevance: float, expires: str | None = None):
    G.add_node(mem_id, type='MemorySlot', _layer='operational',
               label=f'Memory: {content[:30]}...',
               properties={'memory_id': mem_id, 'content': content,
                           'relevance_score': relevance, 'expires': expires})
    G.add_edge(task_id, mem_id, relation='STORED_MEMORY', _layer='operational')
    print(f"  Stored {mem_id} (relevance={relevance}, expires={expires})")

# Simulate a new task lifecycle (AT-002)
print("Simulating AT-002 lifecycle:")
G2 = G.copy()
create_agent_task(G2, 'AT-002', 'T-7001', 'C-12345')
update_task_status(G2, 'AT-002', 'IN_PROGRESS')
store_memory(G2, 'AT-002', 'MEM-004',
             content='AT-002: Follow-up check — did customer apply macOS 15.3.2?',
             relevance=0.88, expires=None)
update_task_status(G2, 'AT-002', 'RESOLVED')
print(f"  AT-002 properties: {G2.nodes['AT-002']['properties']}")
""",
            ),
        ],
    },

    # ── nb04 ─────────────────────────────────────────────────────────────────
    {
        "filename": "04_evidence_grounding.ipynb",
        "title":    "Module 4: Evidence Grounding (F3)",
        "description": (
            "Every decision in the Applied KG is GROUNDED_BY Evidence nodes. "
            "Each Evidence node CITES a real domain source. Decision confidence "
            "equals the minimum evidence confidence — the **bottleneck principle**."
        ),
        "sections": [
            (
                "All evidence gathered by AT-001",
                """\
evidence = get_evidence_for_task(G, 'AT-001')
print(f"{len(evidence)} evidence nodes gathered by AT-001:")
print()
for ev in sorted(evidence, key=lambda e: e.get('properties',{}).get('retrieved_at','')):
    props = ev.get('properties', {})
    conf  = props.get('confidence', 0.0)
    bar   = '█' * int(conf * 20)
    print(f"  {ev['id']}  conf={conf:.2f}  {bar}")
    print(f"    label     : {ev.get('label','')}")
    print(f"    source_type: {props.get('source_type')}")
    print(f"    tool_used  : {props.get('tool_used')}")
    print(f"    retrieved  : {props.get('retrieved_at','?')[11:19]}")
    print()
""",
            ),
            (
                "Source type confidence tiers — why each level?",
                """\
SOURCE_TIERS = {
    'Warranty':      (1.0,  "Authoritative record — binary fact from warranty registry"),
    'SupportTicket': (1.0,  "Direct attribute read — ticket.category is a structured field"),
    'KBArticle':     (0.95, "High match but inferred — keyword similarity, not identity"),
    'WebActivity':   (0.80, "Behavioral inference — we observe search, not intent"),
}

print(f"{'Source Type':<16} {'Confidence':>10}  Rationale")
print("-" * 70)
for stype, (conf, reason) in SOURCE_TIERS.items():
    bar = '█' * int(conf * 20)
    print(f"{stype:<16} {conf:>10.2f}  {bar}")
    print(f"  {reason}")
    print()
print("General rule: structured/authoritative → 1.0  |  inferred/behavioral → <1.0")
""",
            ),
            (
                "CITES chain: Evidence → Domain source",
                """\
evidence = get_evidence_for_task(G, 'AT-001')
print("Evidence → (CITES) → Domain source:")
print()
for ev in sorted(evidence, key=lambda e: e['id']):
    src = get_domain_source_for_evidence(G, ev['id'])
    if src:
        src_type = src.get('type', '?')
        src_label = src.get('label', src['id'])
        ev_conf = ev.get('properties',{}).get('confidence', 0.0)
        print(f"  {ev['id']:<8} (conf={ev_conf}) ──CITES──► {src['id']:<14} [{src_type}]")
        print(f"    {ev.get('label','')}")
        print(f"    → {src_label}")
        print()
""",
            ),
            (
                "Decision confidence — the bottleneck principle",
                """\
decisions = get_decisions_for_task(G, 'AT-001')

print("Decision confidence = min(evidence confidence scores)")
print()
for dec in sorted(decisions, key=lambda d: d['id']):
    dec_id    = dec['id']
    props     = dec.get('properties', {})
    stored    = props.get('confidence', 0.0)
    effective = compute_decision_confidence(G, dec_id)
    ev_list   = get_evidence_for_decision(G, dec_id)

    print(f"{dec_id}: {props.get('action','?')}")
    if ev_list:
        scores = [ev.get('properties',{}).get('confidence',1.0) for ev in ev_list]
        for ev in ev_list:
            c = ev.get('properties',{}).get('confidence',1.0)
            bn = ' ← BOTTLENECK' if c == min(scores) and len(ev_list) > 1 else ''
            print(f"    {ev['id']} ({ev.get('properties',{}).get('source_type','?')}): {c}{bn}")
        print(f"    stored conf  = {stored}")
        print(f"    effective    = min({scores}) = {effective}")
    else:
        print(f"    (no evidence — policy-driven)  conf = {effective}")
    print()
""",
            ),
            (
                "What-if simulator — remove EV-004 from DEC-001",
                """\
def whatif_confidence(ev_ids_to_keep: list, all_evidence: list) -> float:
    kept   = [ev for ev in all_evidence if ev['id'] in ev_ids_to_keep]
    if not kept:
        return 0.0
    scores = [ev.get('properties',{}).get('confidence',1.0) for ev in kept]
    return min(scores)

ev_dec1 = get_evidence_for_decision(G, 'DEC-001')
all_ids = [ev['id'] for ev in ev_dec1]
print("DEC-001 evidence:", all_ids)
print()

for remove in [None] + all_ids:
    kept = [i for i in all_ids if i != remove]
    eff  = whatif_confidence(kept, ev_dec1)
    label = f"Remove {remove}" if remove else "Original"
    flag  = ' ← PR-003 WOULD FIRE' if eff < 0.70 else ''
    print(f"  {label:<20}: effective = {eff:.2f}{flag}")
""",
            ),
            (
                "GROUNDED_BY vs REQUIRED_BY — inference vs obligation",
                """\
print("DEC-002 edge types (mention_warranty_coverage):")
print()
for _, dst, attrs in G.out_edges('DEC-002', data=True):
    rel = attrs.get('relation', '')
    dst_type = G.nodes[dst].get('type', '?')
    dst_label = G.nodes[dst].get('label', dst)
    if rel in ('GROUNDED_BY', 'REQUIRED_BY'):
        meaning = {
            'GROUNDED_BY': 'Evidence proves this claim',
            'REQUIRED_BY': 'Policy OBLIGATES this claim',
        }[rel]
        print(f"  DEC-002 ──{rel}──► {dst} [{dst_type}]")
        print(f"    meaning: {meaning}")
        print(f"    label  : {dst_label}")
        print()

print("Key distinction:")
print("  GROUNDED_BY = 'the evidence supports this'  (F3: Evidence Grounding)")
print("  REQUIRED_BY = 'policy says we must say this' (F5: Operational Policy)")
print("  An auditor can distinguish inference from compliance obligation.")
""",
            ),
        ],
    },

    # ── nb05 ─────────────────────────────────────────────────────────────────
    {
        "filename": "05_tool_routing_policy.ipynb",
        "title":    "Module 5: Tool Routing & Operational Policy (F4 + F5)",
        "description": (
            "**F4 — Tool Routing:** PolicyRule nodes encode which tools to call "
            "and in what order — selected from the graph at runtime, not hardcoded. "
            "**F5 — Operational Policy:** Rules are executable graph structures "
            "with condition, rationale, and version — updatable without redeployment."
        ),
        "sections": [
            (
                "Load policies and evaluate for Battery + Gold (AT-001 scenario)",
                """\
policies = load_policies()
rules    = {r['id']: r for r in policies.get('rules', [])}
registry = policies.get('tool_registry', {})

print(f"Policy rules: {len(rules)}  |  Tool registry: {len(registry)}")
print()

# AT-001 scenario
fired = evaluate_policies('Battery', 'Gold')
seq   = get_tool_sequence_for_scenario('Battery', 'Gold')

print("Scenario: Battery + Gold (Sanjeev Mohan, T-7001)")
print(f"Fired policies: {[r['id'] for r in fired]}")
print(f"Tool sequence : {seq}")
""",
            ),
            (
                "Two-pass merge algorithm — step by step trace",
                """\
def trace_merge(ticket_category: str, customer_tier: str) -> list[str]:
    fired = evaluate_policies(ticket_category, customer_tier)
    tools = []

    print(f"Scenario: {ticket_category} + {customer_tier}")
    print(f"Fired: {[r['id'] for r in fired]}")
    print()

    print("Pass 1 — base sequences (ascending priority number):")
    for rule in sorted(fired, key=lambda r: r.get('priority', 99)):
        base = rule.get('tool_sequence', [])
        added = [t for t in base if t not in tools]
        tools.extend(added)
        if base:
            print(f"  {rule['id']} (priority {rule['priority']}) → {base}")
            print(f"    added: {added}  |  running: {tools[:]}")

    print()
    print("Pass 2 — supplementary additions:")
    for rule in sorted(fired, key=lambda r: r.get('priority', 99)):
        additions = rule.get('tool_sequence_addition', [])
        added     = [t for t in additions if t not in tools]
        tools.extend(added)
        if additions:
            print(f"  {rule['id']} adds {additions}")
            if added:
                print(f"    added: {added}  |  running: {tools[:]}")
            else:
                print(f"    all already present — skipped")

    print()
    print(f"Final sequence: {tools}")
    return tools

_ = trace_merge('Battery', 'Gold')
""",
            ),
            (
                "Multiple scenarios — routing comparison",
                """\
scenarios = [
    ('Battery',         'Gold',     'AT-001 actual run'),
    ('Battery',         'Standard', 'Battery, no Gold proactive'),
    ('Hardware Damage', 'Gold',     'PR-004 + PR-002'),
    ('Billing',         'Standard', 'PR-005 — finance routing'),
    ('Billing',         'Gold',     'PR-005 + PR-002'),
]

print(f"{'Scenario':<32} {'Fired':<20} {'Sequence'}")
print("-" * 80)
for cat, tier, note in scenarios:
    fired = evaluate_policies(cat, tier)
    seq   = get_tool_sequence_for_scenario(cat, tier)
    fired_str = ', '.join(r['id'] for r in fired) or 'none'
    print(f"{cat + ' + ' + tier:<32} {fired_str:<20} {seq}")
    print(f"  ↳ {note}")
""",
            ),
            (
                "All 5 PolicyRule nodes — the operational policy catalog",
                """\
for rule_id in sorted(rules.keys()):
    rule = rules[rule_id]
    cond = rule.get('condition', {})
    field = cond.get('field','?')
    op    = cond.get('operator','?')
    val   = cond.get('value','?')
    cond_str = f"{field} {op} {val!r}"
    if 'AND' in cond:
        sub = cond['AND']
        cond_str += f" AND {sub.get('field','?')} {sub.get('operator','?')} {sub.get('value','?')!r}"

    seq  = rule.get('tool_sequence', rule.get('required_actions', []))
    add  = rule.get('tool_sequence_addition', [])
    ver  = rule.get('version', rule.get('effective_date', 'n/a'))

    print(f"[{rule_id}] {rule['name']}  (priority {rule.get('priority','?')}, v{ver})")
    print(f"  condition : {cond_str}")
    if seq:  print(f"  sequence  : {seq}")
    if add:  print(f"  adds      : {add}")
    print(f"  rationale : {rule.get('rationale','')[:80]}...")
    print()
""",
            ),
            (
                "Tool registry — latency and access control",
                """\
print(f"{'Tool':<20} {'Latency':>8}  Access / Constraints")
print("-" * 65)
for tool_name, info in registry.items():
    lat        = info.get('latency_ms', 0)
    restricted = 'requires_approval_above_usd' in info
    lock       = f"  🔒 restricted > ${info['requires_approval_above_usd']}" if restricted else ''
    roles      = ', '.join(info.get('access_roles', []))
    print(f"{tool_name:<20} {lat:>6}ms  roles: {roles}{lock}")
    print(f"  {info.get('description','')[:65]}...")
    print()
""",
            ),
            (
                "AT-001 policy audit — which rules governed this run?",
                """\
trail = get_audit_trail(G, 'AT-001')
applied_policies = trail['policies']

print(f"AT-001 applied {len(applied_policies)} policies:")
for p in applied_policies:
    props = p.get('properties', {})
    print(f"  {p['id']}: {p.get('label','')}")
    print(f"    version  : {props.get('version','?')}")
    print(f"    effective: {props.get('effective_date','?')}")
    print(f"    condition: {props.get('condition','?')}")
    print()

print("Compliance query:")
print("  'Which version of PR-002 governed AT-001?'")
pr002 = next((p for p in applied_policies if p['id'] == 'PR-002'), None)
if pr002:
    print(f"  → version {pr002.get('properties',{}).get('version','?')}, "
          f"effective {pr002.get('properties',{}).get('effective_date','?')}")
print()
print("This query is possible BECAUSE the policy is a graph node.")
print("Without the AKG: you'd need to search logs or ask the model.")
""",
            ),
        ],
    },

    # ── nb06 ─────────────────────────────────────────────────────────────────
    {
        "filename": "06_decision_traceability.ipynb",
        "title":    "Module 6: Decision Traceability (F6)",
        "description": (
            "F6 stitches all prior functions into a single queryable audit record. "
            "For every decision the graph answers: **WHAT** was decided? "
            "**HOW** (evidence chain + confidence)? **WHY** (policy context)?"
        ),
        "sections": [
            (
                "Full audit trail for AT-001",
                """\
trail = get_audit_trail(G, 'AT-001')
task_props = trail['task'].get('properties', {})

print("=== AT-001 Audit Trail ===")
print(f"Task   : {task_props.get('name')}")
print(f"Status : {task_props.get('status')}")
print(f"Model  : {task_props.get('model')}")
print(f"Duration: {task_props.get('duration_seconds')}s  "
      f"({task_props.get('started','?')[11:19]} → {task_props.get('completed','?')[11:19]})")
print()
print(f"Policies fired  : {[p['id'] for p in trail['policies']]}")
print(f"Evidence gathered: {[e['id'] for e in trail['evidence']]}")
print(f"Decisions made  : {[d['id'] for d in trail['decisions']]}")
print(f"Memory recalled : {[m['id'] for m in trail['memory_used']]}")
print(f"Memory stored   : {[m['id'] for m in trail['memory_stored']]}")
""",
            ),
            (
                "Audit timeline — 14 events, 7 steps",
                """\
events = build_audit_timeline(G, 'AT-001')
print(f"Total events: {len(events)}")
print()

step_labels = {
    0: 'Task Start',
    1: 'Policy Routing',
    2: 'Evidence Gathering',
    3: 'Decisions Made',
    4: 'Memory Recalled',
    5: 'Memory Stored',
    6: 'Task Complete',
}

current_step = -1
for ev in events:
    step = ev['step']
    if step != current_step:
        print(f"── Step {step}: {step_labels.get(step,'')} ──")
        current_step = step
    ts = ev.get('timestamp','')
    ts_short = ts[11:19] if ts and len(ts) > 10 else ''
    print(f"  {ev['icon']} {ev['event']}")
    if ev.get('detail'):
        print(f"     {ev['detail']}")
    if ts_short:
        print(f"     @ {ts_short}")
""",
            ),
            (
                "WHAT? — The three decisions",
                """\
decisions = get_decisions_for_task(G, 'AT-001')
print("WHAT did the agent decide?")
print()
for dec in sorted(decisions, key=lambda d: d['id']):
    props = dec.get('properties', {})
    eff   = compute_decision_confidence(G, dec['id'])
    print(f"[{dec['id']}] action: {props.get('action')}")
    print(f"  value     : {props.get('value','')}")
    print(f"  stored conf: {props.get('confidence')}  |  effective: {eff}")
    print(f"  made_at   : {props.get('made_at','?')[11:19]}")
    print()
""",
            ),
            (
                "HOW? — Full evidence chain for each decision",
                """\
print("HOW were the decisions made?  (evidence chains)")
print()
for dec in sorted(get_decisions_for_task(G, 'AT-001'), key=lambda d: d['id']):
    dec_id = dec['id']
    ev_list = get_evidence_for_decision(G, dec_id)
    eff = compute_decision_confidence(G, dec_id)
    print(f"{dec_id}: effective confidence = {eff}")
    if ev_list:
        scores = [ev.get('properties',{}).get('confidence',1.0) for ev in ev_list]
        bn_conf = min(scores)
        for ev in ev_list:
            conf = ev.get('properties',{}).get('confidence',1.0)
            src  = get_domain_source_for_evidence(G, ev['id'])
            src_label = src.get('label', src['id']) if src else '?'
            bn = ' ← BOTTLENECK' if conf == bn_conf and len(ev_list) > 1 else ''
            print(f"  GROUNDED_BY {ev['id']} (conf={conf}){bn}")
            print(f"    CITES → {src_label if src else '?'}")
    else:
        print(f"  (no evidence — policy-driven)")
    print()
""",
            ),
            (
                "WHY? — Policy context for each decision",
                """\
print("WHY were the decisions made?  (policy context)")
print()
trail = get_audit_trail(G, 'AT-001')
applied = [p['id'] for p in trail['policies']]
print(f"Policies applied to AT-001: {applied}")
print()

for dec in sorted(get_decisions_for_task(G, 'AT-001'), key=lambda d: d['id']):
    required_by = [
        dst for _, dst, attrs in G.out_edges(dec['id'], data=True)
        if attrs.get('relation') == 'REQUIRED_BY'
    ]
    print(f"{dec['id']}: {dec.get('properties',{}).get('action','?')}")
    if required_by:
        for pid in required_by:
            pnode  = G.nodes.get(pid, {})
            pprops = pnode.get('properties', {})
            print(f"  REQUIRED_BY {pid} (obligation, not inference)")
            print(f"    → {pprops.get('name','')}  condition: {pprops.get('condition','?')}")
    else:
        print(f"  No REQUIRED_BY edges — purely evidence-driven inference")
    print()
""",
            ),
            (
                "Stored vs effective confidence — why it matters",
                """\
print("Stored confidence (LLM self-reported) vs Effective (evidence-derived):")
print()
print(f"{'Decision':<10} {'Stored':>8} {'Effective':>10} {'Diff':>6}  Compliance")
print("-" * 55)
for dec in sorted(get_decisions_for_task(G, 'AT-001'), key=lambda d: d['id']):
    stored = dec.get('properties',{}).get('confidence', 0.0)
    eff    = compute_decision_confidence(G, dec['id'])
    diff   = eff - stored
    comp   = 'use effective' if abs(diff) > 0.001 else 'match'
    print(f"{dec['id']:<10} {stored:>8.2f} {eff:>10.2f} {diff:>+6.2f}  {comp}")

print()
print("DEC-001: stored=0.95 (LLM said '95% confident')")
print("         effective=0.80 (min evidence confidence, bottleneck=EV-004)")
print("         Compliance reports should cite 0.80 — the verifiable figure.")
""",
            ),
            (
                "PR-003 non-firing proof — escalation audit",
                """\
max_eff = compute_task_max_confidence(G, 'AT-001')
threshold = 0.70  # PR-003 condition

print(f"PR-003 condition: max_decision_confidence < {threshold}")
print(f"AT-001 max effective confidence: {max_eff}")
print(f"Threshold cleared: {max_eff >= threshold}  →  PR-003 did NOT fire")
print()
print("Audit verdict:")
if max_eff >= threshold:
    print("  ✅ PR-003 correctly did not fire.")
    print("     Evidence: max(eff conf) = {:.2f} > {:.2f} threshold".format(max_eff, threshold))
    print("     AT-001 APPLIED_POLICY edges: no PR-003 edge present")
    applied = [p['id'] for p in get_audit_trail(G, 'AT-001')['policies']]
    print(f"     Applied: {applied}")
else:
    print("  ⚠️  PR-003 should have fired but did not — investigate.")
""",
            ),
            (
                "explain_decision() — the full audit function",
                """\
def explain_decision(G, decision_id: str) -> dict:
    \"\"\"Answer WHAT / HOW / WHY for a single Decision node.\"\"\"
    dec_node  = G.nodes.get(decision_id, {})
    dec_props = dec_node.get('properties', {})
    evidence  = get_evidence_for_decision(G, decision_id)
    eff_conf  = compute_decision_confidence(G, decision_id)
    bottleneck = min(evidence,
                     key=lambda e: e.get('properties',{}).get('confidence',1.0),
                     default=None)
    required_by = [
        dst for _, dst, attrs in G.out_edges(decision_id, data=True)
        if attrs.get('relation') == 'REQUIRED_BY'
    ]
    return {
        'what': {
            'action':            dec_props.get('action'),
            'value':             dec_props.get('value'),
            'stored_confidence': dec_props.get('confidence'),
        },
        'how': {
            'effective_confidence': eff_conf,
            'bottleneck':          bottleneck['id'] if bottleneck else None,
            'evidence_chain': [
                {'id': ev['id'],
                 'confidence': ev.get('properties',{}).get('confidence'),
                 'source': (get_domain_source_for_evidence(G, ev['id']) or {}).get('id')}
                for ev in evidence
            ],
        },
        'why': {
            'required_by_policies': required_by,
            'escalation_warranted': eff_conf < 0.70,
        },
    }

# Test for DEC-001
import pprint
pprint.pprint(explain_decision(G, 'DEC-001'))
""",
            ),
        ],
    },

    # ── nb07 ─────────────────────────────────────────────────────────────────
    {
        "filename": "07_agent_demo.ipynb",
        "title":    "Module 7: End-to-End Agent Demo — All 6 Runtime Functions",
        "description": (
            "A real AI agent (OpenAI GPT-4o-mini) reads the AKG to select tools, "
            "gathers evidence, makes decisions, and writes back to the graph. "
            "This notebook runs in simulation mode (no API key needed) and "
            "optionally in live mode if OPENAI_API_KEY is set."
        ),
        "sections": [
            (
                "Graph-backed tool implementations",
                """\
import json

def customer_lookup(customer_id: str) -> dict:
    if customer_id not in G:
        return {'error': f'{customer_id} not found'}
    props  = G.nodes[customer_id].get('properties', {})
    orders = []
    for _, dst, attrs in G.out_edges(customer_id, data=True):
        if attrs.get('relation') == 'PLACED' and G.nodes[dst].get('type') == 'Order':
            op = G.nodes[dst].get('properties', {})
            prod_label = next(
                (G.nodes[pdst].get('label','?')
                 for _, pdst, pa in G.out_edges(dst, data=True)
                 if pa.get('relation') == 'CONTAINS'), '?')
            orders.append({'order_id': dst, 'date': op.get('date'),
                           'product': prod_label, 'status': op.get('status'),
                           'return_eligible_until': op.get('return_eligible_until')})
    return {'name': props.get('name'), 'tier': props.get('tier'),
            'ltv_usd': props.get('total_lifetime_value'), 'orders': orders}

def kb_search(query: str) -> list:
    results = []
    for nid, attrs in G.nodes(data=True):
        if attrs.get('type') == 'KBArticle':
            ap  = attrs.get('properties', {})
            txt = (ap.get('title','') + ' ' + ap.get('summary','') +
                   ' ' + ' '.join(ap.get('tags',[]))).lower()
            score = sum(1 for kw in query.lower().split() if kw in txt)
            if score > 0:
                results.append({'id': nid, 'title': ap.get('title'),
                                 'severity': ap.get('severity'),
                                 'fix_available': ap.get('fix_available'),
                                 'fix_version': ap.get('fix_version','N/A'),
                                 'relevance': round(min(score/5,1.0),2)})
    return sorted(results, key=lambda r: r['relevance'], reverse=True)[:3]

def warranty_check(customer_id: str) -> list:
    warranties = []
    for nid, attrs in G.nodes(data=True):
        if attrs.get('type') == 'Warranty':
            for _, dst, ea in G.out_edges(nid, data=True):
                if ea.get('relation') == 'OWNED_BY' and dst == customer_id:
                    wp = attrs.get('properties', {})
                    warranties.append({'id': nid, 'type': wp.get('type'),
                                       'active': wp.get('active'),
                                       'expires': wp.get('end_date'),
                                       'coverage': wp.get('coverage')})
    return warranties

# Quick smoke test
print("customer_lookup('C-12345'):", json.dumps(customer_lookup('C-12345'), indent=2)[:300], "...")
""",
            ),
            (
                "Step 1 — F4: Policy routing",
                """\
CATEGORY = 'Battery'
TIER     = 'Gold'

fired = evaluate_policies(CATEGORY, TIER)
seq   = get_tool_sequence_for_scenario(CATEGORY, TIER)

print(f"Scenario: {CATEGORY} + {TIER}")
print(f"Policies fired: {[r['id'] for r in fired]}")
print()
for r in sorted(fired, key=lambda r: r.get('priority',99)):
    print(f"  [{r['id']}] {r['name']}  (priority {r.get('priority','?')})")
    print(f"    condition : {r.get('condition',{})}")
    print(f"    contributes: {r.get('tool_sequence', r.get('tool_sequence_addition', []))}")
    print()
print(f"Final tool sequence: {seq}")
""",
            ),
            (
                "Step 2 — F3: Run tool sequence, gather evidence",
                """\
print("Running tool sequence:", seq)
print()

tool_results = {}

for tool in seq:
    if tool == 'CustomerLookup':
        result = customer_lookup('C-12345')
        tool_results['CustomerLookup'] = result
        print(f"✓ CustomerLookup → {result['name']} ({result['tier']}) "
              f"LTV ${result['ltv_usd']}")
        print(f"  Orders: {[o['order_id'] for o in result['orders']]}")

    elif tool == 'KBSearch':
        result = kb_search('MacBook Air M5 battery drain after update')
        tool_results['KBSearch'] = result
        print(f"\\n✓ KBSearch → {len(result)} article(s) found")
        for a in result:
            print(f"  {a['id']}: {a['title']}")
            print(f"    severity={a['severity']}  fix={a['fix_version']}  "
                  f"relevance={a['relevance']}")

    elif tool == 'WarrantyCheck':
        result = warranty_check('C-12345')
        tool_results['WarrantyCheck'] = result
        print(f"\\n✓ WarrantyCheck → {len(result)} warranty/ies")
        for w in result:
            print(f"  {w['id']}: {w['type']} active={w['active']} expires={w['expires']}")

print()
""",
            ),
            (
                "Step 3 — F3+F6: Evidence nodes and decisions from graph",
                """\
# Replay the existing AT-001 evidence and decisions from the graph
trail = get_audit_trail(G, 'AT-001')

print("Evidence nodes (F3: Evidence Grounding):")
for ev in sorted(trail['evidence'], key=lambda e: e['id']):
    props = ev.get('properties', {})
    conf  = props.get('confidence', 0.0)
    src   = get_domain_source_for_evidence(G, ev['id'])
    print(f"  {ev['id']} ({props.get('source_type')}) conf={conf} "
          f"CITES {src['id'] if src else '?'}")

print()
print("Decisions (F6: Decision Traceability):")
for dec in sorted(trail['decisions'], key=lambda d: d['id']):
    props = dec.get('properties', {})
    eff   = compute_decision_confidence(G, dec['id'])
    ev_ids = [ev['id'] for ev in dec.get('grounded_by', [])]
    print(f"  {dec['id']}: {props.get('action')} "
          f"stored={props.get('confidence')} effective={eff}")
    print(f"    grounded_by: {ev_ids or ['policy-driven']}")
""",
            ),
            (
                "Step 4 — F1+F2: Task state and memory",
                """\
task_props = trail['task'].get('properties', {})
print("F1: Task State")
print(f"  status    : {task_props.get('status')}")
print(f"  started   : {task_props.get('started')}")
print(f"  completed : {task_props.get('completed')}")
print(f"  duration  : {task_props.get('duration_seconds')}s")
print()

print("F2: Memory")
for mem in trail['memory_used']:
    mp = mem.get('properties', {})
    print(f"  READ  {mem['id']}  relevance={mp.get('relevance_score')}  "
          f"expires={mp.get('expires','never')}")
for mem in trail['memory_stored']:
    mp = mem.get('properties', {})
    print(f"  WRITE {mem['id']}  relevance={mp.get('relevance_score')}  "
          f"expires={mp.get('expires','never')}")
""",
            ),
            (
                "Graph before → after: node count comparison",
                """\
G_domain  = build_nx_graph(include_operational=False)
G_full    = build_nx_graph(include_operational=True)

from collections import Counter
before_types = Counter(d.get('type','?') for _, d in G_domain.nodes(data=True))
after_types  = Counter(d.get('type','?') for _, d in G_full.nodes(data=True))
new_types    = {k: v for k, v in after_types.items() if k not in before_types}

print(f"Before agent run:  {G_domain.number_of_nodes()} nodes, {G_domain.number_of_edges()} edges")
print(f"After agent run:   {G_full.number_of_nodes()} nodes,  {G_full.number_of_edges()} edges")
print()
print("New node types (operational layer):")
for t, c in sorted(new_types.items()):
    ids = [n for n, d in G_full.nodes(data=True) if d.get('type')==t]
    print(f"  {t:<16} +{c}  → {ids}")
""",
            ),
            (
                "All 6 runtime functions — activation summary for AT-001",
                """\
FUNCTION_SUMMARY = [
    (1, 'State Management',     'AgentTask',  'AT-001: PENDING → IN_PROGRESS → RESOLVED (105s)'),
    (2, 'Memory Structure',     'MemorySlot', 'MEM-001/002 recalled; MEM-003 stored post-run'),
    (3, 'Evidence Grounding',   'Evidence',   '4 nodes: EV-001(0.95) EV-002(1.0) EV-003(1.0) EV-004(0.80)'),
    (4, 'Tool Routing',         'PolicyRule', 'PR-001+PR-002 → [CustomerLookup, KBSearch, WarrantyCheck]'),
    (5, 'Operational Policy',   'PolicyRule', 'PR-002 required DEC-002/DEC-003; PR-003 did not fire'),
    (6, 'Decision Traceability','Decision',   'DEC-001(eff=0.80) DEC-002(1.0) DEC-003(1.0) — full audit'),
]

print("AT-001 — All 6 runtime functions activated:")
print()
for fn, name, node_type, detail in FUNCTION_SUMMARY:
    print(f"F{fn}: {name:<26} [{node_type}]")
    print(f"    {detail}")
    print()
""",
            ),
            (
                "Live agent (optional — requires OPENAI_API_KEY)",
                """\
import os

api_key = os.environ.get('OPENAI_API_KEY', '')
if not api_key:
    # Try .env in repo root (two levels up from notebooks/)
    env_path = os.path.join('..', '..', '.env')
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                if line.startswith('OPENAI_API_KEY='):
                    api_key = line.split('=',1)[1].strip().strip('"').strip("'")

if not api_key:
    print("OPENAI_API_KEY not found.")
    print("To run the live agent:")
    print("  1. Create a .env file in the repo root: OPENAI_API_KEY=sk-...")
    print("  2. Re-run this cell")
    print()
    print("Simulation mode above used all the same data — same educational value.")
else:
    print(f"API key found (sk-...{api_key[-4:]})")
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        # Run a quick test completion
        resp = client.chat.completions.create(
            model='gpt-4o-mini',
            messages=[
                {'role': 'system', 'content': 'You are a helpful assistant.'},
                {'role': 'user', 'content': (
                    'Sanjeev has a MacBook Air M5 with battery drain after macOS 15.3.1. '
                    'KB-2026-0412 confirms a fix in 15.3.2. He has AppleCare+ active. '
                    'His order is within the return window until 2026-05-31. '
                    'Summarise the recommended action in 2 sentences.'
                )},
            ],
            max_tokens=150,
        )
        print("Live agent response:")
        print(resp.choices[0].message.content)
    except Exception as e:
        print(f"Error: {e}")
""",
            ),
        ],
    },

]


# ── Notebook builder ──────────────────────────────────────────────────────────

def make_notebook(nb_def: dict) -> nbf.NotebookNode:
    nb    = nbf.v4.new_notebook()
    cells = []

    # Title + description
    cells.append(nbf.v4.new_markdown_cell(
        f"# {nb_def['title']}\n\n"
        f"{nb_def['description']}\n\n"
        f"---\n*{SERIES_TAG}*"
    ))

    # Shared setup
    cells.append(nbf.v4.new_code_cell(
        "# Install dependencies if needed\n"
        "# !pip install networkx plotly nbformat\n\n"
        + _SETUP
    ))

    # Sections
    for section_title, code in nb_def["sections"]:
        cells.append(nbf.v4.new_markdown_cell(f"## {section_title}"))
        cells.append(nbf.v4.new_code_cell(code))

    # Footer
    nb_index = NOTEBOOKS.index(nb_def) + 1
    next_nb  = NOTEBOOKS[nb_index]["title"] if nb_index < len(NOTEBOOKS) else None
    footer   = "---\n**Next:** " + (f"Move to `{NOTEBOOKS[nb_index]['filename']}`." if next_nb else "You have completed all 7 notebooks! Run `streamlit run ../app.py` to explore the interactive app.")
    cells.append(nbf.v4.new_markdown_cell(footer))

    nb.cells = cells
    nb.metadata = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
            "version": "3.13.0",
        },
    }
    return nb


def main():
    import io, sys
    # Ensure stdout handles Unicode on Windows (cp1252 terminals)
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf_8"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    print(f"Generating {len(NOTEBOOKS)} notebooks -> {NB_DIR}/")
    for nb_def in NOTEBOOKS:
        nb   = make_notebook(nb_def)
        path = os.path.join(NB_DIR, nb_def["filename"])
        with open(path, "w", encoding="utf-8") as f:
            nbf.write(nb, f)
        cell_count = len(nb.cells)
        print(f"  OK {nb_def['filename']}  ({cell_count} cells)")
    print(f"\nDone. Open with:  jupyter notebook {NB_DIR}/")


if __name__ == "__main__":
    main()
