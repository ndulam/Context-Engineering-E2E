"""
m03 — State Management & Memory Structure
==========================================
Runtime Functions 1 & 2.

Function 1 — State Management:
  AgentTask node makes task state explicit and queryable.
  Compare to: state buried in a system prompt → lost after session, unqueryable.

Function 2 — Memory Structure:
  MemorySlot nodes store selective, structured, expiring memory.
  Compare to: flat chat history → growing string, no expiry, no relevance, not queryable.

Scenario: AT-001 resolves Sanjeev's battery complaint (T-7001).
  READ before run:  MEM-001 (customer profile), MEM-002 (return window)
  WRITE after run:  MEM-003 (interaction outcome — for future sessions)
"""

import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go
from datetime import date

from shared.styles import (
    css, MODULE_INFO,
    OPERATIONAL_NODE_COLORS, DOMAIN_NODE_COLORS, NODE_COLORS,
)
from shared.graph_utils import (
    build_nx_graph, build_pyvis,
    get_nodes_by_type, get_memory_for_customer, get_audit_trail,
    filter_graph,
)

_INFO = MODULE_INFO[3]

# ── Task state simulation data ─────────────────────────────────────────────────
# Each state shows what AT-001 looks like and what external systems can observe.
TASK_STATES = {
    "PENDING": {
        "color":       "#95A5A6",
        "icon":        "⏳",
        "description": "Task created, not yet started. Awaiting agent pickup.",
        "props": {
            "status":           "PENDING",
            "started":          "—",
            "completed":        "—",
            "duration_seconds": "—",
            "tools_called":     "[]",
        },
        "what_monitor_sees": "1 task in PENDING state for T-7001. No agent assigned yet.",
        "what_recovers":     "Nothing to recover — run hasn't started.",
        "duplicate_guard":   "Another agent sees AT-001 = PENDING → waits or takes over.",
    },
    "IN_PROGRESS": {
        "color":       "#E67E22",
        "icon":        "🔄",
        "description": "Agent actively working. Tools being called, evidence being gathered.",
        "props": {
            "status":           "IN_PROGRESS",
            "started":          "2026-05-22T10:15:00",
            "completed":        "—",
            "duration_seconds": "running…",
            "tools_called":     "['CustomerLookup', 'KBSearch']",
        },
        "what_monitor_sees": "AT-001 = IN_PROGRESS. SLA: 24h. Running for ~45s. 2 tools called so far.",
        "what_recovers":     "EV-001, EV-003 already gathered → resume from WarrantyCheck.",
        "duplicate_guard":   "Another agent sees AT-001 = IN_PROGRESS → skips T-7001 (already handled).",
    },
    "RESOLVED": {
        "color":       "#27AE60",
        "icon":        "✅",
        "description": "Task completed successfully. MEM-003 stored for future runs.",
        "props": {
            "status":           "RESOLVED",
            "started":          "2026-05-22T10:15:00",
            "completed":        "2026-05-22T10:16:45",
            "duration_seconds": 105,
            "tools_called":     "['CustomerLookup', 'KBSearch', 'WarrantyCheck']",
        },
        "what_monitor_sees": "AT-001 = RESOLVED in 105s. 3 decisions made. Ticket T-7001 closed.",
        "what_recovers":     "Nothing — run complete. Audit trail fully queryable.",
        "duplicate_guard":   "Another agent sees AT-001 = RESOLVED → won't re-run.",
    },
    "ESCALATED": {
        "color":       "#E74C3C",
        "icon":        "🚨",
        "description": "PR-003 fired: max confidence < 0.70. Routed to human agent.",
        "props": {
            "status":           "ESCALATED",
            "started":          "2026-05-22T10:15:00",
            "completed":        "2026-05-22T10:15:55",
            "duration_seconds": 55,
            "tools_called":     "['CustomerLookup']",
        },
        "what_monitor_sees": "AT-001 = ESCALATED. Human queue: 1 new case. SLA clock continues.",
        "what_recovers":     "Human agent inherits all gathered Evidence → no cold start.",
        "duplicate_guard":   "Another agent sees AT-001 = ESCALATED → routes to same human queue.",
    },
}

# ── Flat memory comparison ─────────────────────────────────────────────────────
FLAT_MEMORY_TEXT = (
    "Sanjeev Mohan (C-12345) is a Gold tier customer since 2019. LTV $8,750. "
    "Proactive service policy applies. Sanjeev purchased MBA 13\" M5 on 2026-05-17 "
    "(Order #99887). Return window open until 2026-05-31. Ticket T-7001 "
    "(Battery, 2026-05-22) resolved by recommending macOS 15.3.2 update. "
    "Issue was KB-2026-0412. If customer contacts again about same issue, "
    "check if update was applied first."
)

# ── Quiz ───────────────────────────────────────────────────────────────────────
QUIZ = [
    {
        "q": "An agent crashes mid-run while resolving Ticket T-7001. With AgentTask state management, what can the recovery system do that it CANNOT do with prompt-based state?",
        "options": [
            "Restart the entire run from scratch — same as prompt-based",
            "Check which Evidence nodes were already gathered and resume from the next tool call",
            "Delete the ticket and ask the customer to resubmit",
            "Nothing — crashes always require a full restart",
        ],
        "answer": "Check which Evidence nodes were already gathered and resume from the next tool call",
        "explanation": "AT-001 in IN_PROGRESS state still has EV-001, EV-002 already linked via GATHERED edges. The recovery agent queries 'what did AT-001 gather?' and resumes from WarrantyCheck — skipping the two tools already run. Prompt-based state: everything is gone.",
    },
    {
        "q": "MEM-002 has expires='2026-05-31'. What happens when Sanjeev contacts support on 2026-06-01?",
        "options": [
            "The agent crashes because the memory is invalid",
            "The agent ignores all of Sanjeev's memory slots",
            "The agent correctly does NOT mention the return window — it expired with the deadline",
            "The agent still mentions the return window — expiry is just a hint",
        ],
        "answer": "The agent correctly does NOT mention the return window — it expired with the deadline",
        "explanation": "MEM-002.expires='2026-05-31' means on 2026-06-01, a query filtering for active memories (expires IS NULL OR expires > today) will not return MEM-002. The agent avoids telling Sanjeev he can return the device when he can no longer do so. Flat text summaries can't enforce this — the stale information stays and misleads.",
    },
    {
        "q": "Which MemorySlot was WRITTEN by AT-001 (stored after the run), and what is its purpose?",
        "options": [
            "MEM-001 — stores Sanjeev's Gold tier status",
            "MEM-002 — stores the return window deadline",
            "MEM-003 — records how T-7001 was resolved so future agents don't repeat troubleshooting",
            "All three were written by AT-001",
        ],
        "answer": "MEM-003 — records how T-7001 was resolved so future agents don't repeat troubleshooting",
        "explanation": "MEM-001 and MEM-002 were READ (USED_MEMORY) at the start of the run — they pre-existed. MEM-003 was STORED_MEMORY at 10:16:50, after the run completed. Its content: 'If customer contacts again about same issue, check if update was applied first.' — an instruction for the NEXT agent session.",
    },
]


# ── Plotly state machine diagram ───────────────────────────────────────────────

def build_state_machine_fig(active_state: str = "RESOLVED") -> go.Figure:
    states = {
        "PENDING":     (1.0, 3.0, "#95A5A6"),
        "IN_PROGRESS": (3.0, 3.0, "#E67E22"),
        "RESOLVED":    (5.5, 3.8, "#27AE60"),
        "ESCALATED":   (5.5, 2.2, "#E74C3C"),
    }
    transitions = [
        ("PENDING", "IN_PROGRESS", "agent picks up"),
        ("IN_PROGRESS", "RESOLVED", "all decisions made\n(confidence ≥ 0.70)"),
        ("IN_PROGRESS", "ESCALATED", "PR-003 fires\n(confidence < 0.70)"),
    ]

    fig = go.Figure()

    # Draw edges first (behind nodes)
    for src, dst, label in transitions:
        x0, y0, _ = states[src]
        x1, y1, _ = states[dst]
        fig.add_annotation(
            x=x1, y=y1, ax=x0, ay=y0,
            xref="x", yref="y", axref="x", ayref="y",
            showarrow=True, arrowhead=2, arrowsize=1.2,
            arrowwidth=2, arrowcolor="#666",
            text=label,
            font=dict(size=10, color="#555"),
            bgcolor="rgba(255,255,255,0.8)",
        )

    # Draw state nodes
    for state_name, (x, y, color) in states.items():
        is_active = (state_name == active_state)
        size      = 52 if is_active else 40
        border    = "#FFD700" if is_active else "white"
        bwidth    = 4 if is_active else 2
        fig.add_trace(go.Scatter(
            x=[x], y=[y],
            mode="markers+text",
            marker=dict(
                size=size, color=color,
                line=dict(color=border, width=bwidth),
                symbol="circle",
            ),
            text=[state_name],
            textposition="bottom center",
            textfont=dict(
                size=12, color=color,
                family="monospace",
            ),
            showlegend=False,
            hoverinfo="text",
            hovertext=TASK_STATES[state_name]["description"],
        ))

    fig.update_layout(
        title=dict(
            text="AgentTask State Machine — AT-001",
            font=dict(size=14, color="#2C3E50"), x=0.5,
        ),
        xaxis=dict(visible=False, range=[0, 7]),
        yaxis=dict(visible=False, range=[1.0, 4.5]),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=260,
        margin=dict(l=20, r=20, t=45, b=20),
    )
    return fig


# ── Memory slot card HTML ──────────────────────────────────────────────────────

def _memory_card(mem: dict, role: str, today: date = date(2026, 5, 28)) -> str:
    """
    Render a MemorySlot as a styled HTML card.
    role: 'used' (read before run) | 'stored' (written after run)
    """
    props = mem.get("properties", {})
    mem_id = mem.get("id", "")
    label  = mem.get("label", mem_id)
    color  = OPERATIONAL_NODE_COLORS["MemorySlot"]

    # Expiry status
    expires = props.get("expires")
    if expires is None:
        expiry_html = '<span style="color:#27AE60;font-size:11px">expires: never</span>'
    else:
        exp_date = date.fromisoformat(str(expires))
        expired  = exp_date < today
        days     = (exp_date - today).days
        if expired:
            expiry_html = f'<span style="color:#E74C3C;font-size:11px">⚠ EXPIRED {expires}</span>'
        elif days <= 7:
            expiry_html = f'<span style="color:#E67E22;font-size:11px">expires {expires} ({days}d)</span>'
        else:
            expiry_html = f'<span style="color:#F39C12;font-size:11px">expires {expires}</span>'

    # Relevance bar
    rel   = props.get("relevance_score", 0)
    rel_w = int(rel * 100)
    rel_color = "#27AE60" if rel >= 0.9 else "#F39C12" if rel >= 0.75 else "#E74C3C"

    # Role badge
    role_bg  = "#2471A3" if role == "used" else "#8E44AD"
    role_txt = "READ before run" if role == "used" else "WRITTEN after run"

    note = props.get("_teaching_note", "")

    return f"""
<div style="border:2px solid {color};border-radius:10px;padding:14px;margin:8px 0;background:#FFF8F6">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
    <span style="font-weight:bold;color:{color}">◆ {mem_id}</span>
    <span style="background:{role_bg};color:white;padding:2px 9px;border-radius:8px;font-size:11px">{role_txt}</span>
  </div>
  <div style="font-size:13px;color:#2C3E50;margin-bottom:8px;line-height:1.5">{props.get('content','')}</div>
  <div style="font-size:11px;color:#888;margin-bottom:6px">
    source: <b>{props.get('source','?')}</b> &nbsp;·&nbsp;
    created: <b>{props.get('created','?')}</b> &nbsp;·&nbsp;
    {expiry_html}
  </div>
  <div style="margin-bottom:4px;font-size:11px;color:#555">
    relevance: {rel_w}%
    <div style="background:#eee;border-radius:4px;height:8px;width:100%;margin-top:2px">
      <div style="width:{rel_w}%;height:8px;border-radius:4px;background:{rel_color}"></div>
    </div>
  </div>
  {"<div class='teaching-note' style='margin-top:8px;font-size:12px'>💡 " + note + "</div>" if note else ""}
</div>"""


# ── Main render ────────────────────────────────────────────────────────────────

def render():
    st.markdown(css(), unsafe_allow_html=True)
    color = _INFO["color"]
    st.markdown(
        f'<div class="module-banner" style="background:{color}">'
        f'{_INFO["emoji"]} Module 3 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    G = build_nx_graph(include_operational=True)
    trail = get_audit_trail(G, "AT-001")

    tab_concept, tab_state, tab_memory, tab_code, tab_quiz = st.tabs(
        ["Concept", "F1: State Management", "F2: Memory Structure", "Code", "Quiz"]
    )

    # ── Tab 1: Concept ─────────────────────────────────────────────────────────
    with tab_concept:
        col1, col2 = st.columns(2)

        with col1:
            st.markdown(
                f'<div class="function-card" style="border-color:'
                f'{OPERATIONAL_NODE_COLORS["AgentTask"]};'
                f'background:{OPERATIONAL_NODE_COLORS["AgentTask"]}15">'
                f'<div style="font-size:22px">⚙️</div>'
                f'<div style="font-weight:bold;font-size:16px;color:'
                f'{OPERATIONAL_NODE_COLORS["AgentTask"]}">Function 1: State Management</div>'
                f'<div style="font-size:13px;margin:8px 0">'
                f'Task state lives in the graph — not in a prompt.'
                f'</div>'
                f'<div style="font-size:12px;color:#555">'
                f'Node type: <code>AgentTask</code> &nbsp;·&nbsp; '
                f'Key property: <code>status</code>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
            st.markdown("""
**Without state management:**
- State lives in the system prompt: *"You are resolving T-7001…"*
- Agent crashes → state is gone. Full restart required.
- Two agents can both start working on T-7001 simultaneously.
- No monitoring: can't ask "what is the agent doing right now?"
- No audit: after the session ends, nothing remains.

**With AgentTask:**
- `AT-001.status = IN_PROGRESS` is queryable from any system.
- Crash recovery: Evidence nodes already gathered are still in the graph.
- Duplicate guard: new agent checks status before starting.
- Live monitoring: query all `status=IN_PROGRESS` tasks in real time.
""")

        with col2:
            st.markdown(
                f'<div class="function-card" style="border-color:'
                f'{OPERATIONAL_NODE_COLORS["MemorySlot"]};'
                f'background:{OPERATIONAL_NODE_COLORS["MemorySlot"]}15">'
                f'<div style="font-size:22px">🧩</div>'
                f'<div style="font-weight:bold;font-size:16px;color:'
                f'{OPERATIONAL_NODE_COLORS["MemorySlot"]}">Function 2: Memory Structure</div>'
                f'<div style="font-size:13px;margin:8px 0">'
                f'Selective, connected, typed memory — not a flat chat log.'
                f'</div>'
                f'<div style="font-size:12px;color:#555">'
                f'Node type: <code>MemorySlot</code> &nbsp;·&nbsp; '
                f'Key properties: <code>relevance_score</code>, <code>expires</code>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
            st.markdown("""
**Without memory structure:**
- Memories accumulate in a growing text blob.
- Stale info stays forever — no expiry.
- Can't query: "what do we know about this customer?"
- Not connected to domain entities.
- Can't rank by relevance — everything is equally weighted.

**With MemorySlot:**
- Each memory is a typed, queryable node.
- `expires` field removes stale info automatically.
- `relevance_score` lets the agent prioritise what to include in context.
- `ABOUT` edges connect memory to the customer, order, or ticket it describes.
- Persists across sessions — future agents benefit from prior runs.
""")

        st.markdown("---")
        st.markdown("### The read/write lifecycle in our scenario")
        st.markdown("""
AT-001's memory lifecycle shows both functions working together:
""")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(
                '<div class="audit-step"><b>Before run</b><br>'
                'Agent reads: <code>MEM-001</code>, <code>MEM-002</code><br>'
                'Relation: <code>USED_MEMORY</code><br>'
                'Why: know the customer context before acting</div>',
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                '<div class="audit-step"><b>During run</b><br>'
                '<code>AT-001.status</code>: PENDING → IN_PROGRESS<br>'
                'Evidence gathered, decisions made<br>'
                'State queryable at every moment</div>',
                unsafe_allow_html=True,
            )
        with c3:
            st.markdown(
                '<div class="audit-step"><b>After run</b><br>'
                '<code>AT-001.status</code>: → RESOLVED<br>'
                'Agent writes: <code>MEM-003</code><br>'
                'Relation: <code>STORED_MEMORY</code><br>'
                'Why: inform future agent sessions</div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            '<div class="breaks-box">⚠️ <b>What breaks without these two functions?</b><br>'
            'Every agent run is stateless and amnesiac. Sanjeev calls back about the same '
            'battery issue next week — the agent starts from scratch, asks the same questions, '
            'runs the same tools. At scale: thousands of redundant tool calls per day, customers '
            'repeating themselves every session, and no audit trail if something goes wrong.</div>',
            unsafe_allow_html=True,
        )

    # ── Tab 2: State Management ────────────────────────────────────────────────
    with tab_state:
        st.markdown("### Function 1: State Management — AgentTask lifecycle")

        col_sel, col_desc = st.columns([1, 2])
        with col_sel:
            state_choice = st.radio(
                "Simulate task state",
                list(TASK_STATES.keys()),
                index=2,   # default: RESOLVED
                key="m03_state",
            )

        state_data = TASK_STATES[state_choice]
        with col_desc:
            st.markdown(
                f'<div style="border-left:5px solid {state_data["color"]};'
                f'padding:10px 16px;border-radius:0 8px 8px 0;'
                f'background:{state_data["color"]}18">'
                f'<span style="font-size:22px">{state_data["icon"]}</span> '
                f'<b style="color:{state_data["color"]}">{state_choice}</b><br>'
                f'<span style="font-size:13px">{state_data["description"]}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

        # State machine diagram
        fig = build_state_machine_fig(active_state=state_choice)
        st.plotly_chart(fig, use_container_width=True)

        # Properties panel + what external systems see
        st.markdown("#### AT-001 node properties at this state")
        c_props, c_systems = st.columns(2)

        with c_props:
            props = state_data["props"]
            st.markdown(
                '<div style="font-family:monospace;font-size:12px;'
                'background:#1a1a2e;color:#c9d1d9;border-radius:8px;padding:14px">'
                + "".join(
                    f'<div><span style="color:#79c0ff">{k}</span>: '
                    f'<span style="color:#a5d6ff">{v}</span></div>'
                    for k, v in props.items()
                )
                + '</div>',
                unsafe_allow_html=True,
            )

        with c_systems:
            st.markdown("**What external systems can observe:**")
            st.info(f"📊 Monitoring: {state_data['what_monitor_sees']}")
            st.success(f"🔄 Crash recovery: {state_data['what_recovers']}")
            st.warning(f"🔒 Duplicate guard: {state_data['duplicate_guard']}")

        # Focused subgraph: AgentTask + immediate connections
        st.markdown("---")
        st.markdown("#### AT-001 in the graph — its connections at a glance")
        at_neighbors = list(G.successors("AT-001")) + list(G.predecessors("AT-001"))
        at_subgraph  = G.subgraph(["AT-001"] + at_neighbors)
        html = build_pyvis(
            at_subgraph,
            height="380px",
            highlight_nodes=["AT-001"],
            show_teaching_notes=True,
        )
        components.html(html, height=400)
        st.caption(
            "Gold = AT-001 (AgentTask). "
            "Hover for teaching notes. "
            "Every connection is a queryable edge — not buried in a prompt."
        )

    # ── Tab 3: Memory Structure ────────────────────────────────────────────────
    with tab_memory:
        st.markdown("### Function 2: Memory Structure — MemorySlot lifecycle")

        today = date(2026, 5, 28)   # fixed scenario date

        # READ/WRITE summary
        used_ids   = [m["id"] for m in trail["memory_used"]]
        stored_ids = [m["id"] for m in trail["memory_stored"]]
        st.markdown(
            f'AT-001 **read** '
            f'<span style="background:#2471A3;color:white;padding:2px 8px;'
            f'border-radius:6px;font-size:12px">'
            f'{", ".join(used_ids)}</span> before the run &nbsp;&nbsp;'
            f'and <b>wrote</b> '
            f'<span style="background:#8E44AD;color:white;padding:2px 8px;'
            f'border-radius:6px;font-size:12px">'
            f'{", ".join(stored_ids)}</span> after the run.',
            unsafe_allow_html=True,
        )

        st.markdown("---")
        st.markdown("### The three MemorySlots — Sanjeev's structured memory")

        # Show each memory card
        all_slots = get_nodes_by_type(G, "MemorySlot")
        slot_map  = {s["id"]: s for s in all_slots}

        for mid in used_ids:
            st.markdown(
                _memory_card(slot_map[mid], role="used", today=today),
                unsafe_allow_html=True,
            )
        for mid in stored_ids:
            st.markdown(
                _memory_card(slot_map[mid], role="stored", today=today),
                unsafe_allow_html=True,
            )

        st.markdown("---")
        st.markdown("### Flat summary vs graph memory — what you can't see in plain text")

        col_flat, col_graph = st.columns(2)
        with col_flat:
            st.markdown("**❌ Flat chat summary**")
            st.text_area(
                "",
                value=FLAT_MEMORY_TEXT,
                height=165,
                disabled=True,
                label_visibility="collapsed",
                key="m03_flat",
            )
            st.markdown("""
What is **invisible** in this text:
- Which fact expires on 2026-05-31?
- Which statement has the highest relevance?
- Where did each fact come from?
- Which order does the return window refer to?
- If the window closes, is there any way to suppress the stale sentence?
""")

        with col_graph:
            st.markdown("**✅ Graph memory (MemorySlots)**")
            rows = ""
            for mid in [*used_ids, *stored_ids]:
                s = slot_map[mid]
                p = s.get("properties", {})
                exp = p.get("expires") or "never"
                rows += (
                    f"| `{mid}` | {p.get('relevance_score','')} | "
                    f"{p.get('source','')} | {exp} |\n"
                )
            st.markdown(
                "| Slot | Relevance | Source | Expires |\n"
                "|---|---|---|---|\n" + rows
            )
            st.markdown("""
What becomes **queryable**:
- `WHERE expires > today OR expires IS NULL` → drops MEM-002 after 2026-05-31
- `ORDER BY relevance_score DESC` → MEM-003 (0.95) surfaces first
- `ABOUT = C-12345` → all memory for Sanjeev
- `ABOUT = O-99887` → memory tied to that specific order
- `source = 'interaction_outcome'` → what past runs learned
""")

        # Expiry simulation
        st.markdown("---")
        st.markdown("### Expiry simulation — what the agent sees on different dates")
        sim_date = st.date_input(
            "Simulate 'today'",
            value=date(2026, 5, 28),
            min_value=date(2026, 5, 22),
            max_value=date(2026, 7, 1),
            key="m03_sim_date",
        )
        active_slots = []
        expired_slots = []
        for mid in [*used_ids, *stored_ids]:
            s = slot_map[mid]
            exp = s.get("properties", {}).get("expires")
            if exp is None or date.fromisoformat(str(exp)) >= sim_date:
                active_slots.append(mid)
            else:
                expired_slots.append(mid)

        if expired_slots:
            st.warning(
                f"On {sim_date}: **{len(expired_slots)} slot(s) expired** "
                f"({', '.join(expired_slots)}) — agent will NOT use these. "
                f"**{len(active_slots)} slot(s) still active** ({', '.join(active_slots)})."
            )
        else:
            st.success(
                f"On {sim_date}: all {len(active_slots)} slot(s) active. "
                "Agent has full memory context."
            )

        # Memory subgraph
        st.markdown("---")
        st.markdown("### Memory nodes in the graph — ABOUT edges connecting to domain")
        mem_ids = [m["id"] for m in all_slots]
        about_targets = [
            dst for mid in mem_ids
            for _, dst, d in G.out_edges(mid, data=True)
            if d.get("relation") == "ABOUT"
        ]
        mem_subgraph = G.subgraph(mem_ids + about_targets + ["AT-001"])
        html2 = build_pyvis(
            mem_subgraph,
            height="380px",
            highlight_nodes=mem_ids,
            show_teaching_notes=True,
        )
        components.html(html2, height=400)
        st.caption(
            "Gold diamonds = MemorySlots. "
            "Connected circles = domain nodes they're ABOUT. "
            "Hover for content and teaching notes."
        )

        # Customer memory query demo
        st.markdown("---")
        st.markdown("### Memory query — what does the agent know about each customer?")
        customer_map = {
            d.get("properties", {}).get("name", nid): nid
            for nid, d in G.nodes(data=True)
            if d.get("type") == "Customer"
        }
        chosen_customer = st.selectbox(
            "Select customer", list(customer_map.keys()), key="m03_cust"
        )
        cust_id = customer_map[chosen_customer]
        cust_mem = get_memory_for_customer(G, cust_id)
        if cust_mem:
            st.success(f"Found {len(cust_mem)} MemorySlot(s) for {chosen_customer}:")
            for m in cust_mem:
                p = m.get("properties", {})
                st.markdown(
                    f'<div class="memory-box">'
                    f'<b>{m.get("label", m["id"])}</b> '
                    f'(relevance: {p.get("relevance_score","?")})<br>'
                    f'{p.get("content","")}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.info(
                f"No MemorySlots found for {chosen_customer}. "
                "Memory is built up over interactions — "
                "this customer hasn't had an agent-resolved interaction yet."
            )

    # ── Tab 4: Code ────────────────────────────────────────────────────────────
    with tab_code:
        st.markdown("### Function 1: Creating and updating an AgentTask")
        st.code("""\
import networkx as nx
from datetime import datetime

# Create an AgentTask node when the agent starts a run
def create_agent_task(G: nx.DiGraph, task_id: str, ticket_id: str,
                      customer_id: str) -> str:
    G.add_node(task_id,
        type="AgentTask", _layer="operational",
        label=f"Task: Resolve {ticket_id}",
        properties={
            "task_id":   task_id,
            "status":    "PENDING",
            "started":   None,
            "completed": None,
            "duration_seconds": None,
            "tools_called":     [],
            "trigger":   "incoming_chat",
        },
    )
    # Cross-layer edges: connect task to the domain entities it serves
    G.add_edge(task_id, ticket_id,   relation="TRIGGERED_BY", _layer="cross")
    G.add_edge(task_id, customer_id, relation="FOR_CUSTOMER",  _layer="cross")
    return task_id

# Update status as the run progresses
def update_task_status(G: nx.DiGraph, task_id: str, new_status: str):
    props = G.nodes[task_id]["properties"]
    props["status"] = new_status
    if new_status == "IN_PROGRESS":
        props["started"] = datetime.now().isoformat()
    elif new_status in ("RESOLVED", "ESCALATED", "FAILED"):
        props["completed"] = datetime.now().isoformat()
        started = datetime.fromisoformat(props["started"])
        props["duration_seconds"] = (datetime.now() - started).seconds

# Usage
G = nx.DiGraph()  # ... load existing graph
create_agent_task(G, "AT-002", "T-7003", "C-11111")
update_task_status(G, "AT-002", "IN_PROGRESS")
# ... agent runs tools ...
update_task_status(G, "AT-002", "RESOLVED")

# Query: any tasks in progress for this ticket?
in_progress = [
    nid for nid, d in G.nodes(data=True)
    if d.get("type") == "AgentTask"
    and d.get("properties", {}).get("status") == "IN_PROGRESS"
    and any(G.nodes[dst].get("id") == "T-7003"
            for _, dst in G.out_edges(nid))
]
print(f"Tasks in progress for T-7003: {in_progress}")
""", language="python")

        st.markdown("### Function 2: Storing and querying MemorySlots")
        st.code("""\
from datetime import date, datetime

def store_memory(G: nx.DiGraph, task_id: str, memory_id: str,
                 content: str, source: str, relevance: float,
                 about_nodes: list[str], expires: str | None = None):
    \"\"\"Write a MemorySlot after a task completes.\"\"\"
    G.add_node(memory_id,
        type="MemorySlot", _layer="operational",
        label=f"Memory: {content[:40]}...",
        properties={
            "memory_id":      memory_id,
            "content":        content,
            "source":         source,
            "relevance_score": relevance,
            "created":        datetime.now().isoformat(),
            "expires":        expires,
        },
    )
    # Connect task → memory (STORED)
    G.add_edge(task_id, memory_id, relation="STORED_MEMORY", _layer="operational")
    # Connect memory → domain nodes it describes (cross-layer)
    for node_id in about_nodes:
        G.add_edge(memory_id, node_id, relation="ABOUT", _layer="cross")

# Store what AT-001 learned (MEM-003)
store_memory(
    G, task_id="AT-001", memory_id="MEM-004",
    content="T-7001 resolved via macOS 15.3.2 update. KB-2026-0412 was the root cause.",
    source="interaction_outcome",
    relevance=0.95,
    about_nodes=["T-7001", "C-12345"],
    expires=None,
)

def recall_memory(G: nx.DiGraph, customer_id: str,
                  today: date = date.today(),
                  min_relevance: float = 0.0) -> list[dict]:
    \"\"\"Query active, relevant memory for a customer — sorted by relevance.\"\"\"
    slots = []
    for src, _, attrs in G.in_edges(customer_id, data=True):
        if attrs.get("relation") != "ABOUT":
            continue
        if G.nodes[src].get("type") != "MemorySlot":
            continue
        props   = G.nodes[src].get("properties", {})
        expires = props.get("expires")
        if expires and date.fromisoformat(str(expires)) < today:
            continue  # expired — skip
        if props.get("relevance_score", 0) < min_relevance:
            continue
        slots.append({"id": src, **G.nodes[src]})

    return sorted(slots,
                  key=lambda s: s.get("properties", {}).get("relevance_score", 0),
                  reverse=True)

# Query: what does the agent know about Sanjeev on 2026-06-01?
memories = recall_memory(G, "C-12345", today=date(2026, 6, 1))
for m in memories:
    p = m["properties"]
    print(f"{m['id']} (rel={p['relevance_score']}): {p['content'][:60]}...")

# Output (MEM-002 expired 2026-05-31 — not returned):
# MEM-003 (rel=0.95): Ticket T-7001 resolved by recommending macOS 15.3.2...
# MEM-001 (rel=0.90): Sanjeev Mohan (C-12345) is a Gold tier customer...
# (MEM-002 omitted — expired)
""", language="python")

    # ── Tab 5: Quiz ─────────────────────────────────────────────────────────────
    with tab_quiz:
        st.markdown("### Test your understanding")
        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i + 1}. {q['q']}**")
            choice = st.radio(
                "", q["options"],
                key=f"m03_q{i}", index=None,
                label_visibility="collapsed",
            )
            if choice:
                if choice == q["answer"]:
                    st.markdown(
                        f'<div class="quiz-correct">✅ Correct! {q["explanation"]}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<div class="quiz-incorrect">❌ Not quite. {q["explanation"]}</div>',
                        unsafe_allow_html=True,
                    )
            st.markdown("")
