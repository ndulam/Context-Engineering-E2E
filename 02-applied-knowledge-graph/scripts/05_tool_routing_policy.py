"""
[MODULE 5]: Tool Routing & Operational Policy  (F4 + F5)
──────────────────────────────────────────────────────────
Run:  python scripts/05_tool_routing_policy.py
      (from 02-applied-knowledge-graph/ directory)

Runtime Function 4 — Tool Routing:
  The AKG determines WHICH tools to call and IN WHAT ORDER,
  based on the task context and fired policy rules.

Runtime Function 5 — Operational Policy:
  PolicyRule nodes define conditions (IF ticket.category=Battery
  AND customer.tier=Gold THEN use [customer_lookup, kb_search, ...]).
  Rules are prioritised and merged via a two-pass algorithm.
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.graph_utils import (
    build_nx_graph,
    load_policies,
    get_nodes_by_type,
    get_audit_trail,
    get_policy_matches,
)
from shared.akg_utils import (
    evaluate_policies,
    get_tool_sequence_for_scenario,
)

DIVIDER = "─" * 64

SCENARIOS = [
    {"label": "Battery + Gold (AT-001)",  "category": "Battery",  "tier": "Gold"},
    {"label": "Battery + Standard",       "category": "Battery",  "tier": "Standard"},
    {"label": "Screen + Silver",          "category": "Screen",   "tier": "Silver"},
    {"label": "Keyboard + Gold",          "category": "Keyboard", "tier": "Gold"},
    {"label": "Performance + Gold",       "category": "Performance", "tier": "Gold"},
]


def section(title: str):
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def format_condition(cond) -> str:
    """Format a policy condition (dict or JSON string) as a readable string."""
    if isinstance(cond, str):
        try:
            import json as _json
            cond = _json.loads(cond)
        except Exception:
            return cond  # return as-is if not valid JSON
    if not isinstance(cond, dict):
        return str(cond)
    field = cond.get("field", "?")
    op    = cond.get("operator", "?")
    val   = cond.get("value", "?")
    base  = f"{field} {op} '{val}'"
    if "AND" in cond:
        sub = cond["AND"]
        base += f" AND {sub.get('field','?')} {sub.get('operator','?')} '{sub.get('value','?')}'"
    return base


def format_tool_sequence(tools: list, registry: dict, indent: int = 4) -> None:
    """Print a numbered tool sequence with latency from the registry."""
    pad = " " * indent
    for i, tool in enumerate(tools, 1):
        info      = registry.get(tool, {})
        latency   = info.get("latency_ms", info.get("avg_latency_ms", "?"))
        sources   = info.get("data_sources", [])
        sources_str = ", ".join(sources[:2]) if sources else "?"
        restricted = info.get("requires_approval_above_usd")
        approval   = f"  [approval > ${restricted}]" if restricted else ""
        print(f"{pad}{i}. {tool:<28} ~{latency}ms  [{sources_str}]{approval}")


def two_pass_merge_trace(fired_rules: list, registry: dict) -> list:
    """
    Execute and print a traced two-pass merge of tool sequences.
    Returns the final merged sequence.
    """
    # Pass 1: base sequences
    base_tools: list[str] = []
    print("\n  Pass 1 — Base sequences (most specific rule first):")
    for rule in sorted(fired_rules, key=lambda r: r.get("priority", 99)):
        seq = rule.get("tool_sequence", [])
        if seq:
            added = [t for t in seq if t not in base_tools]
            base_tools.extend(added)
            print(f"    {rule['id']} (priority {rule.get('priority','?')}): "
                  f"tool_sequence = {seq}")
            if added:
                print(f"      -> Added: {added}")
            else:
                print(f"      -> No new tools (all already present)")

    if not base_tools:
        print("    (no base sequences defined)")

    # Pass 2: supplementary additions
    final_tools = list(base_tools)
    print("\n  Pass 2 — Supplementary additions:")
    any_added = False
    for rule in sorted(fired_rules, key=lambda r: r.get("priority", 99)):
        additions = rule.get("tool_sequence_addition", [])
        if additions:
            added = [t for t in additions if t not in final_tools]
            final_tools.extend(added)
            print(f"    {rule['id']}: tool_sequence_addition = {additions}")
            if added:
                print(f"      -> Added: {added}")
                any_added = True
            else:
                print(f"      -> Already present, skipped")
    if not any_added:
        print("    (no supplementary tools added)")

    return final_tools


def main():
    print("\n[MODULE 5] TOOL ROUTING & OPERATIONAL POLICY  (F4 + F5)")
    print("F4: The AKG routes tool calls based on graph context.")
    print("F5: PolicyRule nodes encode routing and escalation logic.")

    G      = build_nx_graph(include_operational=True)
    data   = load_policies()
    rules  = data.get("rules", [])
    registry = data.get("tool_registry", {})

    # ── Policy overview ──────────────────────────────────────────────────────
    section("F5: ALL POLICY RULES")
    print(f"\n  {len(rules)} rules in policies.json:\n")
    print(f"  {'ID':<10} {'Priority':<10} {'Function':<6} {'Condition':<45} {'Action'}")
    print(f"  {'─'*10} {'─'*10} {'─'*6} {'─'*45} {'─'*20}")
    for rule in sorted(rules, key=lambda r: r.get("priority", 99)):
        cond_str = format_condition(rule.get("condition", {}))
        action   = rule.get("required_actions", rule.get("tool_sequence", []))
        action_str = str(action)[:20]
        fn_str = rule.get("function", "?")
        print(f"  {rule['id']:<10} {rule.get('priority',99):<10} {fn_str:<6} {cond_str:<45} {action_str}")

    # ── Tool registry ────────────────────────────────────────────────────────
    section("F4: TOOL REGISTRY")
    print(f"\n  {len(registry)} tools available:\n")
    print(f"  {'Tool':<28} {'Latency':>8}  {'Description'}")
    print(f"  {'─'*28} {'─'*8}  {'─'*44}")
    for tool_name, info in registry.items():
        latency  = f"~{info.get('latency_ms', info.get('avg_latency_ms','?'))}ms"
        desc     = info.get("description", "")[:44]
        approval = info.get("requires_approval_above_usd")
        approval_str = f"  [approval > ${approval}]" if approval else ""
        print(f"  {tool_name:<28} {latency:>8}  {desc}{approval_str}")

    # ── AT-001 policy evaluation ─────────────────────────────────────────────
    section("F5: POLICY EVALUATION — AT-001 (Battery + Gold + MacBook)")
    at001_category = "Battery"
    at001_tier     = "Gold"
    fired = evaluate_policies(at001_category, at001_tier)

    print(f"\n  Input:  ticket.category='{at001_category}', customer.tier='{at001_tier}'")
    print(f"  Result: {len(fired)} rule(s) fired:\n")
    for rule in fired:
        cond_str = format_condition(rule.get("condition", {}))
        print(f"    [{rule['id']}] Priority {rule.get('priority','?')}: {cond_str}")
        if rule.get("tool_sequence"):
            print(f"      tool_sequence:          {rule['tool_sequence']}")
        if rule.get("tool_sequence_addition"):
            print(f"      tool_sequence_addition: {rule['tool_sequence_addition']}")
        if rule.get("required_actions"):
            print(f"      required_actions:       {rule['required_actions']}")

    # ── Two-pass merge trace ─────────────────────────────────────────────────
    section("F4: TWO-PASS MERGE ALGORITHM — building the tool sequence")
    final_sequence = two_pass_merge_trace(fired, registry)
    print(f"\n  Final merged tool sequence for AT-001:")
    format_tool_sequence(final_sequence, registry)

    print("\n  Estimated total latency:")
    total_ms = sum(
        registry.get(t, {}).get("latency_ms",
            registry.get(t, {}).get("avg_latency_ms", 0))
        for t in final_sequence
    )
    print(f"    {total_ms}ms = {total_ms/1000:.2f}s (tools only, excludes LLM inference)")

    # ── All 5 scenarios ──────────────────────────────────────────────────────
    section("F4+F5: ROUTING ACROSS 5 SCENARIOS")
    print(f"\n  {'Scenario':<30} {'Rules':<12} {'Tool Sequence'}")
    print(f"  {'─'*30} {'─'*12} {'─'*40}")
    for sc in SCENARIOS:
        sc_fired   = evaluate_policies(sc["category"], sc["tier"])
        sc_seq     = get_tool_sequence_for_scenario(sc["category"], sc["tier"])
        fired_ids  = [r["id"] for r in sc_fired]
        seq_str    = " > ".join(sc_seq)[:45]
        print(f"  {sc['label']:<30} {str(fired_ids):<12} {seq_str}")

    # ── PR-003 non-firing proof ──────────────────────────────────────────────
    section("F5: PR-003 NON-FIRING — why AT-001 was NOT escalated")
    pr003_rules = [r for r in rules if r["id"] == "PR-003"]
    if pr003_rules:
        pr003   = pr003_rules[0]
        cond    = pr003.get("condition", {})
        cond_str = format_condition(cond)
        print(f"\n  PR-003 condition: {cond_str}")
        print(f"\n  Check for AT-001:")

        # Compute max confidence from graph
        trail = get_audit_trail(G, "AT-001")
        decs  = trail.get("decisions", [])
        if decs:
            from shared.akg_utils import compute_decision_confidence
            dec_confs = {}
            for dec in decs:
                did  = dec["id"]
                conf = compute_decision_confidence(G, did)
                dec_confs[did] = conf
                print(f"    {did} effective_confidence = {conf:.2f}")
            max_conf = max(dec_confs.values())
            threshold = float(cond.get("value", 0.70))
            fired_yn  = "YES" if max_conf < threshold else "NO"
            print(f"\n    max(effective_confidence) = {max_conf:.2f}")
            print(f"    PR-003 threshold          = {threshold:.2f}")
            print(f"    {max_conf:.2f} < {threshold:.2f} ?  -->  PR-003 fires: {fired_yn}")
            if fired_yn == "NO":
                print("\n    PROOF: PR-003 did NOT fire for AT-001.")
                print("    The APPLIED_POLICY edge to PR-003 is absent from the graph.")
                print("    This is verifiable by graph traversal — no log parsing needed.")
    else:
        print("  PR-003 not found in policies.json.")

    # ── Policy nodes in graph ────────────────────────────────────────────────
    section("F5: POLICYRULE NODES IN THE GRAPH")
    policy_nodes = get_nodes_by_type(G, "PolicyRule")
    print(f"\n  {len(policy_nodes)} PolicyRule nodes (only fired rules appear in the AKG):\n")
    for pn in policy_nodes:
        pid   = pn["id"]
        props = pn.get("properties", {})
        cond_str = format_condition(props.get("condition", {}))
        print(f"  [{pid}] {pn['label']}")
        print(f"    Condition     : {cond_str}")
        print(f"    Tool sequence : {props.get('tool_sequence', props.get('required_actions', []))}")
        print(f"    Priority      : {props.get('priority', '?')}")
        print()

    # ── Policy matches ───────────────────────────────────────────────────────
    section("F5: MATCHED_ON EDGES — why each rule fired")
    matches = get_policy_matches(G)
    print(f"\n  {len(matches)} MATCHED_ON edges in the graph:")
    for m in matches:
        print(f"    {m['policy_id']:<10} MATCHED_ON --> {m['matched_node']:<14}"
              f" ({m['matched_type']}: {m['matched_label']})")

    section("KEY INSIGHT: POLICY AS GRAPH DATA, NOT CODE")
    print("""
  Traditional approach:
    Policy = if/elif blocks in Python or YAML config
    Debugging: search code or config for the condition that fired
    Testing: run the agent and inspect logs
    Versioning: config file history in git

  AKG approach (F4 + F5):
    Policy = PolicyRule NODES in the graph
    Firing = APPLIED_POLICY edge from AgentTask to PolicyRule
    Matching = MATCHED_ON edge from PolicyRule to domain node
    Non-firing = absence of APPLIED_POLICY edge (provable!)

  Benefits:
    • Cross-session queries ("which policy fires most for Gold?")
    • Graph-native auditability ("show all tasks where PR-002 fired")
    • Policy + data in one query ("did the policy fire because of this customer?")
    """)

    print(f"\n{DIVIDER}")
    print("  Next: python scripts/06_decision_traceability.py")
    print(f"{DIVIDER}\n")


if __name__ == "__main__":
    main()
