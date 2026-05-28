"""
m05 — Tool Routing & Operational Policy
========================================
Runtime Functions 4 & 5.

Function 4 — Tool Routing:
  PolicyRule nodes encode which tools to call, in what order, based on
  ticket category, customer tier, and confidence. Selected from the graph
  at runtime — not hardcoded. The agent queries the graph; the graph answers.

Function 5 — Operational Policy:
  Rules are executable graph structures: condition, priority, rationale,
  version, effective_date. Updating a policy means updating a node — no
  redeployment. Auditors can query the exact rule that governed a past decision.

Scenario: AT-001 fires PR-001 (Battery → KB-first) + PR-002 (Gold → proactive).
  Two-pass merge → tool sequence: [CustomerLookup, KBSearch, WarrantyCheck]
  Total latency: 80 + 240 + 60 = 380 ms
  PR-003 (low-confidence escalation) did NOT fire — DEC-001 conf = 0.95 > 0.70.
"""

import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go

from shared.styles import (
    css, MODULE_INFO, RUNTIME_FUNCTIONS,
    OPERATIONAL_NODE_COLORS, DOMAIN_NODE_COLORS,
)
from shared.graph_utils import (
    build_nx_graph, build_pyvis, load_policies,
    get_nodes_by_type, filter_graph,
)
from shared.akg_utils import (
    evaluate_policies, get_tool_sequence_for_scenario,
    confidence_bar_html, confidence_color,
)

_INFO = MODULE_INFO[5]


# ── Static teaching data ──────────────────────────────────────────────────────

# Enrich each policy with display data the JSON doesn't duplicate
POLICY_DISPLAY: dict[str, dict] = {
    "PR-001": {
        "function":    "F4: Tool Routing",
        "function_color": RUNTIME_FUNCTIONS[4]["color"],
        "scope":       "Ticket category — specific routing",
        "key_insight": (
            "Battery issues on Apple Silicon MacBooks are ~80% software "
            "(known OS bugs). Checking KB *first* resolves most cases without "
            "a hardware escalation. This sequence choice is encoded in the graph, "
            "not buried in a prompt."
        ),
        "fired_in_at001": True,
        "contributes":  "base sequence",
    },
    "PR-002": {
        "function":    "F4 + F5: Routing & Policy",
        "function_color": RUNTIME_FUNCTIONS[5]["color"],
        "scope":       "Customer tier — cross-cutting obligation",
        "key_insight": (
            "Gold tier proactive service is both a routing rule (add WarrantyCheck) "
            "and an operational obligation (surface warranty + return eligibility). "
            "One node covers both F4 and F5 — the graph makes the dual role explicit."
        ),
        "fired_in_at001": True,
        "contributes":  "tool addition + required actions",
    },
    "PR-003": {
        "function":    "F5: Operational Policy",
        "function_color": RUNTIME_FUNCTIONS[5]["color"],
        "scope":       "Confidence gate — safety net",
        "key_insight": (
            "PR-003 did NOT fire in AT-001 (DEC-001 confidence = 0.95 > 0.70). "
            "But its presence in the graph is auditable — we can *prove* the agent "
            "had grounds to proceed without escalation. Absence of firing = "
            "documented non-event."
        ),
        "fired_in_at001": False,
        "contributes":  "did not fire (confidence 0.95 > threshold 0.70)",
    },
    "PR-004": {
        "function":    "F4: Tool Routing",
        "function_color": RUNTIME_FUNCTIONS[4]["color"],
        "scope":       "Ticket category — specific routing",
        "key_insight": (
            "Physical damage requires warranty check *before* repair quote — "
            "coverage determines cost to customer. Quoting repair fees before checking "
            "warranty status is a common agent error that damages trust."
        ),
        "fired_in_at001": False,
        "contributes":  "not applicable (ticket was Battery, not Hardware Damage)",
    },
    "PR-005": {
        "function":    "F4: Tool Routing",
        "function_color": RUNTIME_FUNCTIONS[4]["color"],
        "scope":       "Ticket category — specific routing",
        "key_insight": (
            "Billing disputes carry compliance risk. Order + payment records must "
            "be retrieved together before any action. PaymentHistory is access-restricted "
            "for amounts > $500 — the graph encodes this constraint in the tool registry."
        ),
        "fired_in_at001": False,
        "contributes":  "not applicable (ticket was Battery, not Billing)",
    },
}

# Scenario presets for the routing simulator
SCENARIOS: list[dict] = [
    {
        "label":    "Battery + Gold (AT-001 actual run)",
        "category": "Battery",
        "tier":     "Gold",
        "note":     "This is the AT-001 scenario. PR-001 + PR-002 fire.",
        "highlight": True,
    },
    {
        "label":    "Battery + Standard",
        "category": "Battery",
        "tier":     "Standard",
        "note":     "Only PR-001 fires — no Gold-tier proactive service.",
        "highlight": False,
    },
    {
        "label":    "Hardware Damage + Gold",
        "category": "Hardware Damage",
        "tier":     "Gold",
        "note":     "PR-004 + PR-002 fire. Warranty check before repair quote.",
        "highlight": False,
    },
    {
        "label":    "Billing + Standard",
        "category": "Billing",
        "tier":     "Standard",
        "note":     "Only PR-005 fires. PaymentHistory is access-restricted.",
        "highlight": False,
    },
    {
        "label":    "Billing + Gold",
        "category": "Billing",
        "tier":     "Gold",
        "note":     "PR-005 + PR-002 fire. WarrantyCheck added by PR-002 proactive.",
        "highlight": False,
    },
]

# Two-pass merge explanation for the concept tab
TWO_PASS_EXPLANATION = """
```python
# Two-pass merge — how tool sequences combine without conflicts

# Pass 1 — Base sequences (lowest priority number = most specific = runs first)
#   Sorted ascending: PR-001 (priority 1) before PR-002 (priority 2)
#   PR-001 contributes: [CustomerLookup, KBSearch, WarrantyCheck]
#   → tools = [CustomerLookup, KBSearch, WarrantyCheck]

# Pass 2 — Supplementary additions (tool_sequence_addition)
#   PR-002 contributes addition: [WarrantyCheck]
#   → WarrantyCheck already in tools → skipped (deduplication)
#   → tools = [CustomerLookup, KBSearch, WarrantyCheck]  (unchanged)

# Final sequence for Battery + Gold:
#   ['CustomerLookup', 'KBSearch', 'WarrantyCheck']
#   Total latency: 80ms + 240ms + 60ms = 380ms
```
"""

QUIZ = [
    {
        "q": (
            "PR-001 has priority 1 and PR-002 has priority 2. Both fire for a "
            "Battery + Gold ticket. Which rule sets the base tool sequence in the "
            "two-pass merge algorithm?"
        ),
        "options": [
            "PR-002 (priority 2) — higher number means higher priority",
            "PR-001 (priority 1) — lower number = more specific = sets base sequence ✓",
            "Both rules merge simultaneously — order doesn't matter",
            "The most recently versioned rule always wins",
        ],
        "answer":  1,
        "explanation": (
            "In the two-pass algorithm, Pass 1 sorts by ascending priority number — "
            "lowest first. Lower priority number = more specific rule = sets the base sequence. "
            "PR-001 (priority 1, category-specific) defines the order; PR-002 (priority 2, "
            "tier-wide) only appends supplementary tools in Pass 2."
        ),
    },
    {
        "q": (
            "PR-003 (low confidence escalation) is in the graph but did NOT fire during AT-001. "
            "Why is this still valuable for auditability?"
        ),
        "options": [
            "It isn't — rules that don't fire are just dead weight",
            "The agent would have escalated if it ran longer",
            "Its presence proves the agent had grounds to proceed: "
            "we can query the graph and verify the threshold was not crossed ✓",
            "PR-003 is a backup and only fires during a second retry",
        ],
        "answer":  2,
        "explanation": (
            "A non-fired rule is a documented non-event. An auditor can query the graph: "
            "'Did PR-003 fire for AT-001?' → answer: No, because max(decision.confidence) = 0.95 "
            "> 0.70. Without the rule node in the graph, the auditor can only hope the agent "
            "was right — they cannot prove it."
        ),
    },
    {
        "q": (
            "The support team decides KB-first routing should apply to ALL ticket categories, "
            "not just Battery. Which is the minimal correct change?"
        ),
        "options": [
            "Retrain the agent model with new instructions in the system prompt",
            "Update PR-001's condition in the graph — remove the Battery filter, bump version ✓",
            "Create a new policy rule PR-006 and delete PR-001",
            "Hardcode the new sequence in the agent's tool-calling logic",
        ],
        "answer":  1,
        "explanation": (
            "PolicyRule is a graph node — updating its condition field and version takes "
            "effect on the next graph query. No redeployment, no retraining. The version "
            "bump (e.g., v2.1 → v2.2) creates an auditable change record. This is "
            "Operational Policy (F5): rules as live executable graph structures."
        ),
    },
]


# ── Rendering helpers ─────────────────────────────────────────────────────────

def _tool_badge(tool_name: str, registry: dict, idx: int) -> str:
    """HTML badge showing a tool with latency."""
    tool_info = registry.get(tool_name, {})
    latency   = tool_info.get("latency_ms", "?")
    restricted = "requires_approval_above_usd" in tool_info
    bg = "#E74C3C" if restricted else "#2C3E50"
    return (
        f'<span style="background:{bg};color:white;padding:4px 10px;border-radius:6px;'
        f'font-size:12px;font-weight:bold;margin:2px 4px;display:inline-block">'
        f'#{idx+1} {tool_name} <span style="opacity:0.8;font-size:10px">({latency}ms)</span>'
        f'{"🔒" if restricted else ""}'
        f'</span>'
    )


def _rule_card(rule: dict, display: dict, expanded: bool = False) -> None:
    """Render a full PolicyRule expander in Streamlit."""
    rule_id   = rule["id"]
    name      = rule["name"]
    fired     = display.get("fired_in_at001", False)
    badge_color = "#27AE60" if fired else "#BDC3C7"
    fn_color  = display.get("function_color", "#8E44AD")

    header = (
        f'{"✅" if fired else "⚫"} {rule_id} — {name}  '
        f'·  priority {rule.get("priority","?")}  '
        f'·  {display.get("function","")}'
    )

    with st.expander(header, expanded=expanded):
        col_a, col_b = st.columns([3, 2])

        with col_a:
            st.markdown(
                f'<span style="background:{fn_color};color:white;padding:2px 8px;'
                f'border-radius:10px;font-size:11px">{display.get("function","")}</span> '
                f'<span style="background:{badge_color};color:white;padding:2px 8px;'
                f'border-radius:10px;font-size:11px">'
                f'{"Fired in AT-001" if fired else "Did not fire in AT-001"}'
                f'</span>',
                unsafe_allow_html=True,
            )
            # Condition
            cond = rule.get("condition", {})
            cond_str = _format_condition(cond)
            st.markdown(f"**Condition:** `{cond_str}`")

            # Action / sequence
            seq = rule.get("tool_sequence", [])
            add = rule.get("tool_sequence_addition", [])
            acts = rule.get("required_actions", [])
            if seq:
                st.markdown(f"**Tool sequence:** `{seq}`")
            if add:
                st.markdown(f"**Adds to sequence:** `{add}`")
            if acts:
                st.markdown(f"**Required actions:** `{acts}`")
            if rule.get("action"):
                st.markdown(f"**Action:** `{rule['action']}`")

            # Rationale
            st.markdown(
                f'<div class="policy-box"><b>📖 Rationale:</b><br>'
                f'{rule.get("rationale","")}</div>',
                unsafe_allow_html=True,
            )

        with col_b:
            v = rule.get("version", rule.get("effective_date", ""))
            ed = rule.get("effective_date", "")
            if v:
                st.metric("Version", v)
            if ed:
                st.metric("Effective date", ed)
            if rule.get("expected_resolution_time_seconds"):
                st.metric("Expected resolution", f'{rule["expected_resolution_time_seconds"]}s')
            if rule.get("escalate_if_unresolved"):
                st.markdown(
                    f'<div style="padding:6px 10px;background:#FDEBD0;border-radius:4px;'
                    f'font-size:12px">Escalates to: <b>{rule["escalate_if_unresolved"]}</b></div>',
                    unsafe_allow_html=True,
                )
            if rule.get("sla_minutes"):
                st.metric("SLA", f'{rule["sla_minutes"]} min')

            # Key insight
            st.markdown(
                f'<div class="teaching-note">💡 {display.get("key_insight","")}</div>',
                unsafe_allow_html=True,
            )

        # Contributes line
        st.markdown(
            f'<div style="padding:4px 10px;background:#F8F9FA;border-radius:4px;'
            f'font-size:11px;color:#555">In AT-001: <i>{display.get("contributes","")}</i></div>',
            unsafe_allow_html=True,
        )


def _format_condition(cond: dict) -> str:
    """Human-readable one-liner for a condition dict."""
    if not cond:
        return "always"
    field = cond.get("field", "?")
    op    = cond.get("operator", "?")
    val   = cond.get("value", "?")
    op_sym = {"equals": "==", "less_than": "<", "greater_than": ">", "not_equals": "!="}.get(op, op)
    base  = f'{field} {op_sym} "{val}"' if isinstance(val, str) else f'{field} {op_sym} {val}'
    if "AND" in cond:
        sub = cond["AND"]
        sf  = sub.get("field", "?")
        so  = sub.get("operator", "?")
        sv  = sub.get("value", "?")
        so_sym = {"equals": "==", "less_than": "<"}.get(so, so)
        sub_str = f'{sf} {so_sym} "{sv}"' if isinstance(sv, str) else f'{sf} {so_sym} {sv}'
        return f'{base} AND {sub_str}'
    return base


def _latency_chart(tool_sequence: list[str], registry: dict) -> go.Figure:
    """Horizontal bar chart showing tool latencies in sequence order."""
    tools    = [t for t in tool_sequence if t in registry]
    latencies = [registry[t]["latency_ms"] for t in tools]
    colors   = [
        "#E74C3C" if "requires_approval_above_usd" in registry.get(t, {}) else "#8E44AD"
        for t in tools
    ]
    cumulative = []
    total = 0
    for l in latencies:
        cumulative.append(total)
        total += l

    fig = go.Figure()
    for i, (tool, lat, color, offset) in enumerate(zip(tools, latencies, colors, cumulative)):
        fig.add_trace(go.Bar(
            name=tool,
            x=[lat],
            y=["Latency"],
            orientation="h",
            marker_color=color,
            base=offset,
            text=f"{tool}<br>{lat}ms",
            textposition="inside",
            insidetextanchor="middle",
            hovertemplate=f"<b>{tool}</b><br>Latency: {lat}ms<br>Starts at: {offset}ms<extra></extra>",
            showlegend=False,
        ))

    fig.add_annotation(
        x=total, y=0, text=f"  Total: {total}ms",
        showarrow=False, font=dict(size=12, color="#2C3E50"),
        xanchor="left",
    )
    fig.update_layout(
        title=dict(text="Tool Execution Timeline", font=dict(size=13), x=0),
        xaxis=dict(title="Elapsed time (ms)", range=[0, max(total * 1.2, 600)]),
        yaxis=dict(visible=False),
        barmode="stack",
        height=130,
        margin=dict(l=10, r=80, t=35, b=30),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _build_policy_subgraph(G, fired_ids: list[str]) -> str:
    """Focused pyvis graph: AT-001 + fired policies + MATCHED_ON domain nodes."""
    keep = {"AT-001"} | set(fired_ids)
    for pid in fired_ids:
        for _, dst, attrs in G.out_edges(pid, data=True):
            if attrs.get("relation") == "MATCHED_ON":
                keep.add(dst)
    sub = G.subgraph(keep)
    return build_pyvis(
        sub, height="300px",
        highlight_nodes=fired_ids,
        dim_nodes=[], dark=False,
        show_teaching_notes=False,
    )


# ── Main render ───────────────────────────────────────────────────────────────

def render():
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{_INFO["color"]}">'
        f'{_INFO["emoji"]} Module 5 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    G        = build_nx_graph(include_operational=True)
    policies = load_policies()
    registry = policies.get("tool_registry", {})
    rules    = {r["id"]: r for r in policies.get("rules", [])}

    tab_concept, tab_routing, tab_policy, tab_code, tab_quiz = st.tabs([
        "💡 Concept",
        "🔀 F4: Routing Simulator",
        "📋 F5: Policy Catalog",
        "🐍 Code",
        "🧠 Quiz",
    ])

    # ── Tab 1: Concept ────────────────────────────────────────────────────────
    with tab_concept:
        st.markdown("### What are F4 and F5?")
        fc4, fc5 = st.columns(2)
        with fc4:
            fn4 = RUNTIME_FUNCTIONS[4]
            st.markdown(
                f'<div class="function-card" style="border-color:{fn4["color"]};'
                f'background:#F5EEF8">'
                f'<b>{fn4["emoji"]} F4: {fn4["name"]}</b><br>'
                f'<span style="font-size:13px">{fn4["tagline"]}</span><br><br>'
                f'<i style="font-size:12px;color:#555">Node type: PolicyRule → '
                f'<code>tool_sequence</code> field</i>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with fc5:
            fn5 = RUNTIME_FUNCTIONS[5]
            st.markdown(
                f'<div class="function-card" style="border-color:{fn5["color"]};'
                f'background:#F4ECF7">'
                f'<b>{fn5["emoji"]} F5: {fn5["name"]}</b><br>'
                f'<span style="font-size:13px">{fn5["tagline"]}</span><br><br>'
                f'<i style="font-size:12px;color:#555">Node type: PolicyRule → '
                f'<code>condition</code>, <code>rationale</code>, <code>version</code>'
                f'</i>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            "> **Key insight:** F4 and F5 share the same node type — `PolicyRule`. "
            "The `tool_sequence` field serves routing (F4). The `condition`, `rationale`, "
            "and `version` fields serve policy governance (F5). One node, two functions."
        )

        st.markdown("---")
        st.markdown("### The hardcoded routing problem")

        col_bad, col_good = st.columns(2)
        with col_bad:
            st.markdown("#### ❌ Hardcoded if/elif routing")
            st.error(
                "**In the agent's code:**\n"
                "```python\n"
                "if ticket.category == 'Battery':\n"
                "    tools = ['CustomerLookup', 'KBSearch', 'WarrantyCheck']\n"
                "elif ticket.category == 'Hardware Damage':\n"
                "    tools = ['CustomerLookup', 'WarrantyCheck', 'RepairQuote']\n"
                "elif customer.tier == 'Gold':\n"
                "    tools += ['WarrantyCheck']  # must remember to add\n"
                "# ...\n"
                "```\n\n"
                "**Problems:**\n"
                "- Adding a rule → code change + redeploy\n"
                "- Tier rules interact with category rules unpredictably\n"
                "- No rationale — why does Battery use KBSearch first?\n"
                "- No audit trail — which rule ran for this ticket?"
            )
        with col_good:
            st.markdown("#### ✅ Graph-encoded policy routing")
            st.success(
                "**Agent queries the graph:**\n"
                "```python\n"
                "fired = evaluate_policies(\n"
                "    ticket_category='Battery',\n"
                "    customer_tier='Gold',\n"
                ")\n"
                "# → [PR-001, PR-002]\n\n"
                "tools = get_tool_sequence(fired)\n"
                "# → ['CustomerLookup', 'KBSearch', 'WarrantyCheck']\n"
                "```\n\n"
                "**Benefits:**\n"
                "- Add a rule → update a node, no redeploy\n"
                "- Priority controls conflict resolution explicitly\n"
                "- Rationale is stored with the rule\n"
                "- Audit: 'Which rule fired?' → query the graph"
            )

        st.markdown("---")
        st.markdown("### The Two-Pass Merge Algorithm")
        st.markdown(
            "When multiple rules fire, their tool sequences are merged without duplication "
            "using two passes:"
        )
        st.code(TWO_PASS_EXPLANATION.strip(), language="python")

        st.markdown("---")
        st.markdown("### Priority — what it means")
        priority_data = [
            ("PR-003", 0, "Safety gate",   "Always evaluated first — escalation override"),
            ("PR-001", 1, "Category rule", "Most specific — sets base sequence"),
            ("PR-004", 1, "Category rule", "Same level as PR-001, different category"),
            ("PR-005", 1, "Category rule", "Same level as PR-001, different category"),
            ("PR-002", 2, "Tier rule",     "Cross-cutting — appends to base sequence"),
        ]
        st.markdown("| Priority | Rule | Type | Role |")
        st.markdown("|---|---|---|---|")
        for rule_id, pri, rtype, role in priority_data:
            st.markdown(f"| `{pri}` | {rule_id} | {rtype} | {role} |")

    # ── Tab 2: Routing Simulator ──────────────────────────────────────────────
    with tab_routing:
        st.markdown("### F4: Tool Routing Simulator")
        st.markdown(
            "Choose a ticket category and customer tier. The simulator evaluates "
            "all policy rules, shows which fire, and builds the tool sequence step by step."
        )

        # Quick-load presets
        preset_labels = [s["label"] for s in SCENARIOS]
        preset_choice = st.selectbox(
            "Quick-load a scenario:",
            ["(custom)"] + preset_labels,
            key="m05_preset",
        )
        preset_sel = next((s for s in SCENARIOS if s["label"] == preset_choice), None)

        c1, c2 = st.columns(2)
        with c1:
            categories = ["Battery", "Hardware Damage", "Billing", "Software", "Other"]
            default_cat = preset_sel["category"] if preset_sel else "Battery"
            cat_idx = categories.index(default_cat) if default_cat in categories else 0
            ticket_cat = st.selectbox(
                "Ticket category:", categories, index=cat_idx, key="m05_cat"
            )
        with c2:
            tiers = ["Gold", "Silver", "Standard"]
            default_tier = preset_sel["tier"] if preset_sel else "Gold"
            tier_idx = tiers.index(default_tier) if default_tier in tiers else 0
            customer_tier = st.selectbox(
                "Customer tier:", tiers, index=tier_idx, key="m05_tier"
            )

        if preset_sel:
            st.info(f"ℹ️ {preset_sel['note']}")

        st.markdown("---")

        # Evaluate
        fired = evaluate_policies(ticket_cat, customer_tier)
        fired_ids = [r["id"] for r in fired]
        tool_seq = get_tool_sequence_for_scenario(ticket_cat, customer_tier)

        # Fired rules
        col_fired, col_seq = st.columns([2, 3])
        with col_fired:
            st.markdown(f"#### Policies fired ({len(fired)})")
            if fired:
                for rule in sorted(fired, key=lambda r: r.get("priority", 99)):
                    rid   = rule["id"]
                    disp  = POLICY_DISPLAY.get(rid, {})
                    color = OPERATIONAL_NODE_COLORS["PolicyRule"]
                    cond_str = _format_condition(rule.get("condition", {}))
                    at001_marker = " ⭐" if disp.get("fired_in_at001") else ""
                    st.markdown(
                        f'<div style="border-left:4px solid {color};padding:8px 10px;'
                        f'margin:4px 0;background:#F5EEF8;border-radius:0 6px 6px 0">'
                        f'<b>{rid}{at001_marker}</b> — {rule["name"]}<br>'
                        f'<span style="font-size:11px;color:#555">'
                        f'Priority {rule.get("priority","?")} | '
                        f'condition: <code>{cond_str}</code><br>'
                        f'contributes: <i>{disp.get("contributes","")}</i></span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.warning(
                    "No policies matched this combination. In production, the agent would "
                    "fall back to a default sequence or escalate via PR-003."
                )

        with col_seq:
            st.markdown("#### Tool sequence (two-pass merge)")
            if tool_seq:
                seq_html = " → ".join(
                    _tool_badge(t, registry, i) for i, t in enumerate(tool_seq)
                )
                st.markdown(seq_html, unsafe_allow_html=True)

                # Latency chart
                fig = _latency_chart(tool_seq, registry)
                st.plotly_chart(fig, use_container_width=True, key="m05_latency")

                # Total latency
                total_ms = sum(
                    registry.get(t, {}).get("latency_ms", 0) for t in tool_seq
                )
                at001_total = 80 + 240 + 60  # CustomerLookup + KBSearch + WarrantyCheck
                delta = f"{total_ms - at001_total:+d}ms vs AT-001" if ticket_cat != "Battery" or customer_tier != "Gold" else "= AT-001 actual run"
                st.metric("Total estimated latency", f"{total_ms}ms", delta=delta, delta_color="off")

                # Restricted tool warning
                restricted = [
                    t for t in tool_seq
                    if "requires_approval_above_usd" in registry.get(t, {})
                ]
                if restricted:
                    st.warning(
                        f"⚠️ **Access restriction:** `{'`, `'.join(restricted)}` requires "
                        f"finance approval for disputed amounts > "
                        f"${registry[restricted[0]]['requires_approval_above_usd']}. "
                        f"This constraint is encoded in the tool registry, not the agent."
                    )
            else:
                st.info("No tool sequence — see fired policies above.")

        # Step-by-step merge trace
        if fired and tool_seq:
            st.markdown("---")
            st.markdown("#### Step-by-step merge trace")
            with st.expander("Show how the sequence was built", expanded=False):
                acc: list[str] = []
                st.markdown("**Pass 1 — Base sequences (ascending priority number):**")
                for rule in sorted(fired, key=lambda r: r.get("priority", 99)):
                    base_seq = rule.get("tool_sequence", [])
                    if base_seq:
                        added = [t for t in base_seq if t not in acc]
                        acc.extend(added)
                        st.markdown(
                            f'- `{rule["id"]}` contributes `{base_seq}` → '
                            f'added: `{added}` → running: `{acc[:]}`'
                        )
                st.markdown("**Pass 2 — Supplementary additions:**")
                for rule in sorted(fired, key=lambda r: r.get("priority", 99)):
                    add_seq = rule.get("tool_sequence_addition", [])
                    if add_seq:
                        added = [t for t in add_seq if t not in acc]
                        acc.extend(added)
                        if added:
                            st.markdown(
                                f'- `{rule["id"]}` adds `{add_seq}` → '
                                f'new: `{added}` → running: `{acc[:]}`'
                            )
                        else:
                            st.markdown(
                                f'- `{rule["id"]}` adds `{add_seq}` → '
                                f'already present, skipped → `{acc[:]}`'
                            )
                st.markdown(f'**Final sequence:** `{acc}`')

        # Policy subgraph
        if fired_ids:
            st.markdown("---")
            st.markdown("#### Policy Subgraph")
            st.caption("AT-001 node + fired policies + MATCHED_ON domain nodes")
            html_sub = _build_policy_subgraph(G, fired_ids)
            components.html(html_sub, height=340, scrolling=False)

        # Compare with AT-001
        st.markdown("---")
        if fired_ids == ["PR-001", "PR-002"] or set(fired_ids) == {"PR-001", "PR-002"}:
            st.success(
                "⭐ **This is the AT-001 scenario!** PR-001 + PR-002 fired. "
                "Tool sequence: `['CustomerLookup', 'KBSearch', 'WarrantyCheck']`, "
                "total 380ms. Completed in 105 seconds (including reasoning time)."
            )
        else:
            at001_seq = get_tool_sequence_for_scenario("Battery", "Gold")
            if tool_seq != at001_seq:
                st.info(
                    f"AT-001 used sequence `{at001_seq}` (Battery + Gold). "
                    f"This scenario uses `{tool_seq}`."
                )

    # ── Tab 3: Policy Catalog ─────────────────────────────────────────────────
    with tab_policy:
        st.markdown("### F5: Operational Policy Catalog")
        st.markdown(
            "All 5 PolicyRule nodes in the AKG. Each is an executable graph structure — "
            "versioned, queryable, and auditable without redeploying the agent."
        )

        # Policy as text vs graph node
        with st.expander("📖 Policy as text document vs. graph node — why it matters", expanded=False):
            c_txt, c_graph = st.columns(2)
            with c_txt:
                st.markdown("#### ❌ Policy as a text document")
                st.error(
                    "**Gold Tier Service Standard (v1.4)**\n\n"
                    "*For Gold tier customers, agents should proactively surface warranty "
                    "information and return eligibility in every interaction. Warranty check "
                    "should always be included in the tool calls...*\n\n"
                    "**Problems:**\n"
                    "- Agent must *interpret* natural language at runtime\n"
                    "- Updating the doc doesn't guarantee the agent follows it\n"
                    "- No version query: 'Which version governed this past decision?'\n"
                    "- Can't be tested with a unit test"
                )
            with c_graph:
                st.markdown("#### ✅ Policy as a graph node (PR-002)")
                st.success(
                    "```json\n"
                    "{\n"
                    '  "id": "PR-002",\n'
                    '  "condition": {"field": "customer.tier",\n'
                    '                "operator": "equals", "value": "Gold"},\n'
                    '  "required_actions": ["surface_warranty_status",\n'
                    '                       "surface_return_eligibility"],\n'
                    '  "tool_sequence_addition": ["WarrantyCheck"],\n'
                    '  "version": "1.4",\n'
                    '  "effective_date": "2025-09-01"\n'
                    "}\n"
                    "```\n\n"
                    "**Benefits:**\n"
                    "- Machine-readable condition → evaluated by the rule engine\n"
                    "- Update version → takes effect on next graph query, no redeploy\n"
                    "- Query: `MATCH (p:PolicyRule {id:'PR-002'})` → version at any point"
                )

        st.markdown("---")
        st.markdown("#### All 5 policy rules")

        # Expand AT-001 rules by default, collapse others
        for rule_id, rule in sorted(rules.items(), key=lambda kv: kv[0]):
            disp = POLICY_DISPLAY.get(rule_id, {})
            expand = disp.get("fired_in_at001", False)
            _rule_card(rule, disp, expanded=expand)

        st.markdown("---")
        st.markdown("### Tool Registry")
        st.markdown(
            "Each tool is an external capability the agent can call. "
            "Access roles and latency are encoded in the registry — "
            "the agent doesn't hardcode these constraints."
        )

        for tool_name, tool_info in registry.items():
            lat        = tool_info.get("latency_ms", 0)
            restricted = "requires_approval_above_usd" in tool_info
            color      = "#E74C3C" if restricted else "#2C3E50"
            pct        = min(int(lat / 3), 100)  # scale latency bar (max 300ms = 100%)
            bar_color  = "#E74C3C" if lat >= 200 else ("#F39C12" if lat >= 100 else "#27AE60")
            lock_icon  = "🔒 " if restricted else ""
            sources    = ", ".join(tool_info.get("data_sources", []))
            approval   = tool_info.get("requires_approval_above_usd")
            approval_html = (
                f'<br><span style="font-size:10px;color:#E74C3C">'
                f'Requires approval &gt; ${approval}</span>'
            ) if approval else ""

            st.markdown(
                f'<div style="border:1px solid #ddd;border-left:4px solid {color};'
                f'border-radius:6px;padding:8px 12px;margin:6px 0;background:#FAFAFA">'
                f'<div style="display:flex;justify-content:space-between">'
                f'<b>{lock_icon}{tool_name}</b>'
                f'<span style="font-size:11px;color:#888">{lat}ms</span></div>'
                f'<div style="font-size:12px;color:#555;margin:2px 0">'
                f'{tool_info.get("description","")}</div>'
                f'<div style="background:#eee;border-radius:3px;height:8px;margin:4px 0">'
                f'<div style="width:{pct}%;height:8px;background:{bar_color};border-radius:3px"></div>'
                f'</div>'
                f'<span style="font-size:10px;color:#888">Sources: {sources}</span>'
                f'{approval_html}'
                f'</div>',
                unsafe_allow_html=True,
            )

    # ── Tab 4: Code ───────────────────────────────────────────────────────────
    with tab_code:
        st.markdown("### Code: Tool Routing & Policy Patterns")

        st.markdown("#### 1. Evaluate which policies fire")
        st.code(
            '''\
def evaluate_policies(
    ticket_category: str,
    customer_tier: str,
    max_confidence: float = 1.0,
) -> list[dict]:
    """
    Evaluate which policy rules fire for the given inputs.
    Returns a list of matching rule dicts from policies.json.
    """
    data  = load_policies()
    rules = data.get("rules", [])
    fired = []

    for rule in rules:
        cond  = rule.get("condition", {})
        field = cond.get("field", "")
        op    = cond.get("operator", "")
        val   = cond.get("value")

        match = False
        if field == "ticket.category" and op == "equals":
            match = (ticket_category == val)
        elif field == "customer.tier" and op == "equals":
            match = (customer_tier == val)
        elif field == "max_decision_confidence" and op == "less_than":
            match = (max_confidence < float(val))

        # AND sub-condition
        if match and "AND" in cond:
            sub = cond["AND"]
            if sub.get("field") == "product.type":
                match = (sub.get("value") == "MacBook")  # always true in our domain

        if match:
            fired.append(rule)

    return fired

# Example:
fired = evaluate_policies("Battery", "Gold")
# → [PR-001 (priority 1), PR-002 (priority 2)]
''',
            language="python",
        )

        st.markdown("#### 2. Build the merged tool sequence (two-pass algorithm)")
        st.code(
            '''\
def get_tool_sequence_for_scenario(
    ticket_category: str,
    customer_tier: str,
) -> list[str]:
    """
    Merge tool sequences from all fired policies.

    Pass 1: base sequences (lowest priority number first = most specific first)
    Pass 2: supplementary tools from tool_sequence_addition
    Deduplication: each tool appears at most once, in order of first occurrence.
    """
    fired = evaluate_policies(ticket_category, customer_tier)
    tools: list[str] = []

    # Pass 1 — base sequences (ascending priority number)
    for rule in sorted(fired, key=lambda r: r.get("priority", 99)):
        for t in rule.get("tool_sequence", []):
            if t not in tools:
                tools.append(t)

    # Pass 2 — supplementary additions
    for rule in sorted(fired, key=lambda r: r.get("priority", 99)):
        for t in rule.get("tool_sequence_addition", []):
            if t not in tools:
                tools.append(t)

    return tools

# Example — Battery + Gold:
# Pass 1: PR-001 (priority 1) adds [CustomerLookup, KBSearch, WarrantyCheck]
# Pass 2: PR-002 (priority 2) tries to add [WarrantyCheck] → already present, skipped
# Result: ['CustomerLookup', 'KBSearch', 'WarrantyCheck']
''',
            language="python",
        )

        st.markdown("#### 3. Look up which policies governed a past task")
        st.code(
            '''\
def get_policies_for_task(G: nx.DiGraph, task_id: str) -> list[dict]:
    """
    Return all PolicyRule nodes that an AgentTask APPLIED_POLICY to.
    This is the audit query: which rules governed this decision?
    """
    policies = []
    for _, dst, attrs in G.out_edges(task_id, data=True):
        if attrs.get("relation") == "APPLIED_POLICY":
            policies.append({"id": dst, **G.nodes[dst]})
    return policies

# For AT-001:
# APPLIED_POLICY → PR-001 (Battery KB-first routing, v2.1)
# APPLIED_POLICY → PR-002 (Gold proactive service, v1.4)
#
# An auditor can query: "Which version of PR-002 was active when AT-001 ran?"
# → version: "1.4", effective_date: "2025-09-01"
# This proves policy compliance without needing logs.
''',
            language="python",
        )

        st.markdown("#### 4. Updating a policy — no redeployment")
        st.code(
            '''\
# Scenario: KB-first routing should now apply to ALL categories, not just Battery.
# Old PR-001 condition:
#   {"field": "ticket.category", "operator": "equals", "value": "Battery",
#    "AND": {"field": "product.type", "operator": "equals", "value": "MacBook"}}
#
# New PR-001 condition (all MacBook tickets):
#   {"field": "product.type", "operator": "equals", "value": "MacBook"}

# In a graph-native system (e.g., Neo4j):
# MATCH (p:PolicyRule {id: "PR-001"})
# SET p.condition = $new_condition, p.version = "2.2", p.effective_date = "2026-06-01"
#
# In a JSON-backed system (this project):
# 1. Edit policies.json — update condition, bump version
# 2. All future evaluate_policies() calls pick it up automatically
# 3. Historical audits still reference the AT-001 APPLIED_POLICY edge → PR-001
#    which has a snapshot of v2.1 stored as the node's version field
#
# No model retraining. No redeployment. One graph update.
''',
            language="python",
        )

    # ── Tab 5: Quiz ───────────────────────────────────────────────────────────
    with tab_quiz:
        st.markdown("### Quiz — Tool Routing & Operational Policy")
        st.markdown("Test your understanding of Runtime Functions 4 and 5.")

        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio(
                f"Answer {i+1}:",
                q["options"],
                index=None,
                key=f"m05_quiz_{i}",
                label_visibility="collapsed",
            )
            if choice is not None:
                if q["options"].index(choice) == q["answer"]:
                    st.markdown(
                        f'<div class="quiz-correct">✅ Correct! {q["explanation"]}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    correct_text = q["options"][q["answer"]]
                    st.markdown(
                        f'<div class="quiz-incorrect">❌ Not quite. '
                        f'Correct answer: <b>{correct_text}</b><br>{q["explanation"]}</div>',
                        unsafe_allow_html=True,
                    )
            st.markdown("---")
