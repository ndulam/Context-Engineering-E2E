"""
[MODULE 4]: Evidence Grounding  (F3)
──────────────────────────────────────
Run:  python scripts/04_evidence_grounding.py
      (from 02-applied-knowledge-graph/ directory)

Runtime Function 3 — Evidence Grounding:
  Every decision the agent makes is linked by GROUNDED_BY edges
  to the Evidence nodes that justified it. Evidence in turn
  CITES domain nodes (KBArticle, Warranty, SupportTicket, WebActivity).

  Key formula:
    effective_confidence(decision) = min(evidence confidence scores)
    A decision is only as strong as its weakest evidence.
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.graph_utils import (
    build_nx_graph,
    get_evidence_for_decision,
    get_evidence_for_task,
    get_decisions_for_task,
    get_domain_source_for_evidence,
    get_audit_trail,
)
from shared.akg_utils import compute_decision_confidence, confidence_color

DIVIDER = "─" * 64

SOURCE_TIERS = {
    "Warranty":      {"confidence": 1.00, "reason": "Contractual obligation, authoritative"},
    "SupportTicket": {"confidence": 1.00, "reason": "Customer-reported, first-hand"},
    "KBArticle":     {"confidence": 0.95, "reason": "Curated knowledge, inference possible"},
    "WebActivity":   {"confidence": 0.80, "reason": "Behavioral signal, indirect"},
}


def section(title: str):
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def confidence_bar(score: float, width: int = 30) -> str:
    """ASCII confidence bar."""
    filled = int(score * width)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{bar}] {score:.0%}"


def print_evidence_card(ev: dict, G) -> None:
    """Print a detailed evidence node entry."""
    eid    = ev.get("id", "?")
    label  = ev.get("label", "?")
    props  = ev.get("properties", {})
    conf   = props.get("confidence", 0.0)
    tool   = props.get("tool_used", "?")
    src_id = props.get("source_id", "?")
    ts     = props.get("retrieved_at", "?")

    # Find the domain source
    dom = get_domain_source_for_evidence(G, eid)
    dom_type  = dom.get("type", "?") if dom else "?"
    dom_label = dom.get("label", src_id) if dom else src_id

    print(f"\n  [{eid}] {label}")
    print(f"    Tool       : {tool}")
    print(f"    Source     : {dom_type}({dom_label})")
    print(f"    Confidence : {confidence_bar(conf)}")
    print(f"    Retrieved  : {ts}")
    tier_info = SOURCE_TIERS.get(dom_type, {})
    if tier_info:
        print(f"    Tier reason: {tier_info['reason']}")


def main():
    print("\n[MODULE 4] EVIDENCE GROUNDING  (F3)")
    print("Every decision must be grounded in evidence from the domain layer.")
    print("The graph makes provenance explicit and auditable.")

    G     = build_nx_graph(include_operational=True)
    trail = get_audit_trail(G, "AT-001")

    # ── Source type tiers ────────────────────────────────────────────────────
    section("EVIDENCE SOURCE TIERS — confidence by source type")
    print(f"\n  {'Source Type':<18} {'Confidence':>12}  {'Rationale'}")
    print(f"  {'─'*18} {'─'*12}  {'─'*38}")
    for stype, info in sorted(SOURCE_TIERS.items(), key=lambda x: -x[1]["confidence"]):
        bar = confidence_bar(info["confidence"], 20)
        print(f"  {stype:<18} {bar}  {info['reason']}")

    print("\n  Rule: effective_confidence(decision) = min(evidence confidence scores)")
    print("  One weak source contaminates the entire decision chain.")

    # ── Evidence in AT-001 ──────────────────────────────────────────────────
    section("EVIDENCE NODES — gathered during AT-001")
    evidence = get_evidence_for_task(G, "AT-001")
    print(f"\n  {len(evidence)} evidence nodes gathered (EV-001 to EV-004):")
    for ev in sorted(evidence, key=lambda e: e.get("id", "")):
        print_evidence_card(ev, G)

    # ── Decision grounding ───────────────────────────────────────────────────
    section("DECISION GROUNDING — GROUNDED_BY edges for each decision")
    decisions = get_decisions_for_task(G, "AT-001")
    for dec in sorted(decisions, key=lambda d: d.get("id", "")):
        did    = dec.get("id", "?")
        label  = dec.get("label", "?")
        props  = dec.get("properties", {})
        action = props.get("action", "?")
        conf   = compute_decision_confidence(G, did)

        ev_list = get_evidence_for_decision(G, did)
        ev_ids  = [e["id"] for e in ev_list]
        ev_confs = [e.get("properties", {}).get("confidence", 0.0) for e in ev_list]

        bottleneck = min(ev_list, key=lambda e: e.get("properties", {}).get("confidence", 1.0),
                         default=None)
        bottleneck_str = ""
        if bottleneck:
            bc = bottleneck.get("properties", {}).get("confidence", 0.0)
            bottleneck_str = f"  <-- BOTTLENECK: {bottleneck['id']} ({bc:.0%})"

        print(f"\n  [{did}] {label}")
        print(f"    Action          : {action}")
        print(f"    Evidence chain  : {', '.join(ev_ids) or 'none'}")
        if ev_confs:
            conf_strs = [f"{e['id']}={e.get('properties',{}).get('confidence',0.0):.0%}"
                         for e in ev_list]
            print(f"    Confidences     : {', '.join(conf_strs)}")
        print(f"    Effective conf  : {confidence_bar(conf)}{bottleneck_str}")
        policy_req = props.get("policy_required", False)
        if policy_req:
            policy_id = props.get("policy_id", "?")
            print(f"    Required by     : {policy_id}  (REQUIRED_BY edge — not just GROUNDED_BY)")

    # ── Bottleneck demonstration ─────────────────────────────────────────────
    section("BOTTLENECK PRINCIPLE — the weakest evidence limits all decisions")
    print("""
  DEC-001 confidence calculation:
    Evidence chain: EV-001 (KB, 95%) + EV-003 (Warranty, 100%) + EV-004 (Web, 80%)
    effective_confidence = min(0.95, 1.00, 0.80) = 0.80

    EV-004 (WebActivity, behavioral signal) is the bottleneck.
    Even though warranty data is authoritative (100%), the decision is
    capped at 0.80 because web activity is less reliable.

  Why min() not avg()?
    A decision is as strong as its WEAKEST justification.
    If one evidence source is unreliable, the decision is unreliable.
    Using average would hide the weak link.
    """)

    # ── What-if analysis ─────────────────────────────────────────────────────
    section("WHAT-IF ANALYSIS — what if we remove EV-004 (WebActivity)?")
    # Manual what-if: DEC-001 without EV-004
    all_ev = {e["id"]: e for e in evidence}
    ev_001 = all_ev.get("EV-001")
    ev_003 = all_ev.get("EV-003")
    ev_004 = all_ev.get("EV-004")

    if ev_001 and ev_003:
        base_confs = [
            ev_001.get("properties", {}).get("confidence", 0.0),
            ev_003.get("properties", {}).get("confidence", 0.0),
        ]
        whatif_conf = min(base_confs)
        print(f"\n  Original DEC-001 evidence: EV-001 (95%), EV-003 (100%), EV-004 (80%)")
        print(f"  Original effective_conf  = min(0.95, 1.00, 0.80) = 0.80")
        print(f"\n  Without EV-004 (web activity):")
        print(f"  Remaining chain : EV-001 (95%), EV-003 (100%)")
        print(f"  New effective   = min(0.95, 1.00) = {whatif_conf:.0%}")
        print(f"\n  Impact: confidence rises 0.80 → {whatif_conf:.0%}")
        print(f"  But: we lose behavioral context (recent battery searches).")
        print(f"  Trade-off: more confidence vs less evidence breadth.")
    else:
        print("  (evidence data not available for what-if)")

    # ── GROUNDED_BY vs REQUIRED_BY ───────────────────────────────────────────
    section("GROUNDED_BY vs REQUIRED_BY — two distinct edge types")
    print("""
  GROUNDED_BY  (Decision --> Evidence)
    Meaning: This evidence supports / justifies this decision.
    Origin:  Agent gathered the evidence and used it to decide.
    Typical: DEC-001 GROUNDED_BY EV-001, EV-003, EV-004

  REQUIRED_BY  (Decision --> PolicyRule)
    Meaning: This policy rule mandated this action.
    Origin:  PolicyRule fired and its action was obligatory.
    Typical: DEC-002 REQUIRED_BY PR-002 (Gold tier = free return label)

  Why distinguish?
    GROUNDED_BY = inference chain   (agent's reasoning)
    REQUIRED_BY = obligation chain  (policy enforcement)

  In the graph you can ask:
    "Which decisions were discretionary?"  → no REQUIRED_BY edge
    "Which decisions were mandatory?"      → has REQUIRED_BY edge
    """)
    # Show DEC-002 edges
    print("  DEC-002 edge types in AT-001:")
    for src, dst, attrs in G.edges(data=True):
        if src == "DEC-002":
            rel   = attrs.get("relation", "?")
            dtype = G.nodes[dst].get("type", "?")
            dlbl  = G.nodes[dst].get("label", dst)
            print(f"    DEC-002 --[{rel}]--> {dst} ({dtype}: {dlbl})")

    # ── Graph provenance ─────────────────────────────────────────────────────
    section("PROVENANCE CHAIN — from decision back to source data")
    print("\n  DEC-001 full provenance chain:")
    print()
    print("  [OPERATIONAL] Decision: DEC-001")
    print("       |")
    print("       GROUNDED_BY")
    print("       |")
    print("  [OPERATIONAL] Evidence: EV-001  (KB match, 95%)")
    print("       |")
    print("       CITES")
    print("       |")
    print("  [DOMAIN]      KBArticle: KB-1001  (Battery Optimization Guide)")
    print()
    print("  This chain is fully graph-traversable — no log parsing needed.")
    print("  Run: get_domain_source_for_evidence(G, 'EV-001') to walk it.")

    section("KEY INSIGHT")
    print("  Without evidence grounding:")
    print("    - Decisions are unjustifiable (black box)")
    print("    - Debugging requires log parsing")
    print("    - Confidence is self-reported, not derived")
    print()
    print("  With evidence grounding (F3):")
    print("    - Every decision has a traceable justification chain")
    print("    - Confidence is bottleneck-computed, not claimed")
    print("    - Provenance is a graph traversal, not a log search")

    print(f"\n{DIVIDER}")
    print("  Next: python scripts/05_tool_routing_policy.py")
    print(f"{DIVIDER}\n")


if __name__ == "__main__":
    main()
