import os
import json
import streamlit as st
from shared.styles import css, LAYER_INFO
from shared.graph_utils import load_graph_data, build_nx_graph

_INFO = LAYER_INFO[6]

MOCK_SOURCES = {
    "Purchase History": {
        "icon": "🛒",
        "data": "Order #99887 — MacBook Air 13\" M5 — $1,299 — May 17 2026 — DELIVERED\nOrder #88100 — AirPods Pro 2 — $249 — Jan 5 2026 — DELIVERED",
    },
    "Warranty Status": {
        "icon": "🛡️",
        "data": "Serial C02XYZ123 — AppleCare+ — Active until May 17, 2029\nCovers: accidental damage, battery, hardware defects",
    },
    "Open Support Tickets": {
        "icon": "🎫",
        "data": "Ticket T-7001 — OPEN — Priority: Medium — Category: Battery\nDescription: Battery draining faster than expected after software update",
    },
    "Web Activity (last 7 days)": {
        "icon": "🌐",
        "data": "Searched: 'MacBook Air battery drain fix'\nVisited: support.apple.com/battery-service\nSearched: 'how long should MacBook Air M5 battery last'",
    },
    "Customer Profile": {
        "icon": "👤",
        "data": "Sanjeev Mohan — Account #12345 — Tier: Gold\nMember since 2019 — LTV: $8,750 — Last purchase: May 17 2026",
    },
    "Product Documentation": {
        "icon": "📄",
        "data": "MacBook Air M5 battery specs: Up to 18 hours video playback\nKnown issue KB-2026-0412: macOS 15.3.1 update may cause increased battery drain\nApple fix available in macOS 15.3.2 (released May 20 2026)",
    },
}

QUIZ = [
    {
        "q": "The article says context uses the 'ECL pattern'. What does ECL stand for?",
        "options": [
            "Encode, Cluster, Link",
            "Extract, Context, Link",
            "Execute, Compress, Load",
            "Entity, Classification, Logic",
        ],
        "answer": "Extract, Context, Link",
        "explanation": "ECL = Extract (reach into scattered sources), Context (LLMs infer entity semantics stored as ontologies), Link (unify through the knowledge graph). This is how AI agents assemble runtime context without forcing data consolidation.",
    },
    {
        "q": "Why is context architecturally urgent NOW, specifically because of AI agents?",
        "options": [
            "Agents are slower than humans at processing information",
            "Agents process orders of magnitude more requests than humans and cannot reconcile inconsistency through conversation",
            "Agents are more expensive than human analysts",
            "Context was never important before AI",
        ],
        "answer": "Agents process orders of magnitude more requests than humans and cannot reconcile inconsistency through conversation",
        "explanation": "A human can reconcile three different revenue numbers by asking a colleague. An agent cannot — it processes thousands of requests autonomously, making wrong semantic assumptions at scale.",
    },
]


def _build_context_payload(selected_sources: list[str]) -> str:
    parts = []
    for src in selected_sources:
        info = MOCK_SOURCES[src]
        parts.append(f"=== {src} ===\n{info['data']}")
    return "\n\n".join(parts)


def _call_openai(context_payload: str, user_question: str) -> str:
    try:
        from openai import OpenAI
        from dotenv import load_dotenv
        load_dotenv()
        api_key = os.getenv("OPENAI_API_KEY", "")
        if not api_key or api_key.startswith("sk-your"):
            return "_[No valid OPENAI_API_KEY found in .env — showing mock response]_\n\n" + _mock_response(user_question)

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a helpful customer support AI for an Apple reseller. "
                        "You have been given context assembled from multiple data sources about the customer. "
                        "Use only the provided context to answer. Be concise, specific, and helpful. "
                        "If the context contains a known fix, proactively share it."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context_payload}\n\nCustomer question: {user_question}",
                },
            ],
            max_tokens=400,
            temperature=0.3,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"_[OpenAI call failed: {e}]_\n\n" + _mock_response(user_question)


def _mock_response(question: str) -> str:
    return """**Hi Sanjeev!** I can see you're a Gold member since 2019 — thank you for your loyalty.

Regarding your MacBook Air M5 battery concern:

Your device (Serial C02XYZ123) is covered by AppleCare+ until May 2029, so you're fully protected.

The good news: **this is a known issue**. Apple released macOS 15.3.1 which caused increased battery drain on M5 MacBook Air models. The fix is already available — **update to macOS 15.3.2** (released May 20, 2026) and the battery life should return to the normal 18-hour spec.

Steps:
1. Apple menu → System Settings → General → Software Update
2. Install macOS 15.3.2

If the issue persists after updating, your AppleCare+ covers battery service at no cost.

Is there anything else I can help you with?"""


def render():
    st.markdown(css(), unsafe_allow_html=True)
    color = _INFO["color"]
    st.markdown(
        f'<div class="layer-banner" style="background:{color}">'
        f'{_INFO["emoji"]} Layer 6 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    tab_concept, tab_demo, tab_code, tab_quiz = st.tabs(["Concept", "Live Demo", "Code", "Quiz"])

    with tab_concept:
        st.markdown("""
**Context** is the *runtime assembly* of situational awareness across all layers of the semantic stack.

It is not a database or a static artifact — it is what an AI agent dynamically pulls together the
moment it needs to act, assembling the *exact* slice of information relevant to that moment.

### What context requires
- **Real-time + historical data** from multiple sources simultaneously
- **Signals from everywhere**: databases, PDFs, logs, web activity, communications, field notes
- **Intent + policy + history** integrated at query time

### The ECL Pattern (Extract → Context → Link)
| Step | What happens |
|---|---|
| **Extract** | Reach into scattered sources — DB, PDFs, emails, logs — without forcing consolidation |
| **Context** | LLMs infer entity semantics, stored as ontologies |
| **Link** | Unify extracted contexts through the knowledge graph, respecting security and policy |

### Why now?
Four forces made context urgent:
1. **Autonomous agents** act operationally — not just inform
2. **Cost of incorrectness** increased: wrong data triggers refunds, compliance violations
3. **Technology matured**: LLMs + graph databases + standards (MCP, OSI, OWL) converged
4. **Consumer changed**: from human (tolerates inconsistency) → agent (processes 1000× more requests)
        """)

        st.markdown('<div class="breaks-box">⚠️ <b>What breaks without this layer?</b><br>'
                    'AI agents answer questions with partial context — they see order history but not '
                    'the warranty, or see the ticket but not the known-issue KB article. Responses are '
                    'technically correct but operationally wrong. With scale, this produces a flood of '
                    'incorrect automated actions: wrong refunds, missed escalations, bad recommendations.</div>',
                    unsafe_allow_html=True)

    with tab_demo:
        st.markdown("### Customer Support AI — Context Assembly Demo")
        st.markdown("""
Scenario: **Sanjeev Mohan** (Gold member, MacBook Air M5 owner) contacts support about battery drain.

Select which data sources the AI agent has access to, then ask it a question. Watch how the quality
of the response changes based on how much context is assembled.
        """)

        st.markdown("#### Select context sources")
        selected = []
        cols = st.columns(3)
        for i, (src, info) in enumerate(MOCK_SOURCES.items()):
            with cols[i % 3]:
                if st.checkbox(f"{info['icon']} {src}", value=(i < 3), key=f"ctx_src_{i}"):
                    selected.append(src)

        if selected:
            with st.expander("Preview assembled context payload"):
                st.code(_build_context_payload(selected), language="text")

        st.markdown("#### Ask a customer question")
        question = st.text_input(
            "Customer question",
            value="My MacBook Air M5 battery is draining really fast. What's happening?",
        )

        if st.button("Get AI Response", type="primary"):
            if not selected:
                st.warning("Select at least one context source.")
            else:
                with st.spinner("Assembling context and querying AI..."):
                    payload = _build_context_payload(selected)
                    response = _call_openai(payload, question)
                st.markdown("#### AI Agent Response")
                st.markdown(response)
                st.caption(f"Context assembled from {len(selected)} source(s): {', '.join(selected)}")

        st.markdown("---")
        st.markdown("#### Try it with minimal context")
        st.info("Deselect all but 'Purchase History' and ask the same question. Notice how the response becomes generic — it can't mention the known software bug or the warranty coverage.")

    with tab_code:
        st.markdown("### Context assembly with OpenAI")
        st.code('''
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Each source is fetched independently — no forced consolidation
def fetch_purchase_history(customer_id: str) -> str:
    # In production: query macbook_sales table
    return "Order #99887 — MacBook Air 13\\" M5 — $1,299 — DELIVERED May 17 2026"

def fetch_warranty_status(customer_id: str) -> str:
    # In production: query warranty_registry
    return "Serial C02XYZ123 — AppleCare+ — Active until May 17, 2029"

def fetch_open_tickets(customer_id: str) -> str:
    # In production: query support_tickets table or CRM
    return "T-7001 — OPEN — Battery draining faster than expected"

def fetch_product_docs(product_sku: str) -> str:
    # In production: RAG over documentation PDFs
    return "KB-2026-0412: macOS 15.3.1 causes battery drain. Fix: update to 15.3.2"

def assemble_context(customer_id: str) -> str:
    """ECL pattern: Extract from scattered sources, build unified context."""
    sections = {
        "Purchase History":   fetch_purchase_history(customer_id),
        "Warranty Status":    fetch_warranty_status(customer_id),
        "Open Tickets":       fetch_open_tickets(customer_id),
        "Product Docs":       fetch_product_docs("MBA-13-M5-256-16"),
    }
    return "\\n\\n".join(f"=== {k} ===\\n{v}" for k, v in sections.items())

def answer(customer_id: str, question: str) -> str:
    context = assemble_context(customer_id)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content":
             "You are a customer support AI. Use only the provided context."},
            {"role": "user", "content":
             f"Context:\\n{context}\\n\\nQuestion: {question}"},
        ],
        max_tokens=400,
        temperature=0.3,
    )
    return response.choices[0].message.content

print(answer("C-12345", "My battery is draining really fast. Help!"))
''', language="python")

    with tab_quiz:
        st.markdown("### Test your understanding")
        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio("", q["options"], key=f"m6_q{i}", index=None, label_visibility="collapsed")
            if choice:
                if choice == q["answer"]:
                    st.markdown(f'<div class="quiz-correct">✅ Correct! {q["explanation"]}</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="quiz-incorrect">❌ Not quite. {q["explanation"]}</div>', unsafe_allow_html=True)
