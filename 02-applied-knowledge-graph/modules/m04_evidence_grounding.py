"""
m04 — Evidence Grounding
========================
Runtime Function 3.

Function 3 — Evidence Grounding:
  Decision nodes are GROUNDED_BY Evidence nodes.
  Evidence nodes CITE specific domain nodes (KBArticle, Warranty, SupportTicket, WebActivity).
  Decision confidence = min(evidence confidence scores) — the bottleneck principle.

Scenario: AT-001 gathers 4 evidence nodes and grounds 3 decisions.
  EV-001: KBArticle match   → confidence 0.95  (high, inferred keyword match)
  EV-002: Warranty record   → confidence 1.0   (authoritative structured data)
  EV-003: Ticket details    → confidence 1.0   (authoritative direct attribute)
  EV-004: Web activity      → confidence 0.80  (behavioral signal — inferred intent)

Bottleneck:
  DEC-001 grounded by [EV-001, EV-003, EV-004] → effective confidence = min(0.95, 1.0, 0.80) = 0.80
  DEC-002 grounded by [EV-002]  + required by PR-002 → confidence = 1.0
  DEC-003 grounded by [EV-002]  + required by PR-002 → confidence = 1.0
"""

import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go

from shared.styles import (
    css, MODULE_INFO,
    OPERATIONAL_NODE_COLORS, DOMAIN_NODE_COLORS, NODE_COLORS,
)
from shared.graph_utils import (
    build_nx_graph, build_pyvis,
    get_evidence_for_decision, get_evidence_for_task,
    get_decisions_for_task, get_domain_source_for_evidence,
    get_audit_trail, filter_graph,
)
from shared.akg_utils import (
    compute_decision_confidence, confidence_color, confidence_bar_html,
    build_confidence_waterfall,
)

_INFO = MODULE_INFO[4]


# ── Static teaching data ──────────────────────────────────────────────────────

# Source type taxonomy — explains why each type gets its confidence tier
SOURCE_TYPE_INFO: dict[str, dict] = {
    "KBArticle": {
        "icon":             "📚",
        "label":            "KB Article Match",
        "confidence_range": "0.85 – 0.97",
        "color":            DOMAIN_NODE_COLORS["KBArticle"],
        "why": (
            "Keyword/symptom matching against article content. High confidence "
            "but inference-based — the article may describe a similar, not identical, bug."
        ),
        "example": "KB-2026-0412: macOS 15.3.1 battery drain on M5 MacBook Air",
    },
    "Warranty": {
        "icon":             "🛡️",
        "label":            "Warranty Record",
        "confidence_range": "1.0",
        "color":            DOMAIN_NODE_COLORS["Warranty"],
        "why": (
            "Direct read from the warranty registry — a structured authoritative source. "
            "Binary fact: either active coverage exists or it doesn't."
        ),
        "example": "W-C02XYZ: AppleCare+ active, expires 2029-05-17",
    },
    "SupportTicket": {
        "icon":             "🎫",
        "label":            "Support Ticket",
        "confidence_range": "1.0",
        "color":            DOMAIN_NODE_COLORS["SupportTicket"],
        "why": (
            "Structured attribute read (ticket.category = 'Battery'). "
            "No inference — the customer set this field when opening the ticket."
        ),
        "example": "T-7001: category=Battery, opened 2026-05-19",
    },
    "WebActivity": {
        "icon":             "🌐",
        "label":            "Web Activity",
        "confidence_range": "0.70 – 0.90",
        "color":            DOMAIN_NODE_COLORS["WebActivity"],
        "why": (
            "Behavioral inference. We observe the customer's search actions and infer "
            "intent — corroborative, not authoritative. Never sufficient alone."
        ),
        "example": "WEB-S001: searched 'MacBook Air M5 battery draining fast' 1 day before contact",
    },
}

# Static evidence annotations for the teaching cards
EVIDENCE_META: dict[str, dict] = {
    "EV-001": {
        "badge":            "📚 KB Match",
        "source_type":      "KBArticle",
        "grounds_decisions": ["DEC-001"],
        "bottleneck_for":   ["DEC-001"],
        "bottleneck_note":  "EV-004 is the true bottleneck (0.80), but this evidence sets the KB-based ceiling at 0.95.",
    },
    "EV-002": {
        "badge":            "🛡️ Warranty Record",
        "source_type":      "Warranty",
        "grounds_decisions": ["DEC-002", "DEC-003"],
        "bottleneck_for":   [],
        "bottleneck_note":  "Authoritative source — never the bottleneck.",
    },
    "EV-003": {
        "badge":            "🎫 Ticket Data",
        "source_type":      "SupportTicket",
        "grounds_decisions": ["DEC-001"],
        "bottleneck_for":   [],
        "bottleneck_note":  "Authoritative — confirms issue category directly.",
    },
    "EV-004": {
        "badge":            "🌐 Web Activity",
        "source_type":      "WebActivity",
        "grounds_decisions": ["DEC-001"],
        "bottleneck_for":   ["DEC-001"],
        "bottleneck_note":  "⚠️ Bottleneck for DEC-001. Behavioral signal → confidence 0.80 caps the decision.",
    },
}

# Decision annotations
DECISION_META: dict[str, dict] = {
    "DEC-001": {
        "story": (
            "Three evidence nodes ground this decision. "
            "The bottleneck is **EV-004 (web activity, 0.80)** — "
            "the behavioral signal lowers the ceiling even though the KB match (0.95) and "
            "ticket data (1.0) are stronger. The graph makes this visible and auditable."
        ),
        "required_by_policy": False,
    },
    "DEC-002": {
        "story": (
            "One evidence node grounds this (EV-002: warranty, 1.0). "
            "Additionally, **PR-002 (Gold tier proactive policy) requires it** — "
            "this is a policy-driven decision, not purely evidence-driven. "
            "The graph distinguishes GROUNDED_BY (evidence) from REQUIRED_BY (policy)."
        ),
        "required_by_policy": True,
        "policy_id": "PR-002",
    },
    "DEC-003": {
        "story": (
            "Grounded by EV-002 (warranty, 1.0) and required by PR-002 (Gold proactive). "
            "The return window calculation (order date + 14 days) is traceable directly "
            "to O-99887.return_eligible_until in the domain graph."
        ),
        "required_by_policy": True,
        "policy_id": "PR-002",
    },
}

QUIZ = [
    {
        "q": "DEC-001 is grounded by EV-001 (0.95), EV-003 (1.0), and EV-004 (0.80). "
             "What is its effective confidence using the bottleneck principle?",
        "options": ["0.95 — the KB match sets the ceiling",
                    "0.80 — the weakest evidence is the bottleneck ✓",
                    "0.92 — weighted average of all evidence",
                    "1.0 — two of three evidence nodes are authoritative"],
        "answer":  1,
        "explanation": (
            "The bottleneck principle: a decision is only as confident as its *weakest* "
            "grounding evidence. min(0.95, 1.0, 0.80) = 0.80. Even though two evidence "
            "nodes are stronger, EV-004's behavioral signal caps the decision."
        ),
    },
    {
        "q": "Why does EV-004 (web search behavior) have confidence 0.80 while "
             "EV-002 (warranty record) has 1.0?",
        "options": ["EV-004 was retrieved later in the run",
                    "The warranty database is faster to query",
                    "EV-002 is a structured authoritative record; EV-004 infers intent from behaviour ✓",
                    "EV-004 is about a different customer"],
        "answer":  2,
        "explanation": (
            "Source type determines confidence tier. Authoritative structured records "
            "(Warranty, SupportTicket) → 1.0. Behavioral signals (WebActivity) → 0.70–0.90 "
            "because we infer intent from actions — we observe the search, not the reason for it."
        ),
    },
    {
        "q": "DEC-002 (mention warranty coverage) uses both GROUNDED_BY and REQUIRED_BY edges. "
             "What does this distinction reveal?",
        "options": ["Both edges mean the same thing — the decision was inferred from data",
                    "REQUIRED_BY means the policy forced this decision regardless of evidence",
                    "Evidence grounds the decision; policy independently requires it — "
                    "the graph distinguishes inference from obligation ✓",
                    "REQUIRED_BY is a bug — all decisions should only use GROUNDED_BY"],
        "answer":  2,
        "explanation": (
            "GROUNDED_BY (→ EV-002) proves the fact: AppleCare+ is active. "
            "REQUIRED_BY (→ PR-002) proves the obligation: Gold tier customers must "
            "always be told their warranty status. The graph separates *what was true* "
            "from *what we were obligated to say* — critical for compliance auditing."
        ),
    },
]


# ── Rendering helpers ─────────────────────────────────────────────────────────

def _source_type_badge(source_type: str) -> str:
    info = SOURCE_TYPE_INFO.get(source_type, {})
    color = info.get("color", "#888")
    icon  = info.get("icon", "❓")
    label = info.get("label", source_type)
    return (
        f'<span style="background:{color};color:white;padding:2px 8px;'
        f'border-radius:10px;font-size:11px;font-weight:bold">{icon} {label}</span>'
    )


def _confidence_badge(score: float) -> str:
    color = confidence_color(score)
    return (
        f'<span style="background:{color};color:white;padding:2px 8px;'
        f'border-radius:10px;font-size:11px;font-weight:bold">{int(score*100)}%</span>'
    )


def _evidence_card(ev: dict, show_decisions: bool = True) -> str:
    """Render a full HTML card for an Evidence node."""
    ev_id   = ev["id"]
    props   = ev.get("properties", {})
    meta    = EVIDENCE_META.get(ev_id, {})
    st_info = SOURCE_TYPE_INFO.get(props.get("source_type", ""), {})
    conf    = props.get("confidence", 0.0)
    color   = confidence_color(conf)
    bg      = "#FFF9F0" if conf < 0.90 else "#F0FFF4"
    border  = color

    grounds = ", ".join(meta.get("grounds_decisions", []))
    bottleneck_html = ""
    if meta.get("bottleneck_for"):
        bottleneck_html = (
            f'<div style="margin-top:6px;padding:4px 8px;background:#FDEBD0;'
            f'border-radius:4px;font-size:11px">⚠️ {meta["bottleneck_note"]}</div>'
        )

    note = props.get("_teaching_note", "")
    note_html = (
        f'<div style="margin-top:6px;padding:4px 8px;background:#EBF5FB;'
        f'border-left:3px solid #3498DB;border-radius:0 4px 4px 0;font-size:11px;color:#1A5276">'
        f'💡 {note}</div>'
    ) if note else ""

    decisions_html = (
        f'<div style="margin-top:4px;font-size:11px;color:#555">'
        f'<b>Grounds:</b> {grounds}</div>'
    ) if show_decisions and grounds else ""

    return f"""
<div style="border:1px solid {border};border-left:4px solid {border};
            border-radius:6px;padding:10px 12px;margin-bottom:10px;background:{bg}">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px">
    <b style="font-size:13px">{ev.get("label", ev_id)}</b>
    <span style="font-size:11px;color:#888">{ev_id}</span>
  </div>
  <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px">
    {_source_type_badge(props.get("source_type",""))}
    {_confidence_badge(conf)}
    <span style="background:#ECF0F1;color:#555;padding:2px 8px;border-radius:10px;font-size:11px">
      🔧 {props.get("tool_used","?")}
    </span>
    <span style="background:#ECF0F1;color:#555;padding:2px 8px;border-radius:10px;font-size:11px">
      🗂️ {props.get("source_id","?")}
    </span>
  </div>
  <div style="font-size:12px;color:#444;margin-bottom:4px">
    <b>Relevance:</b> {props.get("relevance_reason","")}
  </div>
  {decisions_html}
  {bottleneck_html}
  {note_html}
</div>"""


def _decision_card(dec: dict, effective_conf: float | None = None) -> str:
    """Render an HTML card for a Decision node with confidence breakdown."""
    dec_id = dec["id"]
    props  = dec.get("properties", {})
    stored_conf = props.get("confidence", 0.0)
    eff_conf    = effective_conf if effective_conf is not None else stored_conf
    eff_color   = confidence_color(eff_conf)
    meta        = DECISION_META.get(dec_id, {})

    diff_html = ""
    if effective_conf is not None and abs(eff_conf - stored_conf) > 0.001:
        diff_html = (
            f'<span style="font-size:11px;color:#E67E22;margin-left:8px">'
            f'(stored: {int(stored_conf*100)}% → effective: {int(eff_conf*100)}%)</span>'
        )

    policy_html = ""
    if meta.get("required_by_policy"):
        policy_html = (
            f'<div style="margin-top:4px;padding:3px 8px;background:#F4ECF7;'
            f'border-radius:4px;font-size:11px;color:#6C3483">'
            f'📋 Also required by policy {meta.get("policy_id","")} '
            f'(REQUIRED_BY edge — obligation, not inference)</div>'
        )

    note = props.get("_teaching_note", "")
    note_html = (
        f'<div style="margin-top:6px;padding:4px 8px;background:#EBF5FB;'
        f'border-left:3px solid #3498DB;border-radius:0 4px 4px 0;font-size:11px;color:#1A5276">'
        f'💡 {note}</div>'
    ) if note else ""

    return f"""
<div style="border:1px solid {eff_color};border-left:4px solid {eff_color};
            border-radius:6px;padding:10px 12px;margin-bottom:10px;background:#FAFAFA">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px">
    <b style="font-size:13px">{dec.get("label", dec_id)}</b>
    <span style="font-size:11px;color:#888">{dec_id}</span>
  </div>
  <div style="margin-bottom:4px">
    <span style="background:{eff_color};color:white;padding:2px 8px;border-radius:10px;font-size:12px;font-weight:bold">
      {int(eff_conf*100)}% confidence
    </span>
    {diff_html}
  </div>
  <div style="font-size:12px;color:#444;margin:4px 0">
    <b>Action:</b> {props.get("action","?")} &nbsp;|&nbsp;
    <b>Value:</b> {props.get("value","")}
  </div>
  <div style="font-size:12px;color:#555;margin:4px 0">
    <b>Reasoning:</b> {props.get("reasoning","")}
  </div>
  {policy_html}
  {note_html}
</div>"""


def _build_evidence_subgraph(G, decision_id: str) -> str:
    """Build a focused pyvis graph: decision → evidence → domain sources."""
    ev_nodes     = get_evidence_for_decision(G, decision_id)
    ev_ids       = {ev["id"] for ev in ev_nodes}
    source_ids   = set()
    for ev_id in ev_ids:
        src = get_domain_source_for_evidence(G, ev_id)
        if src:
            source_ids.add(src["id"])

    keep = {decision_id} | ev_ids | source_ids

    # Include the policy node if REQUIRED_BY exists
    for _, dst, attrs in G.out_edges(decision_id, data=True):
        if attrs.get("relation") == "REQUIRED_BY":
            keep.add(dst)

    sub = G.subgraph(keep)
    return build_pyvis(
        sub,
        height="340px",
        highlight_nodes=[decision_id],
        dim_nodes=[],
        dark=False,
        show_teaching_notes=False,
    )


def _whatif_confidence(selected_ev_ids: list[str], all_evidence: list[dict]) -> float:
    """Compute effective confidence given a subset of evidence nodes."""
    kept = [ev for ev in all_evidence if ev["id"] in selected_ev_ids]
    if not kept:
        return 0.0
    scores = [ev.get("properties", {}).get("confidence", 1.0) for ev in kept]
    return min(scores)


# ── Main render ───────────────────────────────────────────────────────────────

def render():
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{_INFO["color"]}">'
        f'{_INFO["emoji"]} Module 4 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    G = build_nx_graph(include_operational=True)

    tab_concept, tab_explorer, tab_waterfall, tab_code, tab_quiz = st.tabs([
        "💡 Concept",
        "🔍 F3: Evidence Explorer",
        "📊 Confidence Waterfall",
        "🐍 Code",
        "🧠 Quiz",
    ])

    # ── Tab 1: Concept ────────────────────────────────────────────────────────
    with tab_concept:
        st.markdown("### What is Evidence Grounding?")
        st.markdown(
            "Every Decision in an Applied KG is **explicitly connected** to the Evidence that "
            "supports it. Evidence, in turn, **cites** a domain node — a real KB article, "
            "warranty record, ticket, or customer action. This chain makes AI decisions "
            "auditable, contestable, and improvable."
        )

        col_bad, col_good = st.columns(2)
        with col_bad:
            st.markdown("#### ❌ Without evidence grounding")
            st.error(
                "**LLM Response:**\n\n"
                "> *'I recommend updating your macOS to resolve the battery issue. "
                "You're covered by warranty, so if the update doesn't help, Apple can assist.'*\n\n"
                "**What's missing:**\n"
                "- Which article justified the update recommendation?\n"
                "- How confident is the KB match? What if the article was about a different model?\n"
                "- Which warranty record was checked? Is it actually current?\n"
                "- Can we prove we weren't guessing?"
            )

        with col_good:
            st.markdown("#### ✅ With evidence grounding")
            st.success(
                "**DEC-001** (recommend update) grounded by:\n"
                "- EV-001: KB-2026-0412 match — confidence **0.95**\n"
                "- EV-003: ticket category=Battery — confidence **1.0**\n"
                "- EV-004: customer searched 'battery drain' — confidence **0.80**\n\n"
                "**Effective confidence: 0.80** (bottleneck = EV-004)\n\n"
                "Every claim is traceable to a real node. "
                "Auditors can check, contest, and improve each link."
            )

        st.markdown("---")
        st.markdown("### The Bottleneck Principle")
        st.info(
            "**A decision is only as confident as its weakest evidence.**\n\n"
            "```\neffective_confidence(decision) = min(confidence for ev in evidence)\n```\n\n"
            "This is conservative by design. If any evidence source is uncertain, "
            "the decision inherits that uncertainty — rather than averaging it away. "
            "PR-003 escalates to a human if effective confidence drops below 0.70."
        )

        bcol1, bcol2, bcol3 = st.columns(3)
        with bcol1:
            st.metric("EV-001 (KB match)", "0.95", help="High — inferred keyword match")
            st.metric("EV-003 (ticket)", "1.0", help="Authoritative — direct attribute")
            st.metric("EV-004 (web activity)", "0.80", help="Behavioral signal — weakest")
        with bcol2:
            st.metric("min(0.95, 1.0, 0.80)", "= **0.80**", delta="EV-004 is bottleneck", delta_color="off")
        with bcol3:
            st.metric("PR-003 threshold", "0.70", help="Escalate to human if below this")
            st.metric("DEC-001 clears threshold?", "✅ Yes (0.80 > 0.70)")

        st.markdown("---")
        st.markdown("### Source Type Taxonomy")
        st.markdown(
            "Not all evidence is equal. The graph encodes confidence tiers "
            "based on the nature of the source — making the reasoning transparent."
        )

        for stype, info in SOURCE_TYPE_INFO.items():
            with st.expander(
                f"{info['icon']} {info['label']} — confidence range: {info['confidence_range']}",
                expanded=False,
            ):
                st.markdown(f"**Why this confidence level:** {info['why']}")
                st.markdown(f"**Example in this scenario:** `{info['example']}`")
                st.markdown(
                    f'<div style="height:8px;width:100%;background:{info["color"]};'
                    f'border-radius:4px;margin-top:4px"></div>',
                    unsafe_allow_html=True,
                )

        st.markdown("---")
        st.markdown("### The Evidence Chain")
        st.markdown(
            "```\n"
            "Decision  ──GROUNDED_BY──►  Evidence  ──CITES──►  Domain Node\n"
            "DEC-001                      EV-001                KB-2026-0412  (KBArticle)\n"
            "DEC-001                      EV-003                T-7001        (SupportTicket)\n"
            "DEC-001                      EV-004                WEB-S001      (WebActivity)\n"
            "DEC-002   ──GROUNDED_BY──►  EV-002                W-C02XYZ      (Warranty)\n"
            "DEC-002   ──REQUIRED_BY───►  PR-002               (PolicyRule — obligation)\n"
            "```\n\n"
            "The `REQUIRED_BY` edge distinguishes **policy obligation** from **evidence inference** — "
            "critical for compliance: we must surface the warranty status for Gold tier customers "
            "regardless of evidence."
        )

    # ── Tab 2: Evidence Explorer ──────────────────────────────────────────────
    with tab_explorer:
        st.markdown("### F3: Evidence Explorer")
        st.markdown(
            "Select a decision to see its grounding evidence chain, "
            "source nodes, and confidence breakdown."
        )

        decisions = get_decisions_for_task(G, "AT-001")
        dec_labels = {d["id"]: d.get("label", d["id"]) for d in decisions}
        dec_choice = st.radio(
            "Select a decision:",
            list(dec_labels.keys()),
            format_func=lambda k: f"{k} — {dec_labels[k]}",
            horizontal=True,
            key="m04_dec_radio",
        )

        st.markdown("---")
        selected_dec = next((d for d in decisions if d["id"] == dec_choice), decisions[0])
        ev_nodes     = get_evidence_for_decision(G, dec_choice)
        eff_conf     = _whatif_confidence([ev["id"] for ev in ev_nodes], ev_nodes)
        meta         = DECISION_META.get(dec_choice, {})

        # Decision card
        st.markdown("#### Decision")
        st.markdown(
            _decision_card(selected_dec, effective_conf=eff_conf),
            unsafe_allow_html=True,
        )

        # Teaching story
        if meta.get("story"):
            st.markdown(
                f'<div style="padding:8px 12px;background:#EBF5FB;border-left:3px solid #2E86C1;'
                f'border-radius:0 6px 6px 0;font-size:13px;margin-bottom:12px">'
                f'📖 {meta["story"]}</div>',
                unsafe_allow_html=True,
            )

        st.markdown("---")

        # Evidence cards + domain sources
        if ev_nodes:
            st.markdown(f"#### Grounding Evidence ({len(ev_nodes)} node{'s' if len(ev_nodes)>1 else ''})")
            st.markdown(
                "Each evidence node **CITES** a domain node — the actual record that backs the claim."
            )
            for ev in ev_nodes:
                ev_col, src_col = st.columns([3, 2])
                with ev_col:
                    st.markdown(_evidence_card(ev, show_decisions=False), unsafe_allow_html=True)
                with src_col:
                    domain_src = get_domain_source_for_evidence(G, ev["id"])
                    if domain_src:
                        src_type  = domain_src.get("type", "")
                        src_color = NODE_COLORS.get(src_type, "#888")
                        src_props = domain_src.get("properties", {})
                        st.markdown(
                            f'<div style="border:1px solid {src_color};border-left:4px solid {src_color};'
                            f'border-radius:6px;padding:10px;background:#F8F9FA;margin-top:0">'
                            f'<div style="font-size:11px;color:#888;margin-bottom:2px">CITES →</div>'
                            f'<b style="font-size:12px">{domain_src.get("label","?")}</b>'
                            f'<br><span style="font-size:11px;color:#555">{domain_src["id"]}</span>'
                            f'<br><span style="background:{src_color};color:white;padding:1px 6px;'
                            f'border-radius:8px;font-size:10px;margin-top:4px;display:inline-block">'
                            f'{src_type}</span>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
        else:
            st.info("This decision has no GROUNDED_BY evidence edges — it is purely policy-driven.")

        # Policy obligation edges
        policy_ids = []
        for _, dst, attrs in G.out_edges(dec_choice, data=True):
            if attrs.get("relation") == "REQUIRED_BY":
                policy_ids.append(dst)
        if policy_ids:
            st.markdown("#### Policy Obligations (REQUIRED_BY)")
            for pid in policy_ids:
                pnode = G.nodes.get(pid, {})
                pprops = pnode.get("properties", {})
                color = OPERATIONAL_NODE_COLORS["PolicyRule"]
                st.markdown(
                    f'<div style="border:1px solid {color};border-left:4px solid {color};'
                    f'border-radius:6px;padding:10px 12px;background:#F4ECF7;margin-bottom:6px">'
                    f'<b>📋 {pnode.get("label", pid)}</b>'
                    f'<span style="font-size:11px;color:#888;margin-left:8px">{pid}</span><br>'
                    f'<span style="font-size:12px;color:#555">'
                    f'Condition: <code>{pprops.get("condition","?")}</code><br>'
                    f'Action: {pprops.get("action","?")}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        # Subgraph visualization
        st.markdown("---")
        st.markdown("#### Evidence Subgraph")
        st.caption("Decision → Evidence → Domain sources (and any REQUIRED_BY policy)")
        html = _build_evidence_subgraph(G, dec_choice)
        components.html(html, height=380, scrolling=False)

    # ── Tab 3: Confidence Waterfall ───────────────────────────────────────────
    with tab_waterfall:
        st.markdown("### Confidence Waterfall")
        st.markdown(
            "Each bar shows a decision's **effective confidence** — "
            "the minimum across its grounding evidence (bottleneck principle). "
            "The red dashed line is the PR-003 escalation threshold (0.70)."
        )

        fig = build_confidence_waterfall(G, "AT-001")
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")
        st.markdown("### What-If Simulator")
        st.markdown(
            "Toggle evidence nodes on or off to see how removing a source changes "
            "a decision's effective confidence."
        )

        decisions = get_decisions_for_task(G, "AT-001")
        dec_labels = {d["id"]: d.get("label", d["id"]) for d in decisions}
        wif_choice = st.selectbox(
            "Select a decision to simulate:",
            list(dec_labels.keys()),
            format_func=lambda k: f"{k} — {dec_labels[k]}",
            key="m04_wif_select",
        )

        ev_nodes_wif = get_evidence_for_decision(G, wif_choice)

        if not ev_nodes_wif:
            st.info("This decision has no evidence nodes to simulate.")
        else:
            ev_ids_all   = [ev["id"] for ev in ev_nodes_wif]
            ev_labels    = {ev["id"]: ev.get("label", ev["id"]) for ev in ev_nodes_wif}
            selected_evs = []

            st.markdown("**Select evidence nodes to include:**")
            ev_cols = st.columns(len(ev_nodes_wif))
            for i, ev in enumerate(ev_nodes_wif):
                ev_id  = ev["id"]
                props  = ev.get("properties", {})
                conf   = props.get("confidence", 0.0)
                with ev_cols[i]:
                    checked = st.checkbox(
                        f"{ev_id}",
                        value=True,
                        key=f"m04_wif_{wif_choice}_{ev_id}",
                    )
                    st.caption(
                        f"{SOURCE_TYPE_INFO.get(props.get('source_type',''),{}).get('icon','❓')} "
                        f"{int(conf*100)}%"
                    )
                    if checked:
                        selected_evs.append(ev_id)

            st.markdown("---")
            if not selected_evs:
                st.error(
                    "⚠️ **No evidence selected.** This decision would be completely ungrounded. "
                    "In a well-designed AKG, ungrounded decisions trigger PR-003 escalation."
                )
            else:
                eff = _whatif_confidence(selected_evs, ev_nodes_wif)
                color = confidence_color(eff)
                col_r1, col_r2 = st.columns(2)
                with col_r1:
                    st.markdown(
                        f'<div style="padding:12px;border:2px solid {color};border-radius:8px;'
                        f'text-align:center;background:#FAFAFA">'
                        f'<div style="font-size:13px;color:#555">Effective Confidence</div>'
                        f'<div style="font-size:32px;font-weight:bold;color:{color}">{int(eff*100)}%</div>'
                        f'<div style="font-size:12px;color:#888">min of {len(selected_evs)} selected evidence node(s)</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                with col_r2:
                    if eff < 0.70:
                        st.error(
                            f"**PR-003 would trigger!**\n\n"
                            f"Confidence {int(eff*100)}% < 70% threshold. "
                            f"Agent would escalate to a human."
                        )
                    elif eff < 0.90:
                        st.warning(
                            f"**Acceptable but not optimal.**\n\n"
                            f"Confidence {int(eff*100)}%. Decision proceeds but audit trail "
                            f"shows weaker grounding."
                        )
                    else:
                        st.success(
                            f"**High confidence.**\n\n"
                            f"Confidence {int(eff*100)}%. All selected evidence is strong."
                        )

                # Show which evidence is the bottleneck
                kept = [ev for ev in ev_nodes_wif if ev["id"] in selected_evs]
                bottleneck_ev = min(kept, key=lambda e: e.get("properties", {}).get("confidence", 1.0))
                bt_conf = bottleneck_ev.get("properties", {}).get("confidence", 0.0)
                st.markdown(
                    f'<div style="margin-top:8px;padding:6px 12px;background:#FDEBD0;'
                    f'border-radius:6px;font-size:12px">'
                    f'⚠️ <b>Bottleneck:</b> {bottleneck_ev.get("label", bottleneck_ev["id"])} '
                    f'({int(bt_conf*100)}%)</div>',
                    unsafe_allow_html=True,
                )

        st.markdown("---")
        st.markdown("### All Evidence Nodes — Confidence Summary")
        all_ev = get_evidence_for_task(G, "AT-001")
        for ev in sorted(all_ev, key=lambda e: e.get("properties", {}).get("confidence", 0), reverse=True):
            props = ev.get("properties", {})
            conf  = props.get("confidence", 0.0)
            st.markdown(
                confidence_bar_html(conf, label=f"{ev['id']}: {ev.get('label', ev['id'])}"),
                unsafe_allow_html=True,
            )

    # ── Tab 4: Code ───────────────────────────────────────────────────────────
    with tab_code:
        st.markdown("### Code: Evidence Grounding Patterns")
        st.markdown(
            "These are the actual functions powering this module — "
            "copy them into your own AKG implementation."
        )

        st.markdown("#### 1. Retrieve evidence for a decision")
        st.code(
            '''\
def get_evidence_for_decision(G: nx.DiGraph, decision_id: str) -> list[dict]:
    """Return all Evidence nodes that ground a Decision (via GROUNDED_BY edges)."""
    evidence = []
    for _, dst, attrs in G.out_edges(decision_id, data=True):
        if attrs.get("relation") == "GROUNDED_BY" and G.nodes[dst].get("type") == "Evidence":
            evidence.append({"id": dst, **G.nodes[dst]})
    return evidence

# Usage
ev = get_evidence_for_decision(G, "DEC-001")
# → [EV-001 (0.95), EV-003 (1.0), EV-004 (0.80)]
''',
            language="python",
        )

        st.markdown("#### 2. Follow the CITES edge to the domain source")
        st.code(
            '''\
def get_domain_source_for_evidence(G: nx.DiGraph, evidence_id: str) -> dict | None:
    """Return the domain node that an Evidence node CITES."""
    for _, dst, attrs in G.out_edges(evidence_id, data=True):
        if attrs.get("relation") == "CITES":
            return {"id": dst, **G.nodes[dst]}
    return None

# Usage
src = get_domain_source_for_evidence(G, "EV-001")
# → {"id": "KB-2026-0412", "type": "KBArticle", "label": "KB Article: macOS 15.3.1 ...", ...}
''',
            language="python",
        )

        st.markdown("#### 3. Compute effective confidence (bottleneck)")
        st.code(
            '''\
def compute_decision_confidence(G: nx.DiGraph, decision_id: str) -> float:
    """
    Compute the effective confidence of a Decision node.

    Strategy: minimum of all grounding Evidence confidence scores.
    A decision is only as strong as its weakest evidence.
    """
    evidence = get_evidence_for_decision(G, decision_id)
    if not evidence:
        return G.nodes[decision_id].get("properties", {}).get("confidence", 0.0)

    scores = [
        ev.get("properties", {}).get("confidence", 1.0)
        for ev in evidence
    ]
    return min(scores)  # conservative: bottlenecked by weakest source

# Example: DEC-001
# Evidence: EV-001 (0.95), EV-003 (1.0), EV-004 (0.80)
# → min(0.95, 1.0, 0.80) = 0.80
conf = compute_decision_confidence(G, "DEC-001")  # → 0.80
''',
            language="python",
        )

        st.markdown("#### 4. Full evidence grounding pipeline")
        st.code(
            '''\
def audit_decision(G: nx.DiGraph, decision_id: str) -> dict:
    """
    Full evidence audit for a single decision.
    Returns structured data for display or logging.
    """
    dec_node    = G.nodes.get(decision_id, {})
    evidence    = get_evidence_for_decision(G, decision_id)
    eff_conf    = compute_decision_confidence(G, decision_id)

    # Find the bottleneck
    bottleneck  = min(evidence, key=lambda e: e.get("properties",{}).get("confidence",1.0))
    bt_conf     = bottleneck.get("properties", {}).get("confidence", 0.0)

    # Follow CITES edges to domain sources
    sources = []
    for ev in evidence:
        src = get_domain_source_for_evidence(G, ev["id"])
        sources.append({
            "evidence_id":   ev["id"],
            "evidence_label": ev.get("label"),
            "confidence":    ev.get("properties", {}).get("confidence"),
            "domain_source": src["id"] if src else None,
            "domain_type":   src.get("type") if src else None,
        })

    return {
        "decision_id":       decision_id,
        "action":            dec_node.get("properties", {}).get("action"),
        "stored_confidence": dec_node.get("properties", {}).get("confidence"),
        "effective_confidence": eff_conf,
        "bottleneck_evidence": bottleneck.get("id"),
        "bottleneck_confidence": bt_conf,
        "evidence_chain":    sources,
        "escalation_needed": eff_conf < 0.70,  # PR-003 threshold
    }

# Example output for DEC-001:
# {
#   "decision_id": "DEC-001",
#   "action": "recommend_software_update",
#   "stored_confidence": 0.95,
#   "effective_confidence": 0.80,          # bottleneck applies
#   "bottleneck_evidence": "EV-004",
#   "bottleneck_confidence": 0.80,
#   "evidence_chain": [
#     {"evidence_id": "EV-001", "confidence": 0.95, "domain_source": "KB-2026-0412", ...},
#     {"evidence_id": "EV-003", "confidence": 1.0,  "domain_source": "T-7001", ...},
#     {"evidence_id": "EV-004", "confidence": 0.80, "domain_source": "WEB-S001", ...},
#   ],
#   "escalation_needed": False             # 0.80 > 0.70
# }
''',
            language="python",
        )

        st.markdown("#### 5. Distinguishing GROUNDED_BY vs REQUIRED_BY")
        st.code(
            '''\
# Evidence inference vs. policy obligation — two different edge types

def get_policy_obligations(G: nx.DiGraph, decision_id: str) -> list[str]:
    """Return policy IDs that REQUIRE this decision (not evidence-based)."""
    return [
        dst
        for _, dst, attrs in G.out_edges(decision_id, data=True)
        if attrs.get("relation") == "REQUIRED_BY"
    ]

# DEC-002 has BOTH:
# GROUNDED_BY → EV-002  (the warranty record proves AppleCare+ is active)
# REQUIRED_BY → PR-002  (Gold tier policy mandates proactive warranty disclosure)
#
# GROUNDED_BY = "the evidence supports this claim"
# REQUIRED_BY = "policy says we must say this regardless"
#
# Auditors can distinguish: was this an inference or an obligation?
''',
            language="python",
        )

    # ── Tab 5: Quiz ───────────────────────────────────────────────────────────
    with tab_quiz:
        st.markdown("### Quiz — Evidence Grounding")
        st.markdown("Test your understanding of Runtime Function 3.")

        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio(
                f"Answer {i+1}:",
                q["options"],
                index=None,
                key=f"m04_quiz_{i}",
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
