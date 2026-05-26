import streamlit as st
from shared.styles import css, LAYER_INFO

_INFO = LAYER_INFO[2]

GLOSSARY = {
    "Active Customer": {
        "definition": "A customer who has completed at least one purchase transaction in the last 90 days.",
        "owner": "Sales Analytics",
        "approved": "2026-01-10",
        "usage": "Used in CLV models, churn dashboards, and campaign targeting.",
    },
    "Net Revenue": {
        "definition": "Gross revenue minus returns, discounts, and taxes for a given period.",
        "owner": "Finance",
        "approved": "2025-08-15",
        "usage": "Primary top-line metric for quarterly reporting and board presentations.",
    },
    "Return Rate": {
        "definition": "Number of returned orders divided by total delivered orders × 100, rolling 30 days.",
        "owner": "Operations",
        "approved": "2025-11-01",
        "usage": "Monitored daily; >5% triggers automatic escalation to product team.",
    },
    "Delivered Sale": {
        "definition": "An order with status=DELIVERED and no active return within the 30-day window.",
        "owner": "Sales Analytics",
        "approved": "2026-01-10",
        "usage": "Revenue recognition basis for the macbook_sales table.",
    },
}

METRICS = [
    {
        "name": "MacBook Net Revenue",
        "formula": "SUM(price) FILTER (status='DELIVERED' AND return_flag=FALSE)",
        "grain": "Daily",
        "owner": "Finance",
        "note": "Only counts orders with no active return within 30 days.",
    },
    {
        "name": "Return Rate %",
        "formula": "COUNT(order_id WHERE return_flag=TRUE) / COUNT(order_id WHERE status='DELIVERED') * 100",
        "grain": "Rolling 30d",
        "owner": "Operations",
        "note": "Denominator is DELIVERED orders only — excludes in-flight shipments.",
    },
    {
        "name": "Active Customer Count",
        "formula": "COUNT(DISTINCT customer_id WHERE last_purchase_date >= CURRENT_DATE - 90)",
        "grain": "Daily snapshot",
        "owner": "Sales Analytics",
        "note": "Matches the 'Active Customer' business glossary term.",
    },
]

QUIZ = [
    {
        "q": "Three teams define 'Revenue' differently. Without a semantic layer, what happens when an AI agent is asked to report revenue?",
        "options": [
            "It picks the most common definition",
            "It confidently uses one definition — possibly wrong — and scales the inconsistency",
            "It asks the user for clarification",
            "It averages the three definitions",
        ],
        "answer": "It confidently uses one definition — possibly wrong — and scales the inconsistency",
        "explanation": "Agents process far more requests than humans and cannot reconcile ambiguity through conversation. Wrong semantics at scale = wrong decisions at scale.",
    },
]


def render():
    st.markdown(css(), unsafe_allow_html=True)
    color = _INFO["color"]
    st.markdown(
        f'<div class="layer-banner" style="background:{color}">'
        f'{_INFO["emoji"]} Layer 2 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    tab_concept, tab_demo, tab_code, tab_quiz = st.tabs(["Concept", "Interactive Demo", "Code", "Quiz"])

    with tab_concept:
        st.markdown("""
**Semantics** is the *meaning* attached to data. Metadata tells you a column is called `status` with
values like `DELIVERED`. Semantics tell you that `DELIVERED` means the customer received the product
and the 30-day return window has started.

Semantics is what transforms raw symbols into actionable business concepts.

### The four pillars of the semantic layer
        """)

        pillars = [
            ("📖 Definitions", "Precise, agreed-upon meanings for business terms. 'Active Customer' must mean exactly one thing across Sales, Finance, and Marketing."),
            ("📐 Metrics & KPIs", "Canonical calculation methods so every consumer — human or AI — gets the same number."),
            ("📋 Business Rules", "Policies that govern when calculations apply (e.g., 'only count orders after 30-day return window')."),
            ("🔺 Hierarchies", "Parent-child concept structures that enable roll-ups (SKU → Product → Category → Division)."),
        ]
        for title, desc in pillars:
            st.markdown(
                f'<div class="concept-box" style="border-color:{color}"><b>{title}</b><br>{desc}</div>',
                unsafe_allow_html=True,
            )

        st.error("""
> *"If we do not fix the semantic problem now, AI will not solve our consistency problem — it will scale it."*
>
> Human users reconcile three different revenue numbers through conversation. Agents cannot.
        """)

        st.markdown('<div class="breaks-box">⚠️ <b>What breaks without this layer?</b><br>'
                    'Every team builds its own metric definitions. AI agents confidently return different '
                    '"revenue" numbers depending on which dataset they queried. Incorrect numbers get '
                    'embedded in automated decisions (refunds, compliance filings, board reports) '
                    'before anyone notices.</div>', unsafe_allow_html=True)

    with tab_demo:
        st.markdown("### Business Glossary — MacBook E-Commerce Domain")
        term = st.selectbox("Select a business term", list(GLOSSARY.keys()))
        entry = GLOSSARY[term]
        st.markdown(f"""
| Field | Value |
|---|---|
| **Definition** | {entry['definition']} |
| **Owner** | {entry['owner']} |
| **Approved** | {entry['approved']} |
| **Usage** | {entry['usage']} |
        """)

        st.markdown("---")
        st.markdown("### Canonical Metric Definitions")
        for m in METRICS:
            with st.expander(f"📐 {m['name']}"):
                st.code(m["formula"], language="sql")
                st.markdown(f"**Grain:** {m['grain']}  |  **Owner:** {m['owner']}")
                st.caption(m["note"])

        st.markdown("---")
        st.markdown("### What a semantic inconsistency looks like")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Finance Revenue", "$1,234,567", help="Includes in-transit orders")
        with col2:
            st.metric("Sales Revenue", "$1,189,432", help="Excludes returns, includes pending")
        with col3:
            st.metric("Analytics Revenue", "$1,156,010", help="Delivered + 30-day cleared only")
        st.warning("All three numbers come from the same source table. Without a governed semantic layer, each team's dashboard shows a different answer — and all of them are defensible.")

    with tab_code:
        st.markdown("### Modelling semantics in Python")
        st.code('''
from dataclasses import dataclass
from datetime import date

@dataclass
class GlossaryTerm:
    name:       str
    definition: str
    owner:      str
    approved:   date
    usage:      str

@dataclass
class MetricDefinition:
    name:    str
    formula: str     # canonical SQL-style expression
    grain:   str
    owner:   str
    note:    str

# Governed metric registry
METRICS: dict[str, MetricDefinition] = {
    "net_revenue": MetricDefinition(
        name    = "MacBook Net Revenue",
        formula = "SUM(price) FILTER (status=\'DELIVERED\' AND return_flag=FALSE)",
        grain   = "Daily",
        owner   = "Finance",
        note    = "Only counts orders cleared of the 30-day return window.",
    ),
    "return_rate": MetricDefinition(
        name    = "Return Rate %",
        formula = "COUNT(order_id WHERE return_flag=TRUE) / COUNT(order_id WHERE status=\'DELIVERED\') * 100",
        grain   = "Rolling 30d",
        owner   = "Operations",
        note    = "Denominator excludes in-flight shipments.",
    ),
}

def get_metric(name: str) -> MetricDefinition:
    """Single source of truth — no more ad-hoc definitions."""
    if name not in METRICS:
        raise KeyError(f"Unknown metric: {name!r}. Register it in the semantic layer first.")
    return METRICS[name]
''', language="python")

    with tab_quiz:
        st.markdown("### Test your understanding")
        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio("", q["options"], key=f"m2_q{i}", index=None, label_visibility="collapsed")
            if choice:
                if choice == q["answer"]:
                    st.markdown(f'<div class="quiz-correct">✅ Correct! {q["explanation"]}</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="quiz-incorrect">❌ Not quite. {q["explanation"]}</div>', unsafe_allow_html=True)
