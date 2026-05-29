"""
[MODULE 7]: End-to-End Agent Demo — All 6 Runtime Functions
────────────────────────────────────────────────────────────
Run:  python scripts/07_agent_demo.py
      (from 02-applied-knowledge-graph/ directory)

Modes:
  Simulation (default, no API key needed):
    Replays AT-001 from the graph — Sanjeev Mohan's battery complaint,
    resolved in 105s. All 6 runtime functions demonstrated.

  Live (requires OPENAI_API_KEY):
    Real GPT-4o-mini agent with graph-backed tools.
    Set OPENAI_API_KEY in .env or export it before running.
    python scripts/07_agent_demo.py --live

AT-001 scenario:
  Customer: Sanjeev Mohan (Gold tier)
  Issue:    MacBook Air 13" M5 — battery draining fast after update
  Result:   Firmware update + warranty confirmed + free return label
            (resolved in 105s)
"""
import sys, os, json, argparse
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import networkx as nx
from shared.graph_utils import (
    build_nx_graph,
    get_audit_trail,
    get_evidence_for_decision,
    get_decisions_for_task,
    get_domain_source_for_evidence,
    load_policies,
)
from shared.akg_utils import (
    build_audit_timeline,
    compute_decision_confidence,
    evaluate_policies,
    get_tool_sequence_for_scenario,
)

DIVIDER     = "─" * 64
THIN_DIVIDER = "-" * 64

# ── Load .env if present ─────────────────────────────────────────────────────
_env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
if os.path.exists(_env_path):
    with open(_env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _, _v = _line.partition("=")
                os.environ.setdefault(_k.strip(), _v.strip())

# ── OpenAI availability ──────────────────────────────────────────────────────
try:
    from openai import OpenAI as _OpenAI
    _OPENAI_AVAILABLE = bool(os.environ.get("OPENAI_API_KEY"))
except ImportError:
    _OPENAI_AVAILABLE = False

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "customer_lookup",
            "description": "Look up a customer's profile, tier, recent orders, and support history.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Customer ID (e.g. C-12345)"}
                },
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "kb_search",
            "description": "Search the knowledge base for articles related to a product issue.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query":       {"type": "string", "description": "Issue description to search for"},
                    "product_sku": {"type": "string", "description": "Product SKU to filter by (optional)"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "warranty_check",
            "description": "Check active warranty status for a customer's product.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Customer ID"}
                },
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "order_lookup",
            "description": "Look up order history and return eligibility for a customer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Customer ID"}
                },
                "required": ["customer_id"],
            },
        },
    },
]


def section(title: str):
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def confidence_bar(score: float, width: int = 20) -> str:
    filled = int(score * width)
    return "[" + "█" * filled + "░" * (width - filled) + f"] {score:.0%}"


# ── Graph-backed tool implementations ────────────────────────────────────────

def execute_customer_lookup(customer_id: str, G: nx.DiGraph) -> str:
    """Look up a customer and their recent activity from the graph."""
    if customer_id not in G:
        return json.dumps({"error": f"Customer {customer_id} not found"})

    customer = G.nodes[customer_id]
    props    = customer.get("properties", {})
    result   = {
        "customer_id": customer_id,
        "name":        customer.get("label", "?"),
        "tier":        props.get("tier", "?"),
        "email":       props.get("email", "?"),
        "orders":      [],
        "open_tickets": [],
    }

    for _, dst, attrs in G.out_edges(customer_id, data=True):
        rel = attrs.get("relation", "")
        node = G.nodes[dst]
        if rel == "PLACED" and node.get("type") == "Order":
            order_p = node.get("properties", {})
            order_data = {
                "order_id": dst,
                "date":     order_p.get("order_date", "?"),
                "total":    order_p.get("total_usd", "?"),
                "status":   order_p.get("status", "?"),
                "items":    [],
            }
            # Products in order
            for _, pdst, pattrs in G.out_edges(dst, data=True):
                if pattrs.get("relation") == "CONTAINS":
                    pnode = G.nodes[pdst]
                    order_data["items"].append({
                        "sku":   pdst,
                        "name":  pnode.get("label", "?"),
                        "model": pnode.get("properties", {}).get("model", "?"),
                    })
            result["orders"].append(order_data)

        elif rel == "SUBMITTED" and node.get("type") == "SupportTicket":
            t_props = node.get("properties", {})
            result["open_tickets"].append({
                "ticket_id": dst,
                "issue":     t_props.get("issue", "?"),
                "category":  t_props.get("category", "?"),
                "status":    t_props.get("status", "?"),
            })

    return json.dumps(result, indent=2)


def execute_kb_search(query: str, G: nx.DiGraph, product_sku: str = "") -> str:
    """Search KB articles by keyword match on title, summary, and tags."""
    query_lower = query.lower()
    keywords    = [kw for kw in query_lower.split() if len(kw) > 3]  # skip short stop-words
    results     = []

    for nid, attrs in G.nodes(data=True):
        if attrs.get("type") != "KBArticle":
            continue
        props = attrs.get("properties", {})
        # Build searchable text from title + summary + tags
        tags_str = " ".join(props.get("tags", []))
        search_text = " ".join([
            props.get("title", ""),
            props.get("summary", ""),
            tags_str,
            attrs.get("label", ""),
        ]).lower()
        score = sum(1 for kw in keywords if kw in search_text)
        if score > 0:
            fix_desc = ""
            if props.get("fix_available"):
                fix_desc = f"Update to {props.get('fix_version', 'latest')}"
            results.append({
                "article_id":      nid,
                "title":           props.get("title", attrs.get("label", "?")),
                "relevance":       round(score / max(len(keywords), 1), 2),
                "fix_available":   props.get("fix_available", False),
                "fix_description": fix_desc or props.get("summary", "")[:80],
                "affected_products": props.get("affected_products", []),
            })

    results.sort(key=lambda x: -x["relevance"])
    return json.dumps({"query": query, "results": results[:3]}, indent=2)


def execute_warranty_check(customer_id: str, G: nx.DiGraph) -> str:
    """Check warranties for a customer by traversing OWNED_BY edges."""
    warranties = []
    for nid, attrs in G.nodes(data=True):
        if attrs.get("type") != "Warranty":
            continue
        for _, dst, wattrs in G.out_edges(nid, data=True):
            if wattrs.get("relation") == "OWNED_BY" and dst == customer_id:
                wprops = attrs.get("properties", {})
                # Graph stores: type (not warranty_type), active (not status)
                is_active = wprops.get("active", False)
                warranties.append({
                    "warranty_id":   nid,
                    "serial":         wprops.get("serial", "?"),
                    "type":           wprops.get("type", "?"),
                    "start_date":     wprops.get("start_date", "?"),
                    "end_date":       wprops.get("end_date", "?"),
                    "active":         is_active,
                    "coverage":       wprops.get("coverage", "?"),
                })

    return json.dumps({
        "customer_id": customer_id,
        "warranties":  warranties,
        "active_count": sum(1 for w in warranties if w["active"]),
    }, indent=2)


def execute_order_lookup(customer_id: str, G: nx.DiGraph) -> str:
    """Look up orders and return eligibility."""
    orders = []
    for _, dst, attrs in G.out_edges(customer_id, data=True):
        if attrs.get("relation") != "PLACED":
            continue
        node = G.nodes[dst]
        if node.get("type") != "Order":
            continue
        oprops = node.get("properties", {})
        order = {
            "order_id":       dst,
            "date":           oprops.get("order_date", "?"),
            "total":          oprops.get("total_usd", "?"),
            "return_eligible": oprops.get("return_eligible", False),
            "return_window":  oprops.get("return_window_days", "?"),
        }
        orders.append(order)

    return json.dumps({
        "customer_id": customer_id,
        "orders":      orders,
        "return_eligible_count": sum(1 for o in orders if o["return_eligible"]),
    }, indent=2)


def execute_tool(tool_name: str, args: dict, G: nx.DiGraph) -> str:
    """Dispatch to the correct graph-backed tool implementation."""
    if tool_name == "customer_lookup":
        return execute_customer_lookup(args.get("customer_id", ""), G)
    elif tool_name == "kb_search":
        return execute_kb_search(args.get("query", ""), G, args.get("product_sku", ""))
    elif tool_name == "warranty_check":
        return execute_warranty_check(args.get("customer_id", ""), G)
    elif tool_name == "order_lookup":
        return execute_order_lookup(args.get("customer_id", ""), G)
    return json.dumps({"error": f"Unknown tool: {tool_name}"})


# ── Simulation mode ───────────────────────────────────────────────────────────

def run_simulation(G: nx.DiGraph) -> dict:
    """
    Replay AT-001 from graph data (no API key needed).
    Returns a structured result dict identical in format to live mode.
    """
    trail    = get_audit_trail(G, "AT-001")
    task     = G.nodes.get("AT-001", {})
    props    = task.get("properties", {})
    timeline = build_audit_timeline(G, "AT-001")

    tool_calls = []
    for ev in trail.get("evidence", []):
        ep    = ev.get("properties", {})
        tool  = ep.get("tool_used", "?")
        conf  = ep.get("confidence", 0.0)
        src   = get_domain_source_for_evidence(G, ev["id"])
        src_label = src.get("label", ep.get("source_id", "?")) if src else "?"
        tool_calls.append({
            "tool":       tool,
            "evidence_id": ev["id"],
            "result_summary": f"{ev.get('label','?')} via {src_label} (confidence: {conf:.0%})",
        })

    decisions = []
    for dec in get_decisions_for_task(G, "AT-001"):
        conf = compute_decision_confidence(G, dec["id"])
        dp   = dec.get("properties", {})
        decisions.append({
            "decision_id": dec["id"],
            "action":      dp.get("action", "?"),
            "confidence":  conf,
            "label":       dec.get("label", "?"),
        })

    return {
        "mode":      "simulation",
        "task_id":   "AT-001",
        "customer":  task.get("label", "AT-001"),
        "status":    props.get("status", "?"),
        "duration":  props.get("duration_seconds", "?"),
        "policies":  [p["id"] for p in trail.get("policies", [])],
        "tool_calls": tool_calls,
        "decisions":  decisions,
        "memory_used":   [m["id"] for m in trail.get("memory_used", [])],
        "memory_stored": [m["id"] for m in trail.get("memory_stored", [])],
        "timeline":  timeline,
    }


# ── Live mode ─────────────────────────────────────────────────────────────────

def run_agent_live(G: nx.DiGraph) -> dict:
    """
    Run real GPT-4o-mini agent with graph-backed tools.
    Requires OPENAI_API_KEY in environment.
    """
    if not _OPENAI_AVAILABLE:
        raise EnvironmentError("OPENAI_API_KEY not set and/or openai package not installed.")

    client = _OpenAI(api_key=os.environ["OPENAI_API_KEY"])

    system_prompt = (
        "You are an AI support agent for MacBook e-commerce. "
        "You have access to tools to look up customer data, search KB articles, "
        "check warranties, and look up orders. "
        "Always use tools to gather information before making decisions. "
        "Be concise and helpful. "
        "At the end, summarise: (1) what you found, (2) what you decided, (3) why."
    )

    user_message = (
        "Customer Sanjeev Mohan (ID: C-12345) reports: "
        "\"My MacBook Air 13\" M5 battery has been draining extremely fast "
        "since I updated the OS last week. Is there a fix? "
        "Do I need a replacement? I'm a Gold member.\""
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": user_message},
    ]

    tool_calls_made = []
    max_turns = 8

    for turn in range(max_turns):
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
            temperature=0.2,
        )
        msg = response.choices[0].message

        if msg.tool_calls:
            messages.append(msg)
            for tc in msg.tool_calls:
                tool_name = tc.function.name
                args      = json.loads(tc.function.arguments)
                result    = execute_tool(tool_name, args, G)
                tool_calls_made.append({
                    "tool":   tool_name,
                    "args":   args,
                    "result": json.loads(result),
                })
                messages.append({
                    "role":          "tool",
                    "tool_call_id":  tc.id,
                    "content":       result,
                })
        else:
            # Final answer
            return {
                "mode":       "live",
                "model":      "gpt-4o-mini",
                "tool_calls": tool_calls_made,
                "final_answer": msg.content,
                "turns":      turn + 1,
            }

    return {"mode": "live", "error": "Max turns reached", "tool_calls": tool_calls_made}


# ── Display helpers ───────────────────────────────────────────────────────────

def print_simulation_result(result: dict) -> None:
    section("SIMULATION RESULT — AT-001 Replay")
    task_id  = result["task_id"]
    status   = result["status"]
    duration = result["duration"]
    print(f"\n  Task: {task_id}  |  Status: {status}  |  Duration: {duration}s")

    print(f"\n  Policies applied: {result['policies']}")
    print(f"  Memory recalled:  {result['memory_used']}")

    print(f"\n  Tool calls ({len(result['tool_calls'])}):")
    for i, tc in enumerate(result["tool_calls"], 1):
        print(f"    {i}. {tc['tool']:<28} {tc['result_summary']}")

    print(f"\n  Decisions ({len(result['decisions'])}):")
    for dec in result["decisions"]:
        bar = confidence_bar(dec["confidence"])
        print(f"    [{dec['decision_id']}] {dec['action']}")
        print(f"         confidence: {bar}")

    print(f"\n  Memory stored: {result['memory_stored']}")


def print_live_result(result: dict) -> None:
    if "error" in result:
        print(f"\n  ERROR: {result['error']}")
        return
    section(f"LIVE AGENT RESULT — {result.get('model','?')} ({result.get('turns','?')} turns)")
    print(f"\n  Tool calls ({len(result['tool_calls'])}):")
    for i, tc in enumerate(result["tool_calls"], 1):
        args_str = ", ".join(f"{k}={v}" for k, v in tc["args"].items())
        print(f"    {i}. {tc['tool']}({args_str})")
    print(f"\n  Final answer:")
    for line in (result.get("final_answer") or "").split("\n"):
        print(f"    {line}")


def print_comparison_table() -> None:
    section("AKG vs BLACK BOX — 10 key differences")
    rows = [
        ("Dimension",               "Black Box Agent",            "AKG-Backed Agent"),
        ("─"*28,                    "─"*28,                       "─"*30),
        ("State persistence",       "Lost on restart",            "AgentTask node in graph"),
        ("Memory",                  "Separate cache/DB",          "MemorySlot + ABOUT edge"),
        ("Evidence provenance",     "Model weights only",         "Evidence CITES domain node"),
        ("Decision confidence",     "Self-reported by LLM",       "Bottleneck-computed (F3)"),
        ("Tool routing",            "LLM decides ad hoc",         "PolicyRule + two-pass merge"),
        ("Policy enforcement",      "Prompt text",                "PolicyRule nodes + REQUIRED_BY"),
        ("Audit trail",             "Log file (parse manually)",  "Graph traversal (query natively)"),
        ("Non-firing proof",        "Absence of log line",        "Absence of APPLIED_POLICY edge"),
        ("Cross-task analytics",    "Log aggregation pipeline",   "Graph analytics on node properties"),
        ("Explainability (WHAT/HOW/WHY)","Reconstruct from logs","explain_decision() traversal"),
    ]
    print()
    for label, black_box, akg in rows:
        print(f"  {label:<28} {black_box:<28} {akg}")


def print_six_functions_summary(G: nx.DiGraph) -> None:
    section("ALL 6 RUNTIME FUNCTIONS — contribution in AT-001")
    trail    = get_audit_trail(G, "AT-001")
    task     = G.nodes.get("AT-001", {})
    props    = task.get("properties", {})
    policies = [p["id"] for p in trail.get("policies", [])]
    ev_ids   = [e["id"] for e in trail.get("evidence", [])]
    dec_ids  = [d["id"] for d in trail.get("decisions", [])]
    mem_used = [m["id"] for m in trail.get("memory_used", [])]
    mem_stored = [m["id"] for m in trail.get("memory_stored", [])]

    rows = [
        ("F1", "State Management",     f"PENDING -> IN_PROGRESS -> RESOLVED in {props.get('duration_seconds','?')}s"),
        ("F2", "Memory Structure",     f"Recalled: {mem_used}  |  Stored: {mem_stored}"),
        ("F3", "Evidence Grounding",   f"4 evidence nodes: {ev_ids}  |  Bottleneck: EV-004 (80%)"),
        ("F4", "Tool Routing",         f"Sequence: {props.get('tools_called', [])}"),
        ("F5", "Operational Policy",   f"Fired: {policies}  |  PR-003 correctly NOT fired"),
        ("F6", "Decision Traceability",f"{len(dec_ids)} decisions: {dec_ids}  |  All WHAT/HOW/WHY traceable"),
    ]
    print()
    for fn, name, contribution in rows:
        print(f"  [{fn}] {name:<24} {contribution}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="AKG End-to-End Agent Demo")
    parser.add_argument("--live",  action="store_true",
                        help="Run live GPT-4o-mini agent (requires OPENAI_API_KEY)")
    parser.add_argument("--sim",   action="store_true",
                        help="Run simulation only (default)")
    args = parser.parse_args()

    mode_live = args.live and _OPENAI_AVAILABLE

    print("\n[MODULE 7] END-TO-END AGENT DEMO — ALL 6 RUNTIME FUNCTIONS")
    print("AT-001: Sanjeev Mohan's MacBook battery complaint (Gold tier)")
    print("Resolved in 105s using the Applied Knowledge Graph as runtime brain.")

    G = build_nx_graph(include_operational=True)

    # ── Scenario context ─────────────────────────────────────────────────────
    section("SCENARIO — AT-001 Setup")
    print("""
  Customer : Sanjeev Mohan  (C-12345)  |  Tier: Gold
  Product  : MacBook Air 13\" M5  (SKU: P-MBA13M5)
  Issue    : Battery draining fast after OS update
  Category : Battery
  Ticket   : ST-4421 (OPEN)
  Order    : O-99887 ($1,299 | return eligible)
  Warranty : W-C02XYZ (ACTIVE, ends 2027-03-15)

  Policy routing:
    PR-001 fires  (Battery category + MacBook)
    PR-002 fires  (Gold tier = free return label)
    PR-003 NOT fired (max confidence = 0.80 >= 0.70)

  Tool sequence (two-pass merge):
    customer_lookup > kb_search > warranty_check > order_lookup
    """)

    # ── F4+F5: routing preview ───────────────────────────────────────────────
    section("F4+F5: POLICY EVALUATION & TOOL ROUTING")
    fired = evaluate_policies("Battery", "Gold")
    sequence = get_tool_sequence_for_scenario("Battery", "Gold")
    print(f"\n  Input: category=Battery, tier=Gold")
    print(f"  Fired policies: {[r['id'] for r in fired]}")
    print(f"  Tool sequence:  {' > '.join(sequence)}")

    # ── Run simulation ───────────────────────────────────────────────────────
    section("F3+F4: TOOL EXECUTION (Graph-backed, AT-001)")
    print("\n  Running tools against the graph...\n")
    tool_input_map = {
        "customer_lookup": {"customer_id": "C-12345"},
        "kb_search":       {"query": "battery draining fast after OS update", "product_sku": "P-MBA13M5"},
        "warranty_check":  {"customer_id": "C-12345"},
        "order_lookup":    {"customer_id": "C-12345"},
        # PascalCase aliases (in case policies.json returns those names)
        "CustomerLookup":  {"customer_id": "C-12345"},
        "KBSearch":        {"query": "battery draining fast after OS update", "product_sku": "P-MBA13M5"},
        "WarrantyCheck":   {"customer_id": "C-12345"},
        "OrderLookup":     {"customer_id": "C-12345"},
    }
    for i, tool in enumerate(sequence, 1):
        # Normalise tool name to snake_case for our implementations
        tool_snake = {
            "CustomerLookup": "customer_lookup",
            "KBSearch":       "kb_search",
            "WarrantyCheck":  "warranty_check",
            "OrderLookup":    "order_lookup",
        }.get(tool, tool)
        tool_args = tool_input_map.get(tool, tool_input_map.get(tool_snake, {}))
        result    = json.loads(execute_tool(tool_snake, tool_args, G))
        print(f"  [{i}] {tool_snake}")
        if tool_snake == "customer_lookup":
            print(f"       Name: {result.get('name')}, Tier: {result.get('tier')}")
            print(f"       Orders: {len(result.get('orders',[]))}, Open tickets: {len(result.get('open_tickets',[]))}")
        elif tool_snake == "kb_search":
            hits = result.get("results", [])
            print(f"       Found {len(hits)} article(s)")
            for h in hits:
                fix_str = f"  FIX: {h['fix_description']}" if h.get("fix_available") else ""
                print(f"         [{h['article_id']}] {h['title'][:55]} (relevance: {h['relevance']}){fix_str}")
        elif tool_snake == "warranty_check":
            print(f"       Active warranties: {result.get('active_count')}")
            for w in result.get("warranties", []):
                active_str = "ACTIVE" if w.get("active") else "INACTIVE"
                print(f"         [{w['warranty_id']}] {w['type']} — {active_str} (ends {w['end_date']})")
        elif tool_snake == "order_lookup":
            print(f"       Orders: {len(result.get('orders',[]))}, Return-eligible: {result.get('return_eligible_count')}")
        print()

    # ── Simulation replay ────────────────────────────────────────────────────
    sim = run_simulation(G)
    print_simulation_result(sim)

    # ── Live mode ────────────────────────────────────────────────────────────
    if mode_live:
        section("LIVE AGENT MODE — GPT-4o-mini with graph-backed tools")
        try:
            live = run_agent_live(G)
            print_live_result(live)
        except EnvironmentError as e:
            print(f"\n  {e}")
    elif args.live and not _OPENAI_AVAILABLE:
        section("LIVE MODE UNAVAILABLE")
        print("\n  OPENAI_API_KEY not set or openai package not installed.")
        print("  Add your key to .env:")
        print("    OPENAI_API_KEY=sk-...")
        print("  Then re-run: python scripts/07_agent_demo.py --live")
    else:
        section("LIVE MODE (optional)")
        if _OPENAI_AVAILABLE:
            print("\n  OPENAI_API_KEY detected.")
            print("  Run with --live flag to use real GPT-4o-mini:")
            print("    python scripts/07_agent_demo.py --live")
        else:
            print("\n  To run the live agent, set OPENAI_API_KEY in .env and run:")
            print("    python scripts/07_agent_demo.py --live")

    # ── F6: Decision traceability ────────────────────────────────────────────
    section("F6: DECISION TRACEABILITY — AT-001 decisions")
    decisions = get_decisions_for_task(G, "AT-001")
    for dec in sorted(decisions, key=lambda d: d.get("id", "")):
        did   = dec["id"]
        dp    = dec.get("properties", {})
        conf  = compute_decision_confidence(G, did)
        ev    = get_evidence_for_decision(G, did)
        ev_ids = [e["id"] for e in ev]
        print(f"\n  [{did}] {dec.get('label','?')}")
        print(f"    Action     : {dp.get('action','?')}")
        print(f"    Confidence : {confidence_bar(conf)}")
        print(f"    Grounded by: {', '.join(ev_ids) or 'policy-mandated'}")

    # ── Summary tables ───────────────────────────────────────────────────────
    print_six_functions_summary(G)
    print_comparison_table()

    section("KEY INSIGHT — THE COMPLETE PICTURE")
    print("""
  At the start of AT-001, the AKG contained:
    Domain layer:  customers, products, orders, warranties, tickets, KB articles
    Operational:   empty

  After AT-001 completed:
    Operational:   1 AgentTask + 4 Evidence + 3 Decisions + 2 PolicyRules
                   + 2 MemorySlots recalled + 1 MemorySlot stored
                   + 15 new edges connecting them to the domain layer

  The graph didn't just record the RESULT — it recorded the REASONING.
  Every tool call, every evidence source, every policy, every decision
  is a node or edge in the graph, queryable forever.

  This is what makes a KG an Applied Knowledge Graph:
    Not just "what exists" — but "what the agent did, decided, and why."
    """)

    print(f"\n{DIVIDER}")
    print("  All 7 scripts complete. Run them in order:")
    print("    python scripts/01_descriptive_vs_applied.py")
    print("    python scripts/02_akg_architecture.py")
    print("    python scripts/03_state_and_memory.py")
    print("    python scripts/04_evidence_grounding.py")
    print("    python scripts/05_tool_routing_policy.py")
    print("    python scripts/06_decision_traceability.py")
    print("    python scripts/07_agent_demo.py         (add --live for GPT-4o-mini)")
    print(f"{DIVIDER}\n")


if __name__ == "__main__":
    main()
