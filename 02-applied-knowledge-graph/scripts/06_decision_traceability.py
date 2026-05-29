"""
[MODULE 6]: Decision Traceability  (F6)
─────────────────────────────────────────
Run:  python scripts/06_decision_traceability.py
      (from 02-applied-knowledge-graph/ directory)

Runtime Function 6 — Decision Traceability:
  The AKG is a complete, queryable audit log of every action taken.

  For each decision you can answer:
    WHAT  — which action was taken
    HOW   — which evidence grounded it (confidence chain)
    WHY   — which policy required it (obligation chain)

  14 chronological events are recorded for AT-001, covering
  all 6 runtime functions from task start to memory storage.
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.graph_utils import (
    build_nx_graph,
    get_audit_trail,
    get_evidence_for_decision,
    get_decisions_for_task,
    get_domain_source_for_evidence,
)
from shared.akg_utils import (
    build_audit_timeline,
    compute_decision_confidence,
    compute_task_max_confidence,
)

DIVIDER = "─" * 64

STEP_LABELS = {
    0: "Task Start       (F1: State Management)",
    1: "Policy Routing   (F4+F5: Tool Routing & Policy)",
    2: "Evidence Gathered(F3: Evidence Grounding)",
    3: "Decisions Made   (F6: Decision Traceability)",
    4: "Memory Recalled  (F2: Memory Structure)",
    5: "Memory Stored    (F2: Memory Structure)",
    6: "Task Completed   (F1: State Management)",
}


def section(title: str):
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def confidence_bar(score: float, width: int = 24) -> str:
    filled = int(score * width)
    return "[" + "█" * filled + "░" * (width - filled) + f"] {score:.0%}"


def explain_decision(G, decision_id: str) -> None:
    """
    Print the WHAT / HOW / WHY explanation for a single decision.
    This is the core F6 function — everything answerable by graph traversal.
    """
    if decision_id not in G:
        print(f"  Decision {decision_id} not found in graph.")
        return

    d      = G.nodes[decision_id]
    props  = d.get("properties", {})
    label  = d.get("label", decision_id)
    action = props.get("action", "?")
    conf   = compute_decision_confidence(G, decision_id)
    made_at = props.get("made_at", "?")

    evidence  = get_evidence_for_decision(G, decision_id)
    ev_confs  = [(e["id"], e.get("properties",{}).get("confidence", 0.0)) for e in evidence]

    # Find if a policy REQUIRED this decision
    required_by = []
    for src, dst, attrs in G.in_edges(decision_id, data=True):
        if attrs.get("relation") == "REQUIRED_BY" and G.nodes[src].get("type") == "PolicyRule":
            required_by.append((src, G.nodes[src].get("label", src)))
    # Also check out-edges labelled REQUIRED_BY
    for src2, dst2, attrs in G.out_edges(decision_id, data=True):
        if attrs.get("relation") == "REQUIRED_BY" and G.nodes[dst2].get("type") == "PolicyRule":
            required_by.append((dst2, G.nodes[dst2].get("label", dst2)))

    # Find bottleneck evidence
    if evidence:
        bottleneck = min(evidence, key=lambda e: e.get("properties",{}).get("confidence", 1.0))
        bn_conf = bottleneck.get("properties",{}).get("confidence", 0.0)
        bn_label = bottleneck.get("label", bottleneck.get("id"))
    else:
        bottleneck = None
        bn_conf = conf
        bn_label = "no evidence"

    print(f"\n  ┌── [{decision_id}] {label}")
    print(f"  │")
    print(f"  ├── WHAT  → Action: {action}")
    print(f"  │          Made at: {made_at}")
    print(f"  │          Effective confidence: {confidence_bar(conf)}")
    print(f"  │")

    if evidence:
        print(f"  ├── HOW   → Grounded by {len(evidence)} evidence node(s):")
        for eid, econf in ev_confs:
            dom = get_domain_source_for_evidence(G, eid)
            dom_label = dom.get("label", "?") if dom else "?"
            dom_type  = dom.get("type", "?") if dom else "?"
            bn_marker = "  <-- BOTTLENECK" if eid == (bottleneck["id"] if bottleneck else "") else ""
            print(f"  │          {eid} ({econf:.0%}) CITES {dom_type}({dom_label}){bn_marker}")
        print(f"  │          Bottleneck: {bn_label} ({bn_conf:.0%})")
    else:
        print(f"  ├── HOW   → No GROUNDED_BY edges (policy-mandated action)")

    if required_by:
        print(f"  │")
        print(f"  ├── WHY   → Required by policy:")
        for pid, plabel in required_by:
            print(f"  │          {pid}: {plabel}")
    else:
        print(f"  │")
        print(f"  ├── WHY   → Discretionary (no REQUIRED_BY — agent's own inference)")

    print(f"  └─────────────────────────────────────────────────────")


def main():
    print("\n[MODULE 6] DECISION TRACEABILITY  (F6)")
    print("F6: Every decision is queryable — WHAT, HOW, and WHY.")
    print("The graph is the audit log. No log parsing needed.")

    G     = build_nx_graph(include_operational=True)
    trail = get_audit_trail(G, "AT-001")

    # ── Full audit trail ─────────────────────────────────────────────────────
    section("FULL AUDIT TRAIL — AT-001 (14 chronological events)")
    events = build_audit_timeline(G, "AT-001")
    print(f"\n  {len(events)} events recorded across 7 steps:\n")

    current_step = -1
    for ev in events:
        step = ev["step"]
        if step != current_step:
            current_step = step
            print(f"\n  === Step {step}: {STEP_LABELS.get(step, '')} ===")
        ts   = ev.get("timestamp") or ""
        icon = ev.get("icon", "-")
        print(f"  {icon}  {ev['event']}")
        print(f"       {ev['detail'][:75]}")
        if ts:
            print(f"       @ {ts}")

    # ── explain_decision for each decision ───────────────────────────────────
    section("F6: explain_decision() — WHAT / HOW / WHY for each decision")
    decisions = get_decisions_for_task(G, "AT-001")
    for dec in sorted(decisions, key=lambda d: d.get("id", "")):
        explain_decision(G, dec["id"])

    # ── Function contribution summary ────────────────────────────────────────
    section("F6 AUDIT PERSPECTIVE — 6 functions visible in the trail")
    contributions = [
        ("F1", "State Management",      "PENDING->IN_PROGRESS->RESOLVED in 105s"),
        ("F2", "Memory Structure",      "MEM-001/MEM-002 recalled; MEM-003 stored"),
        ("F3", "Evidence Grounding",    "4 evidence nodes, bottleneck at EV-004 (80%)"),
        ("F4", "Tool Routing",          "customer_lookup > kb_search > warranty_check > order_lookup"),
        ("F5", "Operational Policy",    "PR-001 + PR-002 fired; PR-003 correctly NOT fired"),
        ("F6", "Decision Traceability", "3 decisions, all with WHAT/HOW/WHY queryable from graph"),
    ]
    print()
    for fn, name, contribution in contributions:
        print(f"  [{fn}] {name:<24} {contribution}")

    # ── PR-003 non-firing proof ──────────────────────────────────────────────
    section("PR-003 NON-FIRING PROOF — graph-native audit")
    max_conf = compute_task_max_confidence(G, "AT-001")
    threshold = 0.70
    fired_policies = [p["id"] for p in trail.get("policies", [])]
    pr003_in_graph = "PR-003" in fired_policies

    print(f"\n  PR-003 condition: max_decision_confidence < {threshold:.2f}")
    print(f"\n  Evidence:")
    print(f"    1. APPLIED_POLICY edges from AT-001: {fired_policies}")
    print(f"    2. PR-003 in that list? {pr003_in_graph}")
    print(f"    3. max(effective_confidence) for AT-001 = {max_conf:.2f}")
    print(f"    4. {max_conf:.2f} < {threshold:.2f} ? {'YES (should have fired!)' if max_conf < threshold else 'NO (correctly skipped)'}")
    print()
    print("  CONCLUSION: PR-003 correctly did NOT fire.")
    print("  The confidence was sufficient — no human escalation needed.")
    print("  The graph proves this by ABSENCE: no APPLIED_POLICY edge to PR-003.")

    # ── Cross-task audit query ────────────────────────────────────────────────
    section("CROSS-TASK AUDIT QUERIES — what F6 enables")
    print("""
  These questions are answerable by graph traversal without log parsing:

  Q1: Which decisions were made with confidence < 85%?
      MATCH (d:Decision) WHERE d.properties.confidence < 0.85 RETURN d

  Q2: Which evidence sources were used most across all tasks?
      MATCH (e:Evidence)-[:CITES]->(src)
      RETURN src.type, COUNT(e) ORDER BY COUNT(e) DESC

  Q3: Which tasks had PR-002 fire (Gold tier free return label)?
      MATCH (t:AgentTask)-[:APPLIED_POLICY]->(p:PolicyRule {id:'PR-002'})
      RETURN t.id, t.properties.started

  Q4: For all DEC-001 type decisions, what was the bottleneck evidence?
      MATCH (d:Decision {label:'Update firmware'})-[:GROUNDED_BY]->(e:Evidence)
      RETURN d.id, e.id, e.properties.confidence ORDER BY e.properties.confidence

  Q5: Which decisions were required by policy vs agent discretion?
      MATCH (d:Decision)
      OPTIONAL MATCH (d)-[:REQUIRED_BY]->(p:PolicyRule)
      RETURN d.id, d.properties.action, p.id IS NOT NULL AS policy_required
    """)

    # ── Comparison: graph audit vs log audit ─────────────────────────────────
    section("GRAPH AUDIT vs LOG-BASED AUDIT")
    rows = [
        ("Question",                     "Log-based",              "Graph-based (F6)"),
        ("─"*30,                         "─"*24,                   "─"*30),
        ("What decision was made?",      "Parse JSON log",         "G.nodes['DEC-001']"),
        ("What evidence grounded it?",   "Correlate event IDs",    "GROUNDED_BY traversal"),
        ("Why was this policy applied?", "Search config + logs",   "APPLIED_POLICY + MATCHED_ON"),
        ("Cross-task confidence trend?", "Log aggregation query",  "Graph analytics on node props"),
        ("Was PR-003 suppressed?",       "Check for absent log line","Check for absent edge"),
        ("Replay / re-audit?",           "Re-parse logs",          "Re-traverse graph"),
    ]
    print()
    for label, log_based, graph_based in rows:
        print(f"  {label:<30} {log_based:<24} {graph_based}")

    section("KEY INSIGHT")
    print("  Traditional agent: decisions happen inside model weights.")
    print("  Applied KG: decisions are NODES. Justifications are EDGES.")
    print()
    print("  WHAT happened  = Decision node (action, confidence, made_at)")
    print("  HOW it happened = GROUNDED_BY --> Evidence --> CITES --> source")
    print("  WHY it happened = REQUIRED_BY --> PolicyRule (or absent = discretionary)")
    print()
    print("  F6 is not a feature you add later. It is the graph itself.")

    print(f"\n{DIVIDER}")
    print("  Next: python scripts/07_agent_demo.py")
    print(f"{DIVIDER}\n")


if __name__ == "__main__":
    main()
