"""
m07 — End-to-End Agent Demo
============================
All 6 Runtime Functions — live.

A real AI agent (OpenAI GPT-4o-mini) that:
  F1 — tracks task state (PENDING → IN_PROGRESS → RESOLVED/ESCALATED)
  F2 — recalls structured memory slots before the run; stores outcome after
  F3 — builds Evidence nodes with confidence scores from each tool result
  F4 — reads PolicyRule nodes to select the tool sequence
  F5 — evaluates operational policies; proves non-escalation of PR-003
  F6 — writes Decision nodes with GROUNDED_BY + REQUIRED_BY edges

Two modes:
  Simulation — replays AT-001 from the existing graph (no API key needed)
  Live       — runs a real agent via OpenAI API (requires OPENAI_API_KEY in .env)

Run command:  streamlit run 02-applied-knowledge-graph/app.py
Set API key:  echo OPENAI_API_KEY=sk-... > .env  (repo root)
"""

import json
import os
import time
import copy
import textwrap
from datetime import datetime

import networkx as nx
import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go

from shared.styles import css, MODULE_INFO, OPERATIONAL_NODE_COLORS, NODE_COLORS
from shared.graph_utils import (
    build_nx_graph, build_pyvis,
    get_audit_trail, get_decisions_for_task,
    get_evidence_for_decision, get_domain_source_for_evidence,
    load_policies, filter_graph,
)
from shared.akg_utils import (
    evaluate_policies, get_tool_sequence_for_scenario,
    compute_decision_confidence, build_audit_timeline,
    confidence_color, confidence_bar_html,
)

_INFO = MODULE_INFO[7]

# ── OpenAI availability check ─────────────────────────────────────────────────
try:
    from openai import OpenAI as _OpenAI
    _OPENAI_AVAILABLE = True
except ImportError:
    _OPENAI_AVAILABLE = False

def _get_api_key() -> str | None:
    """Check for OPENAI_API_KEY in env or .env file."""
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        # Try .env in repo root
        env_path = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    if line.startswith("OPENAI_API_KEY="):
                        key = line.split("=", 1)[1].strip().strip('"').strip("'")
                        break
    return key or None


# ── Preset scenarios ──────────────────────────────────────────────────────────
SCENARIOS = {
    "battery_gold": {
        "label":       "🔋 Battery + Gold (AT-001 — compare with simulation)",
        "customer_id": "C-12345",
        "customer_name": "Sanjeev Mohan",
        "tier":        "Gold",
        "category":    "Battery",
        "ticket_text": (
            "My MacBook Air 13\" M5 battery is draining really fast since "
            "I updated macOS last week. It used to last 18 hours but now "
            "it barely makes 5. I bought it just a few days ago."
        ),
    },
    "hardware_silver": {
        "label":       "🔧 Hardware Damage + Silver (Alice Chen)",
        "customer_id": "C-11111",
        "customer_name": "Alice Chen",
        "tier":        "Silver",
        "category":    "Hardware Damage",
        "ticket_text": (
            "I accidentally dropped my MacBook Air 15\" M4 and now the "
            "screen has a crack. It still works but the display is damaged. "
            "What are my options for repair?"
        ),
    },
    "billing_standard": {
        "label":       "💳 Billing + Standard (Bob Smith)",
        "customer_id": "C-22222",
        "customer_name": "Bob Smith",
        "tier":        "Standard",
        "category":    "Billing",
        "ticket_text": (
            "I was charged for an order that I returned over a month ago. "
            "I still haven't received my refund. Order #88500."
        ),
    },
}


# ── Tool schemas (OpenAI function-calling format) ─────────────────────────────
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "customer_lookup",
            "description": (
                "Retrieve customer profile (tier, LTV, member since), "
                "recent orders with return eligibility, open support tickets, "
                "and recent web activity for the given customer."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID from the knowledge graph (e.g. C-12345)",
                    }
                },
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "kb_search",
            "description": (
                "Search the knowledge base for articles matching a product model "
                "and symptom description. Returns matching articles with severity, "
                "affected versions, and fix availability."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query combining product model and symptom keywords",
                    },
                    "product_sku": {
                        "type": "string",
                        "description": "Optional product SKU to narrow results",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "warranty_check",
            "description": (
                "Look up active warranty coverage for a customer. Returns warranty type "
                "(AppleCare+ or Standard), expiry date, coverage scope, and whether "
                "the reported issue type is covered."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID",
                    }
                },
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "order_lookup",
            "description": (
                "Retrieve order details including product, date, total, "
                "return window status, and payment method."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID",
                    }
                },
                "required": ["customer_id"],
            },
        },
    },
]

_TOOL_SCHEMAS_BY_NAME = {t["function"]["name"]: t for t in TOOL_SCHEMAS}


# ── Tool implementations (graph-backed) ──────────────────────────────────────

def _execute_customer_lookup(customer_id: str, G: nx.DiGraph) -> str:
    if customer_id not in G:
        return json.dumps({"error": f"Customer {customer_id} not found in graph"})
    props = G.nodes[customer_id].get("properties", {})

    orders = []
    for _, dst, attrs in G.out_edges(customer_id, data=True):
        if attrs.get("relation") == "PLACED" and G.nodes[dst].get("type") == "Order":
            op = G.nodes[dst].get("properties", {})
            product_label = ""
            for _, pdst, pa in G.out_edges(dst, data=True):
                if pa.get("relation") == "CONTAINS":
                    product_label = G.nodes[pdst].get("label", pdst)
            orders.append({
                "order_id": dst,
                "date": op.get("date"),
                "product": product_label,
                "total_usd": op.get("total_usd"),
                "status": op.get("status"),
                "return_eligible_until": op.get("return_eligible_until"),
            })

    tickets = []
    for _, dst, attrs in G.out_edges(customer_id, data=True):
        if attrs.get("relation") == "SUBMITTED" and G.nodes[dst].get("type") == "SupportTicket":
            tp = G.nodes[dst].get("properties", {})
            tickets.append({
                "ticket_id": dst,
                "category": tp.get("category"),
                "status": tp.get("status"),
                "description": tp.get("description"),
                "created": tp.get("created"),
            })

    web = []
    for _, dst, attrs in G.out_edges(customer_id, data=True):
        if attrs.get("relation") == "PERFORMED" and G.nodes[dst].get("type") == "WebActivity":
            wp = G.nodes[dst].get("properties", {})
            web.append({
                "type": wp.get("type"),
                "query_or_url": wp.get("query", wp.get("url", "")),
                "timestamp": wp.get("timestamp"),
            })

    return json.dumps({
        "customer_id": customer_id,
        "name": props.get("name"),
        "tier": props.get("tier"),
        "member_since": props.get("member_since"),
        "lifetime_value_usd": props.get("total_lifetime_value"),
        "recent_orders": sorted(orders, key=lambda o: o.get("date",""), reverse=True)[:3],
        "open_tickets": [t for t in tickets if t["status"] == "OPEN"],
        "recent_web_activity": web[-3:],
    }, indent=2)


def _execute_kb_search(query: str, G: nx.DiGraph, product_sku: str = "") -> str:
    articles = []
    for nid, attrs in G.nodes(data=True):
        if attrs.get("type") == "KBArticle":
            ap = attrs.get("properties", {})
            text = (
                ap.get("title", "").lower() + " " +
                ap.get("summary", "").lower() + " " +
                " ".join(ap.get("tags", []))
            )
            score = sum(1 for kw in query.lower().split() if kw in text)
            sku_match = (not product_sku) or product_sku in ap.get("affected_products", [])
            if score > 0 and sku_match:
                articles.append({
                    "article_id": nid,
                    "title": ap.get("title"),
                    "severity": ap.get("severity"),
                    "summary": ap.get("summary"),
                    "fix_available": ap.get("fix_available"),
                    "fix_version": ap.get("fix_version", "N/A"),
                    "fix_released": ap.get("fix_released", "N/A"),
                    "affected_products": ap.get("affected_products", []),
                    "relevance_score": round(min(score / 5, 1.0), 2),
                })

    articles.sort(key=lambda a: a["relevance_score"], reverse=True)
    return json.dumps({
        "query": query,
        "results_found": len(articles),
        "articles": articles[:3],
    }, indent=2)


def _execute_warranty_check(customer_id: str, G: nx.DiGraph) -> str:
    warranties = []
    for nid, attrs in G.nodes(data=True):
        if attrs.get("type") == "Warranty":
            # Check OWNED_BY → customer
            for _, dst, edge_attrs in G.out_edges(nid, data=True):
                if edge_attrs.get("relation") == "OWNED_BY" and dst == customer_id:
                    wp = attrs.get("properties", {})
                    warranties.append({
                        "warranty_id": nid,
                        "type": wp.get("type"),
                        "active": wp.get("active"),
                        "start_date": wp.get("start_date"),
                        "end_date": wp.get("end_date"),
                        "coverage": wp.get("coverage"),
                        "serial": wp.get("serial"),
                    })
    if not warranties:
        return json.dumps({"customer_id": customer_id, "warranties": [],
                           "note": "No active warranty found"})
    return json.dumps({"customer_id": customer_id, "warranties": warranties}, indent=2)


def _execute_order_lookup(customer_id: str, G: nx.DiGraph) -> str:
    return _execute_customer_lookup(customer_id, G)  # includes orders already


def execute_tool(tool_name: str, args: dict, G: nx.DiGraph) -> str:
    """Dispatch a tool call to the appropriate graph-backed function."""
    t = tool_name.lower().replace("-", "_")
    if t == "customer_lookup":
        return _execute_customer_lookup(args.get("customer_id", ""), G)
    elif t == "kb_search":
        return _execute_kb_search(args.get("query", ""), G, args.get("product_sku", ""))
    elif t == "warranty_check":
        return _execute_warranty_check(args.get("customer_id", ""), G)
    elif t == "order_lookup":
        return _execute_order_lookup(args.get("customer_id", ""), G)
    return json.dumps({"error": f"Unknown tool: {tool_name}"})


# ── System prompt ─────────────────────────────────────────────────────────────

def _build_system_prompt(scenario: dict, fired_policies: list, tool_sequence: list) -> str:
    policy_text = "\n".join(
        f"  - {r['id']}: {r['name']} (condition: {json.dumps(r.get('condition',{}), separators=(',',':'))})"
        for r in fired_policies
    )
    return textwrap.dedent(f"""
        You are an AI support agent for an Apple MacBook e-commerce store.
        You have access to tools: customer_lookup, kb_search, warranty_check, order_lookup.

        ROUTING POLICY (from Applied Knowledge Graph):
        The following policies fired for this ticket:
        {policy_text}
        Recommended tool sequence: {tool_sequence}

        INSTRUCTIONS:
        1. Call the tools in the recommended sequence to gather evidence.
        2. Base ALL recommendations strictly on tool results — never assume or hallucinate.
        3. Structure your final response with:
           - Primary recommendation (with confidence if possible)
           - Warranty/coverage information (if Gold tier or relevant)
           - Return eligibility (if within window)
           - Next steps for the customer

        CUSTOMER CONTEXT:
        Name: {scenario['customer_name']} | ID: {scenario['customer_id']} | Tier: {scenario['tier']}
    """).strip()


# ── Live agent runner ─────────────────────────────────────────────────────────

def run_agent_live(scenario: dict, G: nx.DiGraph, status_container) -> dict:
    """Run real OpenAI function-calling agent. Returns result dict."""
    api_key = _get_api_key()
    if not api_key or not _OPENAI_AVAILABLE:
        return {"error": "OpenAI API key not available or openai package not installed"}

    client = _OpenAI(api_key=api_key)

    # Step 1 — routing
    fired  = evaluate_policies(scenario["category"], scenario["tier"])
    seq    = get_tool_sequence_for_scenario(scenario["category"], scenario["tier"])
    status_container.write(
        f"🔀 **Routing:** {len(fired)} policies fired → sequence: `{seq}`"
    )

    # Build tool list for this scenario (only tools in the sequence)
    schema_map = {"CustomerLookup": "customer_lookup", "KBSearch": "kb_search",
                  "WarrantyCheck": "warranty_check", "OrderLookup": "order_lookup",
                  "RepairQuote": "warranty_check",  # fallback
                  "PaymentHistory": "order_lookup"}
    tools_for_run = [
        _TOOL_SCHEMAS_BY_NAME[schema_map.get(t, t.lower())]
        for t in seq
        if schema_map.get(t, t.lower()) in _TOOL_SCHEMAS_BY_NAME
    ]
    if not tools_for_run:
        tools_for_run = TOOL_SCHEMAS[:3]

    system_prompt = _build_system_prompt(scenario, fired, seq)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": scenario["ticket_text"]},
    ]

    tool_calls_log = []
    start_time     = time.time()
    max_turns      = 6

    # Step 2 — agent loop
    for turn in range(max_turns):
        status_container.write(f"🤖 **Turn {turn+1}:** calling gpt-4o-mini...")
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=tools_for_run,
                tool_choice="auto",
                max_tokens=1024,
            )
        except Exception as e:
            return {"error": f"OpenAI API error: {e}"}

        msg = response.choices[0].message

        if response.choices[0].finish_reason == "tool_calls" and msg.tool_calls:
            messages.append({"role": "assistant", "content": msg.content or "",
                             "tool_calls": [
                                 {"id": tc.id, "type": "function",
                                  "function": {"name": tc.function.name,
                                               "arguments": tc.function.arguments}}
                                 for tc in msg.tool_calls
                             ]})
            for tc in msg.tool_calls:
                t_name = tc.function.name
                t_start = time.time()
                try:
                    t_args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    t_args = {}
                result = execute_tool(t_name, t_args, G)
                latency = int((time.time() - t_start) * 1000)
                tool_calls_log.append({
                    "tool": t_name, "args": t_args,
                    "result_raw": result, "latency_ms": latency,
                })
                status_container.write(
                    f"  🔧 `{t_name}({json.dumps(t_args, separators=(',',':'))})` → {latency}ms"
                )
                messages.append({
                    "role": "tool", "tool_call_id": tc.id,
                    "content": result,
                })
        else:
            # Final response
            final_text = msg.content or ""
            duration   = time.time() - start_time
            status_container.write(f"✅ **Completed** in {duration:.1f}s")
            return {
                "mode":             "live",
                "model":            "gpt-4o-mini",
                "scenario":         scenario,
                "policies_fired":   [r["id"] for r in fired],
                "tool_sequence":    seq,
                "tool_calls":       tool_calls_log,
                "final_response":   final_text,
                "duration_seconds": round(duration, 1),
                "turn_count":       turn + 1,
            }

    return {"error": "Agent did not produce a final response within max turns"}


# ── Simulation runner ─────────────────────────────────────────────────────────

def run_simulation(G: nx.DiGraph) -> dict:
    """Build simulation result from existing AT-001 graph data."""
    trail = get_audit_trail(G, "AT-001")
    task_props = trail["task"].get("properties", {})

    # Tool calls derived from evidence retrieval order
    ev_by_tool = {}
    for ev in trail["evidence"]:
        tool = ev.get("properties", {}).get("tool_used", "unknown")
        ev_by_tool.setdefault(tool, []).append(ev)

    tool_calls = []
    policies = load_policies()
    registry = policies.get("tool_registry", {})

    for tool_name in task_props.get("tools_called", []):
        ev_list = ev_by_tool.get(tool_name, [])
        fn_name = {"CustomerLookup": "customer_lookup", "KBSearch": "kb_search",
                   "WarrantyCheck": "warranty_check"}.get(tool_name, tool_name.lower())
        result = execute_tool(fn_name, {"customer_id": "C-12345",
                                        "query": "MacBook Air M5 battery drain after update"}, G)
        tool_calls.append({
            "tool":       tool_name,
            "args":       {"customer_id": "C-12345"},
            "result_raw": result,
            "latency_ms": registry.get(tool_name, {}).get("latency_ms", 0),
            "evidence_built": [ev["id"] for ev in ev_list],
        })

    # Decisions
    decisions = []
    for dec in trail["decisions"]:
        dec_props = dec.get("properties", {})
        ev_ids = [ev["id"] for ev in dec.get("grounded_by", [])]
        eff_conf = compute_decision_confidence(G, dec["id"])
        decisions.append({
            "id": dec["id"],
            "action": dec_props.get("action"),
            "value": dec_props.get("value"),
            "stored_confidence": dec_props.get("confidence"),
            "effective_confidence": eff_conf,
            "grounded_by": ev_ids,
            "reasoning": dec_props.get("reasoning", ""),
        })

    return {
        "mode":             "simulation",
        "model":            "gpt-4o-mini (simulated — AT-001 replay)",
        "scenario":         SCENARIOS["battery_gold"],
        "policies_fired":   [p["id"] for p in trail["policies"]],
        "tool_sequence":    task_props.get("tools_called", []),
        "tool_calls":       tool_calls,
        "evidence":         trail["evidence"],
        "decisions":        decisions,
        "memory_used":      trail["memory_used"],
        "memory_stored":    trail["memory_stored"],
        "final_response": (
            "**Recommended action: Update macOS to 15.3.2**\n\n"
            "I've identified a known software bug (KB-2026-0412) that causes battery drain "
            "on MacBook Air M5 models running macOS 15.3.1. The fix was released in macOS "
            "15.3.2 on 2026-05-20.\n\n"
            "**Warranty:** Your AppleCare+ coverage (W-C02XYZ) remains active until "
            "2029-05-17, covering battery service if the software update does not resolve "
            "the issue.\n\n"
            "**Return window:** Your recent order (#99887) is within the 14-day return "
            "window until 2026-05-31, should you prefer a return or exchange.\n\n"
            "**Next steps:**\n"
            "1. Update macOS: Apple menu → System Settings → General → Software Update\n"
            "2. If drain persists after update, contact Apple with AppleCare+ case\n"
            "3. Return/exchange available until 2026-05-31"
        ),
        "duration_seconds": task_props.get("duration_seconds", 105),
        "turn_count":       3,
    }


# ── Before/After graph helpers ────────────────────────────────────────────────

def _build_before_graph(G: nx.DiGraph) -> str:
    """Domain-only graph (before agent run)."""
    sub = filter_graph(G, show_layers=["domain"])
    return build_pyvis(sub, height="380px", highlight_nodes=[], dim_nodes=[],
                       dark=False, show_teaching_notes=False)


def _build_after_graph(G: nx.DiGraph) -> str:
    """Full graph including operational layer (after agent run)."""
    return build_pyvis(G, height="380px", highlight_nodes=["AT-001"],
                       dim_nodes=[], dark=False, show_teaching_notes=False)


# ── Rendering helpers ─────────────────────────────────────────────────────────

def _tool_result_card(tc: dict, index: int) -> None:
    tool     = tc.get("tool", "?")
    args     = tc.get("args", {})
    latency  = tc.get("latency_ms", 0)
    ev_built = tc.get("evidence_built", [])
    color    = OPERATIONAL_NODE_COLORS["Evidence"]

    with st.expander(
        f"#{index+1} `{tool}({', '.join(f'{k}={v!r}' for k,v in args.items())})` — {latency}ms",
        expanded=(index == 0),
    ):
        try:
            parsed = json.loads(tc.get("result_raw", "{}"))
            st.json(parsed)
        except Exception:
            st.text(tc.get("result_raw", ""))

        if ev_built:
            st.markdown(
                f'<div style="margin-top:6px;padding:4px 8px;background:{color}22;'
                f'border-left:3px solid {color};border-radius:0 4px 4px 0;font-size:12px">'
                f'📊 Evidence nodes built: <b>{", ".join(ev_built)}</b></div>',
                unsafe_allow_html=True,
            )


def _decision_result_card(dec: dict) -> None:
    eff   = dec.get("effective_confidence", dec.get("stored_confidence", 0.0))
    color = confidence_color(eff)
    diff  = ""
    sc    = dec.get("stored_confidence", eff)
    if abs(eff - sc) > 0.001:
        diff = f" _(stored: {int(sc*100)}% → effective: {int(eff*100)}%)_"

    st.markdown(
        f'<div style="border-left:4px solid {color};padding:8px 12px;'
        f'margin:6px 0;background:#FAFAFA;border-radius:0 6px 6px 0">'
        f'<b>{dec.get("id","")}</b>: `{dec.get("action","?")}` — '
        f'<span style="color:{color};font-weight:bold">{int(eff*100)}% confidence</span>{diff}<br>'
        f'<span style="font-size:12px;color:#555">{dec.get("value","")}</span><br>'
        f'<span style="font-size:11px;color:#888">Grounded by: '
        f'{", ".join(dec.get("grounded_by",[]) or ["policy-driven"])}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _function_activation_badge(fn_num: int, active: bool) -> str:
    from shared.styles import RUNTIME_FUNCTIONS
    fn = RUNTIME_FUNCTIONS[fn_num]
    opacity = "1.0" if active else "0.25"
    return (
        f'<span style="background:{fn["color"]};color:white;padding:3px 9px;'
        f'border-radius:10px;font-size:11px;margin:2px;opacity:{opacity};'
        f'display:inline-block">{fn["emoji"]} F{fn_num}: {fn["name"]}</span>'
    )


# ── Main render ───────────────────────────────────────────────────────────────

def render():
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{_INFO["color"]}">'
        f'{_INFO["emoji"]} Module 7 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    G = build_nx_graph(include_operational=True)

    # Initialise session state
    if "m07_result" not in st.session_state:
        st.session_state.m07_result = run_simulation(G)
    if "m07_scenario_key" not in st.session_state:
        st.session_state.m07_scenario_key = "battery_gold"

    tab_demo, tab_tools, tab_graph, tab_code, tab_compare = st.tabs([
        "🤖 Agent Demo",
        "🔧 Tool Call Log",
        "📊 Before → After Graph",
        "🐍 Code",
        "🔁 AKG vs Black Box",
    ])

    # ── Tab 1: Agent Demo ─────────────────────────────────────────────────────
    with tab_demo:
        st.markdown("### End-to-End Agent Demo")

        api_key = _get_api_key()
        live_available = _OPENAI_AVAILABLE and bool(api_key)

        if live_available:
            st.success("✅ **Live mode available** — OpenAI API key detected.")
        else:
            st.info(
                "**Simulation mode** — showing AT-001 replay using graph data. "
                "Add `OPENAI_API_KEY=sk-...` to a `.env` file in the repo root "
                "to enable live agent mode."
            )

        # Scenario selector
        col_sc, col_mode = st.columns([3, 2])
        with col_sc:
            sc_key = st.selectbox(
                "Scenario:",
                list(SCENARIOS.keys()),
                format_func=lambda k: SCENARIOS[k]["label"],
                index=list(SCENARIOS.keys()).index(
                    st.session_state.get("m07_scenario_key", "battery_gold")
                ),
                key="m07_scenario_sel",
            )
            st.session_state.m07_scenario_key = sc_key
            sc = SCENARIOS[sc_key]

        with col_mode:
            mode = st.radio(
                "Mode:",
                ["Simulation (no API key)", "Live (OpenAI)"] if live_available
                else ["Simulation (no API key)"],
                index=0,
                key="m07_mode_radio",
            )

        # Ticket preview
        st.markdown(
            f'<div style="border:1px solid #ddd;border-left:4px solid #8E44AD;'
            f'padding:10px 14px;border-radius:0 6px 6px 0;background:#F9F9F9;margin:8px 0">'
            f'<b>Customer:</b> {sc["customer_name"]} ({sc["tier"]}) · '
            f'<b>Category:</b> {sc["category"]}<br>'
            f'<i style="font-size:13px">{sc["ticket_text"]}</i>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Policy pre-check
        fired_preview = evaluate_policies(sc["category"], sc["tier"])
        seq_preview   = get_tool_sequence_for_scenario(sc["category"], sc["tier"])
        st.markdown(
            f'🔀 **Routing preview:** '
            f'`{", ".join(r["id"] for r in fired_preview)}` fire → '
            f'sequence `{seq_preview}`'
        )

        run_btn = st.button(
            "▶ Run Simulation" if "Simulation" in mode else "▶ Run Live Agent",
            type="primary",
            key="m07_run_btn",
        )

        if run_btn:
            if "Live" in mode and live_available:
                with st.status("Running live agent...", expanded=True) as status:
                    result = run_agent_live(sc, G, status)
                    if "error" in result:
                        status.update(label=f"❌ Error: {result['error']}", state="error")
                        st.error(result["error"])
                    else:
                        status.update(label="✅ Agent completed!", state="complete")
                        st.session_state.m07_result = result
            else:
                with st.spinner("Replaying AT-001 simulation..."):
                    time.sleep(0.4)
                    st.session_state.m07_result = run_simulation(G)
                st.success("✅ Simulation complete — AT-001 replayed.")

        # Results
        result = st.session_state.m07_result
        if result and "error" not in result:
            st.markdown("---")

            # Function activation badges
            fn_active = {
                1: True,                              # F1: always — task state
                2: bool(result.get("memory_used") or result.get("memory_stored")),
                3: bool(result.get("tool_calls")),    # F3: evidence built from tools
                4: bool(result.get("policies_fired")), # F4: routing
                5: bool(result.get("policies_fired")), # F5: policy
                6: bool(result.get("decisions")),      # F6: traceability
            }
            st.markdown("**Runtime functions activated:**")
            badge_html = " ".join(
                _function_activation_badge(n, active)
                for n, active in fn_active.items()
            )
            st.markdown(badge_html, unsafe_allow_html=True)

            st.markdown("---")
            col_stats, col_response = st.columns([1, 2])

            with col_stats:
                st.markdown("#### Run Statistics")
                st.metric("Mode", result.get("mode", "?").upper())
                st.metric("Model", result.get("model", "?"))
                st.metric("Duration", f'{result.get("duration_seconds","?")}s')
                st.metric("Tool calls", len(result.get("tool_calls", [])))
                st.metric("Decisions made", len(result.get("decisions", [])))
                pols = result.get("policies_fired", [])
                st.metric("Policies fired", len(pols))
                if pols:
                    for p in pols:
                        st.markdown(
                            f'<span style="background:#8E44AD;color:white;padding:2px 8px;'
                            f'border-radius:8px;font-size:11px;margin:2px">{p}</span>',
                            unsafe_allow_html=True,
                        )

            with col_response:
                st.markdown("#### Agent Response")
                st.markdown(result.get("final_response", "_(no response)_"))

            # Decisions
            decs = result.get("decisions", [])
            if decs:
                st.markdown("---")
                st.markdown("#### Decisions (with confidence)")
                for dec in decs:
                    _decision_result_card(dec)

    # ── Tab 2: Tool Call Log ──────────────────────────────────────────────────
    with tab_tools:
        st.markdown("### Tool Call Log")
        result = st.session_state.get("m07_result", {})

        if not result or "error" in result:
            st.info("Run the agent demo first to populate the tool call log.")
        else:
            tool_calls = result.get("tool_calls", [])
            policies   = load_policies()
            registry   = policies.get("tool_registry", {})

            total_lat = sum(tc.get("latency_ms", 0) for tc in tool_calls)
            st.markdown(
                f"{len(tool_calls)} tool calls · total network time: **{total_lat}ms** · "
                f"sequence: `{result.get('tool_sequence', [])}`"
            )

            for i, tc in enumerate(tool_calls):
                _tool_result_card(tc, i)

            # Evidence built
            ev_all = result.get("evidence", [])
            if ev_all:
                st.markdown("---")
                st.markdown("#### Evidence Nodes Built")
                st.markdown(
                    "Each tool call grounded one or more Evidence nodes. "
                    "These are the F3 (Evidence Grounding) outputs."
                )
                for ev in ev_all:
                    ev_props = ev.get("properties", {})
                    conf = ev_props.get("confidence", 0.0)
                    color = confidence_color(conf)
                    src = get_domain_source_for_evidence(G, ev["id"])
                    src_label = src.get("label", "?") if src else "?"
                    st.markdown(
                        f'<div style="border-left:4px solid {color};padding:6px 10px;'
                        f'margin:4px 0;background:#FAFAFA;border-radius:0 5px 5px 0">'
                        f'<b>{ev["id"]}</b>: {ev.get("label","")} '
                        f'<span style="background:{color};color:white;padding:1px 6px;'
                        f'border-radius:6px;font-size:11px">{int(conf*100)}%</span>'
                        f'<span style="font-size:11px;color:#666"> → CITES {src_label}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

    # ── Tab 3: Before / After Graph ───────────────────────────────────────────
    with tab_graph:
        st.markdown("### Before → After: The Graph Grows")
        st.markdown(
            "The agent run adds an **operational layer** of nodes on top of the domain graph. "
            "Every decision, evidence node, policy match, and memory slot is a queryable graph node."
        )

        bcol, acol = st.columns(2)
        with bcol:
            st.markdown("#### Before agent run")
            st.caption("Domain graph only — facts about the world")
            html_before = _build_before_graph(G)
            components.html(html_before, height=420, scrolling=False)

            # Stats
            domain_sub = filter_graph(G, show_layers=["domain"])
            st.markdown(
                f'<div style="text-align:center;padding:6px;background:#EBF5FB;'
                f'border-radius:6px;font-size:13px">'
                f'{domain_sub.number_of_nodes()} nodes · {domain_sub.number_of_edges()} edges · '
                f'domain layer only</div>',
                unsafe_allow_html=True,
            )

        with acol:
            st.markdown("#### After agent run")
            st.caption("+ operational layer: AgentTask, Evidence, Decision, PolicyRule, MemorySlot")
            html_after = _build_after_graph(G)
            components.html(html_after, height=420, scrolling=False)

            # Stats
            st.markdown(
                f'<div style="text-align:center;padding:6px;background:#FEF9E7;'
                f'border-radius:6px;font-size:13px">'
                f'{G.number_of_nodes()} nodes · {G.number_of_edges()} edges · '
                f'domain + operational layers</div>',
                unsafe_allow_html=True,
            )

        # Node delta
        op_nodes = [
            (nid, attrs) for nid, attrs in G.nodes(data=True)
            if attrs.get("_layer") == "operational"
        ]
        st.markdown("---")
        st.markdown(f"#### New operational nodes added ({len(op_nodes)} total)")
        cols = st.columns(5)
        type_counts: dict[str, list] = {}
        for nid, attrs in op_nodes:
            t = attrs.get("type", "?")
            type_counts.setdefault(t, []).append(nid)
        for col, (ntype, nids) in zip(cols, type_counts.items()):
            with col:
                color = OPERATIONAL_NODE_COLORS.get(ntype, "#888")
                st.markdown(
                    f'<div style="background:{color};color:white;padding:8px;'
                    f'border-radius:6px;text-align:center">'
                    f'<b style="font-size:16px">{len(nids)}</b><br>'
                    f'<span style="font-size:11px">{ntype}</span><br>'
                    f'<span style="font-size:10px;opacity:0.8">{", ".join(nids)}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        # Cross-layer edges
        cross_edges = [
            (src, dst, attrs) for src, dst, attrs in G.edges(data=True)
            if attrs.get("_layer") == "cross"
        ]
        st.markdown(f"**{len(cross_edges)} cross-layer edges** bridge operational → domain nodes:")
        for src, dst, attrs in cross_edges[:10]:
            src_type = G.nodes[src].get("type", "?")
            dst_type = G.nodes[dst].get("type", "?")
            sc = NODE_COLORS.get(src_type, "#888")
            dc = NODE_COLORS.get(dst_type, "#888")
            st.markdown(
                f'<span style="background:{sc};color:white;padding:1px 6px;'
                f'border-radius:4px;font-size:11px">{src}</span>'
                f' <span style="font-size:11px;color:#888">──{attrs.get("relation","?")}──►</span> '
                f'<span style="background:{dc};color:white;padding:1px 6px;'
                f'border-radius:4px;font-size:11px">{dst}</span>',
                unsafe_allow_html=True,
            )
        if len(cross_edges) > 10:
            st.caption(f"... and {len(cross_edges)-10} more")

    # ── Tab 4: Code ───────────────────────────────────────────────────────────
    with tab_code:
        st.markdown("### Code: Building an AKG-Powered Agent")

        st.markdown("#### 1. The agent architecture")
        st.code(
            '''\
# AKG-Powered Agent — the complete pattern
#
# What makes this different from a plain LLM agent:
#   a) Tool sequence comes from the graph (PolicyRule nodes), not hardcoded
#   b) Tool results are stored as Evidence nodes with confidence scores
#   c) Decisions are graph nodes with GROUNDED_BY + REQUIRED_BY edges
#   d) Task state is queryable (F1), memory is structured (F2)

def run_akg_agent(ticket_text: str, customer_id: str,
                  category: str, tier: str, G: nx.DiGraph) -> dict:
    # Step 1 — F4: Query graph for routing policy
    fired     = evaluate_policies(category, tier)
    seq       = get_tool_sequence_for_scenario(category, tier)

    # Step 2 — F1: Create task node
    task_id   = create_agent_task(G, customer_id=customer_id,
                                  ticket_id=f"T-{...}")
    update_task_status(G, task_id, "IN_PROGRESS")

    # Step 3 — F2: Recall relevant memory
    memories  = recall_memory(G, customer_id, today=date.today())

    # Step 4 — Build system prompt from graph context
    system_prompt = build_system_prompt(fired, seq, customer_id, memories)

    # Step 5 — Run OpenAI function-calling loop
    messages  = [{"role": "system", "content": system_prompt},
                 {"role": "user",   "content": ticket_text}]
    tool_results = {}

    for turn in range(MAX_TURNS):
        response  = client.chat.completions.create(
            model="gpt-4o-mini", messages=messages,
            tools=build_tool_schemas(seq),
        )
        if response.choices[0].finish_reason == "tool_calls":
            for tc in response.choices[0].message.tool_calls:
                result = execute_tool(tc.function.name,
                                      json.loads(tc.function.arguments), G)
                tool_results[tc.function.name] = result
                # F3: Build Evidence node
                ev_id = store_evidence(G, task_id, tool_name=tc.function.name,
                                       result=result, confidence=score(result))
                messages.append(tool_result_message(tc.id, result))
        else:
            final = response.choices[0].message.content
            break

    # Step 6 — F6: Write Decision nodes from final response
    for action, conf in parse_decisions(final, tool_results):
        store_decision(G, task_id, action=action, confidence=conf,
                       evidence_ids=relevant_evidence_ids(tool_results))

    # Step 7 — F2: Store interaction memory
    store_memory(G, task_id, customer_id=customer_id, content=summarise(final))

    # Step 8 — F1: Mark task resolved (or escalate if conf < 0.70)
    max_conf = max(compute_decision_confidence(G, d) for d in decisions(G, task_id))
    if max_conf < 0.70:
        update_task_status(G, task_id, "ESCALATED")   # F5: PR-003
    else:
        update_task_status(G, task_id, "RESOLVED")

    return get_audit_trail(G, task_id)   # F6: full audit
''',
            language="python",
        )

        st.markdown("#### 2. Tool schema → function-calling definition")
        st.code(
            '''\
# Tools are registered in policies.json alongside policy rules.
# The agent selects which tools to offer based on the fired policies.

def build_tool_schemas(tool_sequence: list[str]) -> list[dict]:
    """Return OpenAI tool schemas for only the tools in the routing sequence."""
    schema_map = {
        "CustomerLookup": customer_lookup_schema,
        "KBSearch":       kb_search_schema,
        "WarrantyCheck":  warranty_check_schema,
        "OrderLookup":    order_lookup_schema,
    }
    return [schema_map[t] for t in tool_sequence if t in schema_map]

# For Battery + Gold (PR-001 + PR-002):
# → tool_sequence = [CustomerLookup, KBSearch, WarrantyCheck]
# → 3 tools offered to the model — not all 6 in the registry
# This keeps the context focused and reduces hallucination risk.
''',
            language="python",
        )

        st.markdown("#### 3. Writing Evidence nodes from tool results")
        st.code(
            '''\
def store_evidence(G: nx.DiGraph, task_id: str, tool_name: str,
                   result: str, confidence: float,
                   source_id: str | None = None) -> str:
    """
    Create an Evidence node in the graph from a tool call result.
    This is what turns a raw API response into a traceable F3 node.
    """
    ev_id = f"EV-{uuid4().hex[:6].upper()}"
    G.add_node(ev_id,
        type="Evidence",
        label=f"Evidence: {tool_name} result",
        _layer="operational",
        properties={
            "evidence_id": ev_id,
            "source_type": TOOL_TO_SOURCE_TYPE[tool_name],   # KBArticle / Warranty / etc.
            "tool_used":   tool_name,
            "retrieved_at": datetime.now().isoformat(),
            "confidence":  confidence,
            "relevance_reason": summarise_result(result),
        },
    )
    # Operational edge: task gathered this evidence
    G.add_edge(task_id, ev_id, relation="GATHERED", _layer="operational")
    # Cross-layer edge: evidence cites the domain source
    if source_id and source_id in G:
        G.add_edge(ev_id, source_id, relation="CITES", _layer="cross")
    return ev_id

# confidence scoring heuristic (production would use embeddings or structured output)
TOOL_CONFIDENCE = {
    "WarrantyCheck":  1.0,   # authoritative structured record
    "CustomerLookup": 1.0,   # direct attribute read
    "KBSearch":       0.95,  # high but inferred keyword match
    "WebActivity":    0.80,  # behavioral signal
}
''',
            language="python",
        )

        st.markdown("#### 4. Confidence-gated escalation (F5: PR-003)")
        st.code(
            '''\
# After all decisions are stored, check PR-003
def check_escalation(G: nx.DiGraph, task_id: str) -> bool:
    """
    Evaluate PR-003: escalate if max effective decision confidence < 0.70.
    Returns True if escalation was triggered.
    """
    decisions = get_decisions_for_task(G, task_id)
    if not decisions:
        return True  # no evidence at all → escalate

    max_eff_conf = max(
        compute_decision_confidence(G, dec["id"])
        for dec in decisions
    )
    if max_eff_conf < 0.70:
        update_task_status(G, task_id, "ESCALATED")
        # Add escalation evidence node
        ev_id = store_evidence(G, task_id, "PR-003",
                               result=f"max_confidence={max_eff_conf:.2f} < 0.70",
                               confidence=1.0)
        return True
    return False

# AT-001: max_eff_conf = 0.80 → no escalation
# Hypothetical: if EV-001 was a weak 0.60 match → max_eff_conf = 0.60 < 0.70 → ESCALATED
''',
            language="python",
        )

    # ── Tab 5: AKG vs Black Box ───────────────────────────────────────────────
    with tab_compare:
        st.markdown("### AKG-Powered Agent vs. Black Box LLM")
        st.markdown(
            "The same ticket. The same model. The difference is what the AKG adds "
            "around the model — before, during, and after the run."
        )

        headers = ["Capability", "Black Box LLM", "AKG-Powered Agent"]
        rows = [
            ("**Which tools run?**",
             "Decided by the model's training",
             "Decided by PolicyRule nodes in the graph (F4) — auditable, updatable"),
            ("**Why those tools?**",
             "Unknown — not recorded",
             "APPLIED_POLICY edges: PR-001 + PR-002 forced the sequence (F5)"),
            ("**Evidence for recommendation?**",
             "Model's internal activation — unverifiable",
             "4 Evidence nodes, each CITES a real domain node with confidence (F3)"),
            ("**Decision confidence?**",
             "Model says '95% sure' — self-reported, unverifiable",
             "Computed from min(evidence confidence): 0.80 (EV-004 is bottleneck) (F6)"),
            ("**Escalation decision?**",
             "Model decides — reasoning hidden",
             "PR-003 in graph: if max(conf) < 0.70 → ESCALATED. AT-001: 0.80 > 0.70 (F5)"),
            ("**Task recovery on crash?**",
             "State lost — start over",
             "AT-001 node in graph: status=IN_PROGRESS → restart or resume (F1)"),
            ("**Memory across sessions?**",
             "Flat chat history or nothing",
             "MEM-001/002 recalled, MEM-003 stored with expiry + relevance score (F2)"),
            ("**Audit: why did it say X?**",
             "Ask the model to re-explain — may hallucinate",
             "Query graph: DEC-001 → EV-001 → KB-2026-0412 → rationale exists in the graph (F6)"),
            ("**Update a policy?**",
             "Retrain or edit system prompt, redeploy",
             "Update PolicyRule node value — next run picks it up immediately (F5)"),
            ("**Prove compliance?**",
             "Cannot prove without detailed logs",
             "APPLIED_POLICY edges + version field prove which rule version governed the run (F5)"),
        ]

        for row in rows:
            cap, bad, good = row
            c1, c2, c3 = st.columns([2, 3, 3])
            with c1:
                st.markdown(cap)
            with c2:
                st.markdown(
                    f'<div style="background:#FDEDEC;border-left:3px solid #E74C3C;'
                    f'padding:6px 8px;border-radius:0 4px 4px 0;font-size:12px">{bad}</div>',
                    unsafe_allow_html=True,
                )
            with c3:
                st.markdown(
                    f'<div style="background:#EAFAF1;border-left:3px solid #27AE60;'
                    f'padding:6px 8px;border-radius:0 4px 4px 0;font-size:12px">{good}</div>',
                    unsafe_allow_html=True,
                )
            st.markdown('<div style="margin:2px 0"></div>', unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("### The core thesis — proven")
        st.error(
            '> *"A Knowledge Graph stops being a data asset and becomes **operational '
            'infrastructure** the moment it models what an agent is doing, deciding, '
            'and why — not just what exists in the domain."*\n\n'
            "**Sergey Vasiliev**, The Applied Knowledge Graph as Runtime Infrastructure for AI Agents\n\n"
            "AT-001 demonstrates all 6 runtime functions activating together. "
            "The graph is not a data store — it is the agent's nervous system."
        )
