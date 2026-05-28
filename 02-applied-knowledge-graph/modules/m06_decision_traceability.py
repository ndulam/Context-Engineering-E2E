"""
m06 — Decision Traceability
============================
Runtime Function 6.

Function 6 — Decision Traceability:
  A connected audit trail answering three questions for every decision:
    WHAT?  — Which decision was made? (Decision node, action, confidence)
    HOW?   — On what evidence? (GROUNDED_BY → Evidence → CITES → domain source)
    WHY?   — Under which policy? (APPLIED_POLICY, REQUIRED_BY, non-firing of PR-003)

  This is the capstone function: it stitches all 6 runtime functions into one
  coherent, queryable record of what the agent did and why.

Scenario: AT-001 — Sanjeev Mohan's battery complaint (T-7001)
  3 decisions × full chain × 6 runtime functions = complete audit
"""

import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go

from shared.styles import (
    css, MODULE_INFO, RUNTIME_FUNCTIONS,
    OPERATIONAL_NODE_COLORS, DOMAIN_NODE_COLORS, NODE_COLORS,
)
from shared.graph_utils import (
    build_nx_graph, build_pyvis,
    get_decisions_for_task, get_evidence_for_decision,
    get_domain_source_for_evidence, get_audit_trail,
    filter_graph,
)
from shared.akg_utils import (
    compute_decision_confidence, confidence_color, confidence_bar_html,
    build_audit_timeline, build_confidence_waterfall,
)

_INFO = MODULE_INFO[6]


# ── Static teaching data ──────────────────────────────────────────────────────

STEP_INFO: dict[int, dict] = {
    0: {"label": "Task Start",         "color": "#E74C3C", "fn": "F1"},
    1: {"label": "Policy Routing",     "color": "#8E44AD", "fn": "F4+F5"},
    2: {"label": "Evidence Gathering", "color": "#F39C12", "fn": "F3"},
    3: {"label": "Decisions Made",     "color": "#E67E22", "fn": "F6"},
    4: {"label": "Memory Recalled",    "color": "#CB4335", "fn": "F2"},
    5: {"label": "Memory Stored",      "color": "#CB4335", "fn": "F2"},
    6: {"label": "Task Complete",      "color": "#27AE60", "fn": "F1"},
}

# How each runtime function contributed to AT-001 — the capstone synthesis
FUNCTION_CONTRIBUTIONS: dict[int, dict] = {
    1: {
        "emoji":       "⚙️",
        "name":        "State Management",
        "node_type":   "AgentTask",
        "contributed": "AT-001",
        "how":         "PENDING → IN_PROGRESS → RESOLVED in 105 seconds",
        "enables":     "Crash recovery, deduplication, live progress monitoring",
        "without":     "Task state buried in prompt — lost on crash, unqueryable after session",
        "snapshot":    "status=RESOLVED | started=10:15:00 | completed=10:16:45 | tools=[CustomerLookup, KBSearch, WarrantyCheck]",
    },
    2: {
        "emoji":       "🧩",
        "name":        "Memory Structure",
        "node_type":   "MemorySlot",
        "contributed": "MEM-001, MEM-002 (READ) → MEM-003 (WRITTEN)",
        "how":         "2 relevant slots recalled pre-run; 1 outcome stored post-run",
        "enables":     "Cross-session continuity; expiry-aware structured recall",
        "without":     "Flat chat history — unstructured, no expiry, not queryable across sessions",
        "snapshot":    "MEM-001 (Gold profile, no expiry) | MEM-002 (return window, expires 2026-05-31) → MEM-003 stored",
    },
    3: {
        "emoji":       "🔍",
        "name":        "Evidence Grounding",
        "node_type":   "Evidence",
        "contributed": "EV-001, EV-002, EV-003, EV-004",
        "how":         "4 evidence nodes gathered; each CITES a real domain node; confidence by source type",
        "enables":     "Contestable decisions; confidence bottleneck; audit chain to source",
        "without":     "LLM assertion only — cannot be verified, challenged, or improved post-hoc",
        "snapshot":    "EV-004 (web, 0.80) is DEC-001's bottleneck — caps effective confidence at 0.80",
    },
    4: {
        "emoji":       "🔀",
        "name":        "Tool Routing",
        "node_type":   "PolicyRule",
        "contributed": "PR-001 + PR-002",
        "how":         "Two-pass merge → [CustomerLookup, KBSearch, WarrantyCheck]; 380ms total",
        "enables":     "Graph-selected sequence; auditable; updatable without redeployment",
        "without":     "Hardcoded if/elif in agent code — not auditable, not updateable without redeploy",
        "snapshot":    "PR-001 (priority 1, Battery→KB-first) sets base; PR-002 deduped WarrantyCheck",
    },
    5: {
        "emoji":       "📋",
        "name":        "Operational Policy",
        "node_type":   "PolicyRule",
        "contributed": "PR-002 (required DEC-002, DEC-003) | PR-003 (did not fire)",
        "how":         "PR-002 required proactive disclosure; PR-003 threshold cleared (0.95 > 0.70)",
        "enables":     "Obligation vs. inference traceable; non-escalation is provable",
        "without":     "Policy compliance unverifiable — no evidence the agent followed any rule",
        "snapshot":    "PR-003 did not fire: max(conf)=0.95 > 0.70 | PR-002 v1.4 eff. 2025-09-01",
    },
    6: {
        "emoji":       "🔎",
        "name":        "Decision Traceability",
        "node_type":   "Decision",
        "contributed": "DEC-001, DEC-002, DEC-003",
        "how":         "3 decisions, each with GROUNDED_BY evidence + REQUIRED_BY policy edges",
        "enables":     "Full what/how/why audit trail; stored vs effective confidence visible",
        "without":     "Agent output is text — reasoning is unqueryable, irrecoverable, untestable",
        "snapshot":    "DEC-001 eff.conf=0.80 | DEC-002 eff.conf=1.0 | DEC-003 eff.conf=1.0",
    },
}

QUIZ = [
    {
        "q": (
            "An auditor asks: 'Did the agent have grounds to proceed without "
            "escalating Sanjeev's ticket?' How do you answer using the graph?"
        ),
        "options": [
            "Check the agent's system prompt for the escalation rule",
            "Ask the agent to re-explain its reasoning",
            "Query PR-003's condition: max(decision.confidence)=0.95 > 0.70 threshold. "
            "PR-003 has no APPLIED_POLICY edge from AT-001 — non-escalation is proven ✓",
            "Look at the chat log and hope the model explains itself",
        ],
        "answer":  2,
        "explanation": (
            "The graph provides provable non-escalation: PR-003 is a node with a queryable "
            "condition. AT-001's decisions reached max confidence = 0.95. The APPLIED_POLICY "
            "edge for PR-003 is absent from AT-001 — that absence is auditable evidence that "
            "escalation was correctly not triggered."
        ),
    },
    {
        "q": (
            "DEC-001's stored confidence in the graph node is 0.95. "
            "The effective (auditable) confidence computed from evidence grounding is 0.80. "
            "Which should a compliance report cite, and why?"
        ),
        "options": [
            "0.95 — it's what the graph node stores, so it's the official record",
            "Average them: 0.875 — both values have information",
            "0.80 — derived from verifiable evidence nodes via the bottleneck principle ✓",
            "Neither — only human-reviewed decisions are auditable",
        ],
        "answer":  2,
        "explanation": (
            "The stored 0.95 is the LLM's self-reported confidence when it made DEC-001. "
            "The effective 0.80 is computed from EV-001 (0.95), EV-003 (1.0), EV-004 (0.80) "
            "via min() — the bottleneck principle. The effective value is traceable to real "
            "source nodes; the stored value is not independently verifiable. Compliance "
            "requires the verifiable figure."
        ),
    },
    {
        "q": (
            "Sanjeev contacts support again 2 weeks later. Why does MEM-003 in the "
            "AKG improve decision traceability (F6) for that future agent run?"
        ),
        "options": [
            "MEM-003 contains the chat transcript so the agent can re-read it",
            "MEM-003 is linked to AT-001, DEC-001, and C-12345 in the graph — the future "
            "agent's decisions can reference the prior outcome, making both runs traceable ✓",
            "MEM-003 prevents the agent from making new decisions",
            "Memory slots are only useful for the current session",
        ],
        "answer":  1,
        "explanation": (
            "MEM-003 is a typed graph node: 'T-7001 resolved by recommending macOS 15.3.2 "
            "— check if update was applied before reopening.' The future agent's decision to "
            "ask 'did you update?' is GROUNDED_BY this MEM-003 node, which is ABOUT AT-001. "
            "This creates a cross-session audit chain — not just a memory aid."
        ),
    },
]


# ── Rendering helpers ─────────────────────────────────────────────────────────

def _node_badge(node_id: str, node_type: str, size: int = 11) -> str:
    color = NODE_COLORS.get(node_type, "#888")
    return (
        f'<span style="background:{color};color:white;padding:1px 7px;'
        f'border-radius:8px;font-size:{size}px;font-weight:bold">{node_id}</span>'
    )


def _timeline_event_html(ev: dict) -> str:
    step      = ev["step"]
    step_info = STEP_INFO.get(step, {"color": "#888", "label": "Step", "fn": ""})
    color     = step_info["color"]
    fn_badge  = (
        f'<span style="background:{color};color:white;padding:1px 6px;'
        f'border-radius:6px;font-size:10px;opacity:0.85">{step_info["fn"]}</span>'
    )
    node_color = NODE_COLORS.get(ev.get("node_type", ""), "#888")
    node_badge = _node_badge(ev.get("node_id", ""), ev.get("node_type", ""), size=10)
    ts = ev.get("timestamp", "")
    ts_short = ts[11:19] if ts and len(ts) > 10 else (ts or "")

    return (
        f'<div style="display:flex;align-items:flex-start;gap:10px;'
        f'padding:7px 10px;margin:3px 0;border-radius:6px;'
        f'border-left:3px solid {color};background:#FAFAFA">'
        f'<span style="font-size:16px">{ev.get("icon","")}</span>'
        f'<div style="flex:1;min-width:0">'
        f'<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">'
        f'<span style="font-size:12px;font-weight:600">{ev.get("event","")}</span>'
        f'{fn_badge} {node_badge}'
        f'</div>'
        f'<div style="font-size:11px;color:#666;margin-top:2px">{ev.get("detail","")}</div>'
        f'</div>'
        f'<span style="font-size:10px;color:#aaa;white-space:nowrap">{ts_short}</span>'
        f'</div>'
    )


def _audit_question_html(label: str, answer: str, color: str) -> str:
    return (
        f'<div style="border-left:4px solid {color};padding:8px 12px;'
        f'border-radius:0 6px 6px 0;margin:6px 0;background:#FAFAFA">'
        f'<div style="font-size:11px;font-weight:bold;color:{color};margin-bottom:2px">'
        f'{label}</div>'
        f'<div style="font-size:13px">{answer}</div>'
        f'</div>'
    )


def _build_decision_subgraph(G, decision_id: str) -> str:
    """Pyvis subgraph: AT-001 + decision + evidence + domain sources + policies."""
    ev_nodes   = get_evidence_for_decision(G, decision_id)
    ev_ids     = {ev["id"] for ev in ev_nodes}
    source_ids = set()
    for ev_id in ev_ids:
        src = get_domain_source_for_evidence(G, ev_id)
        if src:
            source_ids.add(src["id"])
    # policy obligations
    policy_ids = set()
    for _, dst, attrs in G.out_edges(decision_id, data=True):
        if attrs.get("relation") == "REQUIRED_BY":
            policy_ids.add(dst)

    keep = {"AT-001", decision_id} | ev_ids | source_ids | policy_ids
    sub  = G.subgraph(keep)
    return build_pyvis(
        sub, height="340px",
        highlight_nodes=[decision_id],
        dim_nodes=[], dark=False,
        show_teaching_notes=False,
    )


def _build_full_operational_graph(G) -> str:
    """All operational nodes + cross-layer edges."""
    op_sub = filter_graph(G, show_layers=["operational", "cross"])
    # Also include domain nodes that are targets of cross-layer edges
    cross_targets = {
        dst for src, dst, attrs in G.edges(data=True)
        if attrs.get("_layer") == "cross"
    }
    keep = set(op_sub.nodes()) | cross_targets
    sub  = G.subgraph(keep)
    return build_pyvis(
        sub, height="460px",
        highlight_nodes=[], dim_nodes=[],
        dark=False, show_teaching_notes=True,
    )


# ── Main render ───────────────────────────────────────────────────────────────

def render():
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{_INFO["color"]}">'
        f'{_INFO["emoji"]} Module 6 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    G = build_nx_graph(include_operational=True)

    tab_concept, tab_timeline, tab_chain, tab_code, tab_quiz = st.tabs([
        "💡 Concept",
        "🔎 F6: Audit Timeline",
        "🔗 Decision Chain",
        "🐍 Code",
        "🧠 Quiz",
    ])

    # ── Tab 1: Concept ────────────────────────────────────────────────────────
    with tab_concept:
        st.markdown("### What is Decision Traceability?")
        st.markdown(
            "Every AI decision leaves a trail in the Applied KG. "
            "Traceability answers **three audit questions** about any decision, "
            "at any point in time, without re-running the agent:"
        )

        q_cols = st.columns(3)
        qs = [
            ("WHAT?", "#E67E22", "Which decision was made?\nAction, value, confidence, timestamp."),
            ("HOW?",  "#F39C12", "On what evidence?\nGROUNDED_BY → Evidence → CITES → domain source."),
            ("WHY?",  "#8E44AD", "Under which policy?\nAPPLIED_POLICY, REQUIRED_BY, PR-003 non-firing."),
        ]
        for col, (label, color, desc) in zip(q_cols, qs):
            with col:
                st.markdown(
                    f'<div style="border:2px solid {color};border-radius:8px;padding:14px;'
                    f'text-align:center;height:130px">'
                    f'<div style="font-size:22px;font-weight:bold;color:{color}">{label}</div>'
                    f'<div style="font-size:12px;color:#444;margin-top:6px;white-space:pre-line">{desc}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        st.markdown("---")
        col_bad, col_good = st.columns(2)
        with col_bad:
            st.markdown("#### ❌ Without traceability")
            st.error(
                "**Agent output:**\n\n"
                "> *'I recommend updating your macOS to 15.3.2 to resolve "
                "the battery drain issue. You're also covered by AppleCare+.'*\n\n"
                "**Audit questions go unanswered:**\n"
                "- Which KB article supported the update recommendation?\n"
                "- How confident was the match? Was the right model verified?\n"
                "- Did the agent check warranty or just assume?\n"
                "- Was escalation considered and rejected — or just forgotten?\n"
                "- Can we reproduce this reasoning for the next similar ticket?"
            )
        with col_good:
            st.markdown("#### ✅ With the AKG audit trail")
            st.success(
                "**Query the graph:**\n\n"
                "- **DEC-001** (recommend_software_update)\n"
                "  - *How:* EV-001→KB-2026-0412 (0.95), EV-003→T-7001 (1.0), EV-004→WEB-S001 (0.80)\n"
                "  - *Effective conf:* 0.80 (EV-004 is bottleneck)\n"
                "  - *Why:* PR-001 routed KBSearch; EV-001 grounded the KB recommendation\n\n"
                "- **PR-003 non-firing:** max(conf)=0.95 > 0.70 — escalation was not warranted\n\n"
                "- **MEM-003 stored:** future agent sessions will see what was resolved and why"
            )

        st.markdown("---")
        st.markdown("### All 6 Functions — AT-001 Contribution Summary")
        st.markdown(
            "Decision Traceability (F6) is the capstone: it connects all prior functions "
            "into a single queryable audit record. Here is each function's role in AT-001:"
        )

        for fn_num, info in FUNCTION_CONTRIBUTIONS.items():
            fn_meta = RUNTIME_FUNCTIONS[fn_num]
            color   = fn_meta["color"]
            with st.expander(
                f'{info["emoji"]} F{fn_num}: {info["name"]} — {info["contributed"]}',
                expanded=(fn_num == 6),
            ):
                c1, c2 = st.columns([3, 2])
                with c1:
                    st.markdown(f"**How it contributed:** {info['how']}")
                    st.markdown(f"**What it enables:** {info['enables']}")
                    st.markdown(
                        f'<div class="breaks-box"><b>Without this function:</b> '
                        f'{info["without"]}</div>',
                        unsafe_allow_html=True,
                    )
                with c2:
                    st.markdown(
                        f'<div style="border:1px solid {color};border-left:4px solid {color};'
                        f'border-radius:6px;padding:10px;background:#FAFAFA;font-size:12px">'
                        f'<b>AT-001 snapshot:</b><br>{info["snapshot"]}</div>',
                        unsafe_allow_html=True,
                    )

    # ── Tab 2: Audit Timeline ─────────────────────────────────────────────────
    with tab_timeline:
        st.markdown("### F6: Full Audit Timeline — AT-001")
        st.markdown(
            "Every meaningful event in the agent's run, in chronological order. "
            "Each step maps to one or more Runtime Functions."
        )

        events = build_audit_timeline(G, "AT-001")
        total_events = len(events)
        st.caption(f"{total_events} events across 7 steps · 105 seconds · 2026-05-22T10:15:00")

        # Render by step group
        step_groups: dict[int, list] = {}
        for ev in events:
            step_groups.setdefault(ev["step"], []).append(ev)

        for step_num in sorted(step_groups.keys()):
            step_evs = step_groups[step_num]
            step_meta = STEP_INFO[step_num]
            color = step_meta["color"]
            fn_label = step_meta["fn"]
            count = len(step_evs)

            st.markdown(
                f'<div style="background:{color};color:white;padding:4px 12px;'
                f'border-radius:6px;margin:12px 0 4px 0;font-size:12px;font-weight:bold">'
                f'Step {step_num}: {step_meta["label"]}'
                f'<span style="opacity:0.8;font-size:11px;margin-left:8px">'
                f'{fn_label} · {count} event{"s" if count>1 else ""}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            for ev in step_evs:
                st.markdown(_timeline_event_html(ev), unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("#### Timeline Statistics")
        trail = get_audit_trail(G, "AT-001")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Policies fired", len(trail["policies"]))
        m2.metric("Evidence gathered", len(trail["evidence"]))
        m3.metric("Decisions made", len(trail["decisions"]))
        m4.metric("Memory recalled", len(trail["memory_used"]))
        m5.metric("Memory stored", len(trail["memory_stored"]))

        st.markdown("---")
        st.markdown("#### Confidence waterfall (F6 view)")
        fig = build_confidence_waterfall(G, "AT-001")
        st.plotly_chart(fig, use_container_width=True)

        # Full graph
        st.markdown("---")
        st.markdown("#### Complete AT-001 Operational Graph")
        st.caption("All operational nodes + cross-layer edges. Teaching notes enabled. Diamond = operational, circle = domain.")
        html_full = _build_full_operational_graph(G)
        components.html(html_full, height=500, scrolling=False)

    # ── Tab 3: Decision Chain ─────────────────────────────────────────────────
    with tab_chain:
        st.markdown("### Decision Chain — Full Trace")
        st.markdown(
            "Select a decision to trace its complete **what / how / why** chain "
            "across all 6 runtime functions."
        )

        decisions = get_decisions_for_task(G, "AT-001")
        dec_labels = {d["id"]: d.get("label", d["id"]) for d in decisions}
        dec_choice = st.radio(
            "Select a decision:",
            list(dec_labels.keys()),
            format_func=lambda k: f"{k} — {dec_labels[k]}",
            horizontal=True,
            key="m06_dec_radio",
        )

        selected_dec = next((d for d in decisions if d["id"] == dec_choice), decisions[0])
        props        = selected_dec.get("properties", {})
        ev_nodes     = get_evidence_for_decision(G, dec_choice)
        eff_conf     = compute_decision_confidence(G, dec_choice)
        stored_conf  = props.get("confidence", 0.0)

        st.markdown("---")

        # Three audit questions
        st.markdown("#### The three audit questions answered")
        ev_ids = [ev["id"] for ev in ev_nodes]
        policy_ids = [
            dst for _, dst, attrs in G.out_edges(dec_choice, data=True)
            if attrs.get("relation") == "REQUIRED_BY"
        ]
        applied = [
            dst for _, dst, attrs in G.out_edges("AT-001", data=True)
            if attrs.get("relation") == "APPLIED_POLICY"
        ]

        st.markdown(
            _audit_question_html(
                "WHAT?  — Decision",
                f"<b>{dec_choice}</b>: action=<code>{props.get('action','?')}</code> | "
                f"value=<i>{props.get('value','')}</i> | "
                f"stored conf={int(stored_conf*100)}% | effective conf={int(eff_conf*100)}% | "
                f"made at {props.get('made_at','?')[11:19]}",
                "#E67E22",
            ),
            unsafe_allow_html=True,
        )
        how_ev = ", ".join(
            f"{ev['id']} ({int(ev.get('properties',{}).get('confidence',0)*100)}%)"
            for ev in ev_nodes
        ) or "no evidence (policy-driven)"
        bottleneck_ev = (
            min(ev_nodes, key=lambda e: e.get("properties", {}).get("confidence", 1.0))
            if ev_nodes else None
        )
        how_bn = (
            f" — bottleneck: {bottleneck_ev['id']} ({int(bottleneck_ev.get('properties',{}).get('confidence',0)*100)}%)"
            if bottleneck_ev and len(ev_nodes) > 1 else ""
        )
        st.markdown(
            _audit_question_html(
                "HOW?  — Evidence grounding",
                f"GROUNDED_BY: {how_ev}{how_bn}",
                "#F39C12",
            ),
            unsafe_allow_html=True,
        )
        why_parts = []
        if applied:
            why_parts.append(f"Routing policies applied to AT-001: {', '.join(applied)}")
        if policy_ids:
            why_parts.append(f"REQUIRED_BY: {', '.join(policy_ids)} (obligation, not inference)")
        pr3_status = (
            "PR-003 did not fire (max conf = 0.95 > 0.70 — escalation not warranted)"
            if dec_choice in ("DEC-001", "DEC-002", "DEC-003") else ""
        )
        if pr3_status:
            why_parts.append(pr3_status)
        st.markdown(
            _audit_question_html(
                "WHY?  — Policy context",
                " | ".join(why_parts) or "no policy context",
                "#8E44AD",
            ),
            unsafe_allow_html=True,
        )

        st.markdown("---")

        # Evidence chain detail
        if ev_nodes:
            st.markdown(f"#### Evidence Chain ({len(ev_nodes)} grounding node{'s' if len(ev_nodes)>1 else ''})")
            for ev in ev_nodes:
                ev_id    = ev["id"]
                ev_props = ev.get("properties", {})
                conf     = ev_props.get("confidence", 0.0)
                ev_color = confidence_color(conf)
                domain_src = get_domain_source_for_evidence(G, ev_id)
                is_bottleneck = (
                    bottleneck_ev is not None and
                    ev_id == bottleneck_ev["id"] and
                    len(ev_nodes) > 1
                )

                ev_col, arrow_col, src_col = st.columns([5, 1, 4])
                with ev_col:
                    bn_tag = (
                        '<span style="background:#E74C3C;color:white;padding:1px 6px;'
                        'border-radius:4px;font-size:10px">⚠️ BOTTLENECK</span> '
                    ) if is_bottleneck else ""
                    st.markdown(
                        f'<div style="border:1px solid {ev_color};border-left:4px solid {ev_color};'
                        f'border-radius:6px;padding:8px 10px;background:#FAFAFA">'
                        f'<div style="display:flex;align-items:center;gap:6px;margin-bottom:4px">'
                        f'{_node_badge(ev_id, "Evidence")} {bn_tag}'
                        f'<span style="background:{ev_color};color:white;padding:1px 6px;'
                        f'border-radius:4px;font-size:11px;font-weight:bold">{int(conf*100)}%</span>'
                        f'</div>'
                        f'<div style="font-size:12px">{ev.get("label","")}</div>'
                        f'<div style="font-size:11px;color:#666;margin-top:2px">'
                        f'Tool: {ev_props.get("tool_used","?")} | '
                        f'Source type: {ev_props.get("source_type","?")} | '
                        f'Retrieved: {ev_props.get("retrieved_at","?")[11:19]}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                with arrow_col:
                    st.markdown(
                        '<div style="text-align:center;padding-top:18px;font-size:18px;'
                        'color:#85C1E9">→<br>'
                        '<span style="font-size:9px;color:#aaa">CITES</span>'
                        '</div>',
                        unsafe_allow_html=True,
                    )
                with src_col:
                    if domain_src:
                        src_type  = domain_src.get("type", "")
                        src_color = NODE_COLORS.get(src_type, "#888")
                        src_props = domain_src.get("properties", {})
                        st.markdown(
                            f'<div style="border:1px solid {src_color};border-left:4px solid {src_color};'
                            f'border-radius:6px;padding:8px 10px;background:#FAFAFA">'
                            f'<div style="margin-bottom:3px">'
                            f'{_node_badge(domain_src["id"], src_type)}</div>'
                            f'<div style="font-size:12px">{domain_src.get("label","")}</div>'
                            f'<span style="background:{src_color};color:white;padding:1px 5px;'
                            f'border-radius:4px;font-size:10px">{src_type}</span>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

        # Confidence breakdown
        st.markdown("---")
        conf_col, gap_col, detail_col = st.columns([2, 1, 3])
        with conf_col:
            st.markdown("#### Confidence breakdown")
            color = confidence_color(eff_conf)
            st.markdown(
                f'<div style="border:2px solid {color};border-radius:8px;padding:14px;text-align:center">'
                f'<div style="font-size:11px;color:#666">Effective confidence</div>'
                f'<div style="font-size:36px;font-weight:bold;color:{color}">{int(eff_conf*100)}%</div>'
                f'<div style="font-size:11px;color:#888">= min(evidence scores)</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with detail_col:
            st.markdown("#### Evidence confidence scores")
            if ev_nodes:
                for ev in sorted(ev_nodes, key=lambda e: e.get("properties",{}).get("confidence",0)):
                    conf = ev.get("properties", {}).get("confidence", 0.0)
                    st.markdown(
                        confidence_bar_html(conf, label=f"{ev['id']} ({ev.get('label','')[:30]})"),
                        unsafe_allow_html=True,
                    )
                if abs(eff_conf - stored_conf) > 0.001:
                    st.markdown(
                        f'<div style="margin-top:8px;padding:6px 10px;background:#FDEBD0;'
                        f'border-radius:6px;font-size:12px">'
                        f'⚠️ Stored confidence: {int(stored_conf*100)}% (LLM self-reported) vs '
                        f'effective: {int(eff_conf*100)}% (evidence-derived). '
                        f'Compliance should use the evidence-derived figure.</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.markdown(
                    confidence_bar_html(eff_conf, label=f"{dec_choice} (policy-driven, no evidence)"),
                    unsafe_allow_html=True,
                )

        # Subgraph
        st.markdown("---")
        st.markdown("#### Decision Subgraph")
        st.caption("Decision + evidence chain + domain sources + policy obligations")
        html_sub = _build_decision_subgraph(G, dec_choice)
        components.html(html_sub, height=380, scrolling=False)

        # Reasoning text
        reasoning = props.get("reasoning", "")
        if reasoning:
            st.markdown("---")
            with st.expander("📝 Recorded reasoning", expanded=False):
                st.markdown(f"> {reasoning}")
                note = props.get("_teaching_note", "")
                if note:
                    st.markdown(
                        f'<div class="teaching-note">💡 {note}</div>',
                        unsafe_allow_html=True,
                    )

    # ── Tab 4: Code ───────────────────────────────────────────────────────────
    with tab_code:
        st.markdown("### Code: Decision Traceability Patterns")

        st.markdown("#### 1. Get the full audit trail for a task")
        st.code(
            '''\
def get_audit_trail(G: nx.DiGraph, task_id: str) -> dict:
    """
    Build a full audit trail dict for an AgentTask.
    Returns: task, policies, evidence (with domain_source), decisions
             (with grounded_by), memory_used, memory_stored.
    """
    trail = {
        "task":          dict(G.nodes.get(task_id, {})),
        "policies":      [],  "evidence":       [],
        "decisions":     [],  "memory_used":    [],
        "memory_stored": [],
    }
    for _, dst, attrs in G.out_edges(task_id, data=True):
        rel = attrs.get("relation", "")
        if   rel == "APPLIED_POLICY":  trail["policies"].append({"id": dst, **G.nodes[dst]})
        elif rel == "GATHERED":
            ev = {"id": dst, **G.nodes[dst]}
            ev["domain_source"] = get_domain_source_for_evidence(G, dst)  # CITES edge
            trail["evidence"].append(ev)
        elif rel == "MADE":
            dec = {"id": dst, **G.nodes[dst]}
            dec["grounded_by"] = get_evidence_for_decision(G, dst)       # GROUNDED_BY edges
            trail["decisions"].append(dec)
        elif rel == "USED_MEMORY":    trail["memory_used"].append({"id": dst, **G.nodes[dst]})
        elif rel == "STORED_MEMORY":  trail["memory_stored"].append({"id": dst, **G.nodes[dst]})
    return trail

# Usage:
trail = get_audit_trail(G, "AT-001")
print(f"Policies: {[p['id'] for p in trail['policies']]}")   # ['PR-001', 'PR-002']
print(f"Decisions: {[d['id'] for d in trail['decisions']]}") # ['DEC-001', 'DEC-002', 'DEC-003']
''',
            language="python",
        )

        st.markdown("#### 2. Answer 'Why did the agent decide X?' — one query")
        st.code(
            '''\
def explain_decision(G: nx.DiGraph, decision_id: str) -> dict:
    """
    Answer the three audit questions for a single Decision node.
    Returns a structured dict suitable for a compliance report.
    """
    dec_node  = G.nodes.get(decision_id, {})
    dec_props = dec_node.get("properties", {})

    # WHAT — the decision itself
    what = {
        "action":            dec_props.get("action"),
        "value":             dec_props.get("value"),
        "stored_confidence": dec_props.get("confidence"),
        "made_at":           dec_props.get("made_at"),
        "reasoning":         dec_props.get("reasoning"),
    }

    # HOW — evidence chain
    evidence = get_evidence_for_decision(G, decision_id)
    effective_confidence = compute_decision_confidence(G, decision_id)
    bottleneck = min(evidence, key=lambda e: e.get("properties",{}).get("confidence",1.0),
                     default=None)
    how = {
        "evidence_count":        len(evidence),
        "effective_confidence":  effective_confidence,
        "bottleneck_evidence":   bottleneck["id"] if bottleneck else None,
        "bottleneck_confidence": bottleneck.get("properties",{}).get("confidence") if bottleneck else None,
        "evidence_chain": [
            {
                "ev_id":        ev["id"],
                "source_type":  ev.get("properties",{}).get("source_type"),
                "confidence":   ev.get("properties",{}).get("confidence"),
                "domain_source": get_domain_source_for_evidence(G, ev["id"]),
            }
            for ev in evidence
        ],
    }

    # WHY — policy context
    required_by = [
        dst for _, dst, attrs in G.out_edges(decision_id, data=True)
        if attrs.get("relation") == "REQUIRED_BY"
    ]
    why = {
        "required_by_policies": required_by,
        "escalation_warranted":  effective_confidence < 0.70,  # PR-003 threshold
    }

    return {"what": what, "how": how, "why": why}

# DEC-001 result (abridged):
# {
#   "what": {"action": "recommend_software_update", "stored_confidence": 0.95, ...},
#   "how":  {"effective_confidence": 0.80, "bottleneck_evidence": "EV-004",
#             "bottleneck_confidence": 0.80, "evidence_chain": [...]},
#   "why":  {"required_by_policies": [], "escalation_warranted": False}
# }
''',
            language="python",
        )

        st.markdown("#### 3. Prove PR-003 non-firing — the absence audit")
        st.code(
            '''\
def audit_escalation(G: nx.DiGraph, task_id: str) -> dict:
    """
    Prove whether escalation (PR-003) was correctly not triggered.
    Returns the audit result with evidence for the non-firing decision.
    """
    trail   = get_audit_trail(G, task_id)
    applied = [p["id"] for p in trail["policies"]]

    # Check all decision confidences
    max_confidence = max(
        (d.get("properties", {}).get("confidence", 0.0) for d in trail["decisions"]),
        default=0.0,
    )
    # Compute effective (evidence-grounded) max confidence
    eff_max = max(
        (compute_decision_confidence(G, d["id"]) for d in trail["decisions"]),
        default=0.0,
    )
    threshold = 0.70  # PR-003 condition
    pr3_fired = "PR-003" in applied

    return {
        "task_id":               task_id,
        "pr003_fired":           pr3_fired,
        "max_stored_confidence": max_confidence,
        "max_effective_confidence": eff_max,
        "threshold":             threshold,
        "escalation_warranted":  eff_max < threshold,
        "audit_verdict":         (
            "PR-003 correctly did not fire" if eff_max >= threshold and not pr3_fired
            else "PR-003 correctly fired" if pr3_fired
            else "⚠️ PR-003 should have fired but did not — investigate"
        ),
    }

# AT-001 result:
# {
#   "pr003_fired": False,
#   "max_stored_confidence": 0.95,
#   "max_effective_confidence": 0.80,      # ← 0.80 > 0.70
#   "threshold": 0.70,
#   "escalation_warranted": False,
#   "audit_verdict": "PR-003 correctly did not fire"
# }
''',
            language="python",
        )

        st.markdown("#### 4. Cross-session traceability via MemorySlot")
        st.code(
            '''\
# MEM-003 stored after AT-001: "T-7001 resolved by recommending macOS 15.3.2 update."
# Future session: agent sees MEM-003 → decides to ask "Did you apply the update?"
# That new decision is GROUNDED_BY MEM-003, which is ABOUT AT-001 (via T-7001).
# Result: cross-session audit chain.

# Query: trace the decision chain across sessions
def cross_session_trace(G, customer_id: str) -> list[dict]:
    """
    For a customer, find all stored memories and the decisions that grounded them.
    """
    from shared.graph_utils import get_memory_for_customer
    memories = get_memory_for_customer(G, customer_id)
    trace = []
    for mem in memories:
        mem_props = mem.get("properties", {})
        # Find which task stored this memory
        stored_by = [
            src for src, _, attrs in G.in_edges(mem["id"], data=True)
            if attrs.get("relation") == "STORED_MEMORY"
        ]
        trace.append({
            "memory_id":    mem["id"],
            "content":      mem_props.get("content", "")[:80],
            "relevance":    mem_props.get("relevance_score"),
            "expires":      mem_props.get("expires"),
            "stored_by":    stored_by,   # e.g. ['AT-001']
        })
    return trace

# C-12345 result: MEM-001, MEM-002, MEM-003 — all linked back to AT-001
''',
            language="python",
        )

    # ── Tab 5: Quiz ───────────────────────────────────────────────────────────
    with tab_quiz:
        st.markdown("### Quiz — Decision Traceability")
        st.markdown(
            "Test your understanding of Runtime Function 6 "
            "and how it connects all prior functions."
        )

        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio(
                f"Answer {i+1}:",
                q["options"],
                index=None,
                key=f"m06_quiz_{i}",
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

        st.markdown("---")
        st.markdown("### 🎉 Course Summary")
        st.success(
            "You have completed all 6 runtime functions of the Applied Knowledge Graph:\n\n"
            "| Module | Function | Key node |\n"
            "|---|---|---|\n"
            "| M3 | F1: State Management | AgentTask |\n"
            "| M3 | F2: Memory Structure | MemorySlot |\n"
            "| M4 | F3: Evidence Grounding | Evidence |\n"
            "| M5 | F4: Tool Routing | PolicyRule (tool_sequence) |\n"
            "| M5 | F5: Operational Policy | PolicyRule (condition) |\n"
            "| M6 | F6: Decision Traceability | Decision |\n\n"
            "**Next:** Module 7 — a live AI agent that reads and writes this AKG in real time, "
            "using OpenAI function-calling. Watch all 6 functions activate together."
        )
