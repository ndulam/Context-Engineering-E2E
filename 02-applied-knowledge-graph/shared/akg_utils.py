"""
shared/akg_utils.py — higher-level AKG utilities for teaching demos

Sits above graph_utils.py. Provides:

  • compute_decision_confidence  — weighted confidence from evidence chain
  • build_audit_timeline         — chronological event list from an AgentTask
  • evaluate_policies            — which policy rules fire for a given input
  • confidence_bar_html          — inline HTML confidence bar for Streamlit
  • describe_cross_layer_edges   — human-readable explanation of bridging edges
  • build_two_layer_diagram      — Plotly figure showing domain vs operational layers
  • build_runtime_functions_fig  — Plotly overview of 6 runtime functions
"""

import plotly.graph_objects as go
import plotly.express as px
import networkx as nx

from shared.styles import (
    RUNTIME_FUNCTIONS,
    DOMAIN_NODE_COLORS,
    OPERATIONAL_NODE_COLORS,
    DOMAIN_TYPES,
    OPERATIONAL_TYPES,
    MODULE_INFO,
)
from shared.graph_utils import (
    get_evidence_for_decision,
    get_audit_trail,
    load_policies,
)


# ── Confidence calculations ───────────────────────────────────────────────────

def compute_decision_confidence(
    G: nx.DiGraph,
    decision_id: str,
) -> float:
    """
    Compute the effective confidence of a Decision node.

    Strategy: minimum of all grounding Evidence confidence scores.
    A decision is only as strong as its weakest evidence.
    Returns the decision's own confidence if no evidence is found.
    """
    evidence = get_evidence_for_decision(G, decision_id)
    if not evidence:
        return G.nodes[decision_id].get("properties", {}).get("confidence", 0.0)

    scores = [
        ev.get("properties", {}).get("confidence", 1.0)
        for ev in evidence
    ]
    return min(scores)  # conservative: bottlenecked by weakest source


def compute_task_max_confidence(G: nx.DiGraph, task_id: str) -> float:
    """
    Return the maximum decision confidence in an AgentTask.
    Used for policy PR-003 (escalate if max < 0.70).
    """
    trail = get_audit_trail(G, task_id)
    if not trail["decisions"]:
        return 0.0
    return max(
        d.get("properties", {}).get("confidence", 0.0)
        for d in trail["decisions"]
    )


def confidence_color(score: float) -> str:
    """Map a 0–1 confidence score to a hex colour."""
    if score >= 0.90:
        return "#27AE60"    # green
    elif score >= 0.75:
        return "#F39C12"    # amber
    elif score >= 0.60:
        return "#E67E22"    # orange
    else:
        return "#E74C3C"    # red


def confidence_bar_html(score: float, label: str = "") -> str:
    """Return an HTML confidence bar for use in st.markdown(..., unsafe_allow_html=True)."""
    pct   = int(score * 100)
    color = confidence_color(score)
    text  = f"{label} — {pct}%" if label else f"{pct}%"
    return (
        f'<div style="margin:6px 0">'
        f'<span style="font-size:12px;color:#555">{text}</span>'
        f'<div class="confidence-bar-wrap">'
        f'<div class="confidence-bar" style="width:{pct}%;background:{color}"></div>'
        f'</div></div>'
    )


# ── Audit timeline ────────────────────────────────────────────────────────────

def build_audit_timeline(G: nx.DiGraph, task_id: str) -> list[dict]:
    """
    Build a chronological event list for an AgentTask, suitable for display.

    Each event dict has:
        step      int          — display order
        icon      str          — emoji
        event     str          — short description
        detail    str          — longer explanation
        node_id   str          — graph node ID involved
        node_type str
        timestamp str | None
    """
    trail = get_audit_trail(G, task_id)
    events = []

    # Step 0 — Task created
    task_props = trail["task"].get("properties", {})
    events.append({
        "step":      0,
        "icon":      "🚀",
        "event":     f"Task started: {trail['task'].get('label', task_id)}",
        "detail":    f"Trigger: {task_props.get('trigger', 'unknown')} | Model: {task_props.get('model', '?')}",
        "node_id":   task_id,
        "node_type": "AgentTask",
        "timestamp": task_props.get("started"),
    })

    # Step 1 — Policies applied
    for policy in trail["policies"]:
        p = policy.get("properties", {})
        events.append({
            "step":      1,
            "icon":      "📋",
            "event":     f"Policy matched: {policy.get('label', '')}",
            "detail":    f"Condition: {p.get('condition','?')} → Tool sequence: {p.get('tool_sequence', p.get('required_actions','?'))}",
            "node_id":   policy["id"],
            "node_type": "PolicyRule",
            "timestamp": task_props.get("started"),
        })

    # Step 2 — Evidence gathered (ordered by retrieved_at)
    ev_sorted = sorted(
        trail["evidence"],
        key=lambda e: e.get("properties", {}).get("retrieved_at", ""),
    )
    for ev in ev_sorted:
        p = ev.get("properties", {})
        src = ev.get("domain_source")
        src_label = src.get("label", p.get("source_id", "?")) if src else p.get("source_id", "?")
        events.append({
            "step":      2,
            "icon":      "🔍",
            "event":     f"Evidence gathered: {ev.get('label', '')}",
            "detail":    f"Tool: {p.get('tool_used','?')} | Source: {src_label} | Confidence: {p.get('confidence','?')}",
            "node_id":   ev["id"],
            "node_type": "Evidence",
            "timestamp": p.get("retrieved_at"),
        })

    # Step 3 — Decisions made (ordered by made_at)
    dec_sorted = sorted(
        trail["decisions"],
        key=lambda d: d.get("properties", {}).get("made_at", ""),
    )
    for dec in dec_sorted:
        p = dec.get("properties", {})
        ev_ids = [e["id"] for e in dec.get("grounded_by", [])]
        events.append({
            "step":      3,
            "icon":      "⚡",
            "event":     f"Decision: {dec.get('label', '')}",
            "detail":    f"Action: {p.get('action','?')} | Confidence: {p.get('confidence','?')} | Grounded by: {', '.join(ev_ids) or 'none'}",
            "node_id":   dec["id"],
            "node_type": "Decision",
            "timestamp": p.get("made_at"),
        })

    # Step 4 — Memory used
    for mem in trail["memory_used"]:
        p = mem.get("properties", {})
        events.append({
            "step":      4,
            "icon":      "🧩",
            "event":     f"Memory recalled: {mem.get('label', '')}",
            "detail":    f"Relevance: {p.get('relevance_score','?')} | {p.get('content','')[:80]}...",
            "node_id":   mem["id"],
            "node_type": "MemorySlot",
            "timestamp": task_props.get("started"),
        })

    # Step 5 — Memory stored
    for mem in trail["memory_stored"]:
        p = mem.get("properties", {})
        events.append({
            "step":      5,
            "icon":      "💾",
            "event":     f"Memory stored: {mem.get('label', '')}",
            "detail":    f"Expires: {p.get('expires', 'never')} | {p.get('content','')[:80]}...",
            "node_id":   mem["id"],
            "node_type": "MemorySlot",
            "timestamp": task_props.get("completed"),
        })

    # Step 6 — Task resolved
    events.append({
        "step":      6,
        "icon":      "✅",
        "event":     f"Task completed: status → {task_props.get('status','?')}",
        "detail":    f"Duration: {task_props.get('duration_seconds','?')}s | Tools called: {', '.join(task_props.get('tools_called',[]))}",
        "node_id":   task_id,
        "node_type": "AgentTask",
        "timestamp": task_props.get("completed"),
    })

    return events


# ── Policy evaluation ─────────────────────────────────────────────────────────

def evaluate_policies(
    ticket_category: str,
    customer_tier: str,
    max_confidence: float = 1.0,
) -> list[dict]:
    """
    Evaluate which policy rules fire for the given inputs.
    Returns a list of matching rule dicts from policies.json.

    This is a simplified interpreter — real production systems would use
    a proper rule engine. Good enough for teaching purposes.
    """
    data  = load_policies()
    rules = data.get("rules", [])
    fired = []

    for rule in rules:
        cond = rule.get("condition", {})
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

        # Check AND sub-condition if present
        if match and "AND" in cond:
            sub   = cond["AND"]
            sf    = sub.get("field", "")
            so    = sub.get("operator", "")
            sv    = sub.get("value")
            if sf == "product.type" and so == "equals":
                match = (sv == "MacBook")   # always true in our domain

        if match:
            fired.append(rule)

    return fired


def get_tool_sequence_for_scenario(
    ticket_category: str,
    customer_tier: str,
) -> list[str]:
    """
    Return the merged, deduplicated tool sequence for a given scenario
    based on all fired policies.

    Strategy:
      1. Apply base sequences from rules with 'tool_sequence' (lowest priority
         number = most specific = defines the base order).
      2. Append supplementary tools from rules with 'tool_sequence_addition'.
    """
    fired = evaluate_policies(ticket_category, customer_tier)
    tools: list[str] = []

    # Pass 1: base sequences (ordered lowest priority-number first = most specific first)
    for rule in sorted(fired, key=lambda r: r.get("priority", 99)):
        for t in rule.get("tool_sequence", []):
            if t not in tools:
                tools.append(t)

    # Pass 2: supplementary tools added by secondary rules
    for rule in sorted(fired, key=lambda r: r.get("priority", 99)):
        for t in rule.get("tool_sequence_addition", []):
            if t not in tools:
                tools.append(t)

    return tools


# ── Plotly diagrams ───────────────────────────────────────────────────────────

def build_two_layer_diagram() -> go.Figure:
    """
    Plotly figure illustrating the two-layer AKG model:
    Domain layer (bottom) + Operational layer (top), with node types in each.
    """
    fig = go.Figure()

    # Domain layer band
    fig.add_shape(
        type="rect", x0=0, x1=10, y0=0, y1=2.2,
        fillcolor="#D6EAF8", line=dict(color="#2471A3", width=2),
        layer="below",
    )
    fig.add_annotation(
        x=0.3, y=2.0, text="<b>Domain Layer</b>", showarrow=False,
        font=dict(size=13, color="#1A5276"), xanchor="left",
    )

    # Operational layer band
    fig.add_shape(
        type="rect", x0=0, x1=10, y0=2.5, y1=4.7,
        fillcolor="#FDEBD0", line=dict(color="#E67E22", width=2),
        layer="below",
    )
    fig.add_annotation(
        x=0.3, y=4.5, text="<b>Operational Layer</b>", showarrow=False,
        font=dict(size=13, color="#784212"), xanchor="left",
    )

    # Domain nodes
    domain_nodes = [
        ("Customer",      1.0, 1.1, DOMAIN_NODE_COLORS["Customer"]),
        ("Product",       2.5, 1.1, DOMAIN_NODE_COLORS["Product"]),
        ("Order",         4.0, 1.1, DOMAIN_NODE_COLORS["Order"]),
        ("Warranty",      5.5, 1.1, DOMAIN_NODE_COLORS["Warranty"]),
        ("SupportTicket", 7.0, 1.1, DOMAIN_NODE_COLORS["SupportTicket"]),
        ("KBArticle",     8.5, 1.1, DOMAIN_NODE_COLORS["KBArticle"]),
    ]
    for label, x, y, color in domain_nodes:
        fig.add_trace(go.Scatter(
            x=[x], y=[y], mode="markers+text",
            marker=dict(size=28, color=color, line=dict(color="white", width=2)),
            text=[label], textposition="bottom center",
            textfont=dict(size=10, color="#1A5276"),
            showlegend=False, hoverinfo="text",
            hovertext=f"Domain: {label}",
        ))

    # Operational nodes
    op_nodes = [
        ("AgentTask",  1.5, 3.6, OPERATIONAL_NODE_COLORS["AgentTask"],  "diamond"),
        ("Evidence",   3.3, 3.6, OPERATIONAL_NODE_COLORS["Evidence"],   "diamond"),
        ("Decision",   5.1, 3.6, OPERATIONAL_NODE_COLORS["Decision"],   "diamond"),
        ("PolicyRule", 6.9, 3.6, OPERATIONAL_NODE_COLORS["PolicyRule"], "diamond"),
        ("MemorySlot", 8.7, 3.6, OPERATIONAL_NODE_COLORS["MemorySlot"], "diamond"),
    ]
    for label, x, y, color, _ in op_nodes:
        fig.add_trace(go.Scatter(
            x=[x], y=[y], mode="markers+text",
            marker=dict(size=28, color=color, symbol="diamond",
                        line=dict(color="white", width=2)),
            text=[label], textposition="bottom center",
            textfont=dict(size=10, color="#784212"),
            showlegend=False, hoverinfo="text",
            hovertext=f"Operational: {label}",
        ))

    # Cross-layer bridge arrow (Evidence → SupportTicket example)
    fig.add_annotation(
        x=3.3, y=2.5, ax=7.0, ay=2.2,
        xref="x", yref="y", axref="x", ayref="y",
        text="CITES", showarrow=True,
        arrowhead=2, arrowsize=1.2, arrowwidth=2, arrowcolor="#85C1E9",
        font=dict(size=9, color="#85C1E9"),
    )

    fig.update_layout(
        title=dict(
            text="The Applied KG — Two-Layer Model",
            font=dict(size=16, color="#2C3E50"), x=0.5,
        ),
        xaxis=dict(visible=False, range=[-0.2, 10.5]),
        yaxis=dict(visible=False, range=[-0.5, 5.3]),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=380,
        margin=dict(l=10, r=10, t=50, b=10),
    )
    return fig


def build_runtime_functions_fig(highlight_function: int | None = None) -> go.Figure:
    """
    Horizontal bar chart showing the 6 AKG runtime functions.
    Optionally highlights one function (dims the others).
    """
    functions = list(RUNTIME_FUNCTIONS.items())

    fig = go.Figure()
    for fn_num, info in functions:
        opacity = 1.0 if (highlight_function is None or highlight_function == fn_num) else 0.3
        fig.add_trace(go.Bar(
            x=[1],
            y=[info["name"]],
            orientation="h",
            marker=dict(color=info["color"], opacity=opacity,
                        line=dict(color="white", width=1)),
            text=f"{info['emoji']} F{fn_num}: {info['name']} — {info['tagline']}",
            textposition="inside",
            insidetextanchor="middle",
            hovertemplate=(
                f"<b>Function {fn_num}: {info['name']}</b><br>"
                f"{info['tagline']}<br>"
                f"<i>\"{info['article_quote']}\"</i><extra></extra>"
            ),
            showlegend=False,
        ))

    fig.update_layout(
        title=dict(text="6 Runtime Functions of an Applied KG",
                   font=dict(size=15, color="#2C3E50"), x=0.5),
        xaxis=dict(visible=False, range=[0, 1.3]),
        yaxis=dict(autorange="reversed"),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=300,
        margin=dict(l=10, r=10, t=45, b=10),
        font=dict(color="white", size=12),
        bargap=0.15,
    )
    return fig


def build_confidence_waterfall(G: nx.DiGraph, task_id: str) -> go.Figure:
    """
    Waterfall-style bar chart showing confidence scores for each Decision
    in an AgentTask, with the bottleneck evidence annotated.
    """
    from shared.graph_utils import get_audit_trail
    trail = get_audit_trail(G, task_id)

    labels, values, colors, texts = [], [], [], []
    for dec in trail["decisions"]:
        p   = dec.get("properties", {})
        ev  = get_evidence_for_decision(G, dec["id"])
        conf = p.get("confidence", 0.0)
        if ev:
            min_ev = min(ev, key=lambda e: e.get("properties", {}).get("confidence", 1.0))
            bottleneck = min_ev.get("label", "?")
            conf = min_ev.get("properties", {}).get("confidence", conf)
        else:
            bottleneck = "no evidence"

        labels.append(dec.get("label", dec["id"]))
        values.append(conf)
        colors.append(confidence_color(conf))
        texts.append(f"{int(conf*100)}%<br><i>{bottleneck}</i>")

    fig = go.Figure(go.Bar(
        x=labels, y=values,
        marker_color=colors,
        text=texts, textposition="inside",
        hovertemplate="%{x}<br>Confidence: %{y:.0%}<extra></extra>",
    ))
    fig.add_hline(y=0.70, line_dash="dash", line_color="#E74C3C",
                  annotation_text="Escalation threshold (PR-003: < 0.70)",
                  annotation_position="top right")
    fig.update_layout(
        title=dict(text="Decision Confidence by Grounding Evidence",
                   font=dict(size=14), x=0.5),
        yaxis=dict(range=[0, 1.05], tickformat=".0%", title="Confidence"),
        xaxis=dict(title="Decision"),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=280,
        margin=dict(l=10, r=10, t=45, b=60),
        font=dict(size=12),
    )
    return fig
