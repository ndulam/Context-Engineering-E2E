"""
[LAYER 6]: Context
────────────────
Run: python scripts/06_context.py
Requires: pip install openai python-dotenv

Set OPENAI_API_KEY in .env before running for a live response.
Without a key the script prints a simulated response.
"""
import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

DIVIDER = "─" * 60
CUSTOMER_ID = "C-12345"

SOURCES = {
    "Purchase History": (
        "Order #99887 — MacBook Air 13\" M5 — $1,299.00 — DELIVERED May 17 2026\n"
        "Order #88100 — AirPods Pro 2 — $249.00 — DELIVERED Jan 5 2026"
    ),
    "Warranty Status": (
        "Serial C02XYZ123 — AppleCare+ — Active until May 17, 2029\n"
        "Coverage: accidental damage, battery service, hardware defects"
    ),
    "Open Support Tickets": (
        "T-7001 — OPEN — Priority: Medium — Category: Battery\n"
        "Description: Battery draining faster than expected after software update"
    ),
    "Web Activity (7d)": (
        "Searched: 'MacBook Air battery drain fix'\n"
        "Visited: support.apple.com/battery-service\n"
        "Searched: 'how long should MacBook Air M5 battery last'"
    ),
    "Customer Profile": (
        "Sanjeev Mohan — Account #12345 — Tier: Gold — Member since 2019\n"
        "LTV: $8,750 — Last purchase: May 17 2026 — Active: Yes"
    ),
    "Product Documentation": (
        "MacBook Air M5: up to 18 hours video playback (Apple spec)\n"
        "KB-2026-0412: macOS 15.3.1 causes increased battery drain on M5 MacBook Air\n"
        "Fix: update to macOS 15.3.2 (released May 20, 2026)"
    ),
}

SIMULATED_RESPONSE = """
Hi Sanjeev! I can see you're a valued Gold member since 2019 — thank you for your loyalty.

Root cause identified: This is a KNOWN ISSUE (KB-2026-0412). macOS 15.3.1 contains a bug that
causes increased battery drain specifically on M5 MacBook Air models.

Apple released the fix on May 20, 2026 in macOS 15.3.2.

Recommended steps:
  1. Apple menu → System Settings → General → Software Update
  2. Install macOS 15.3.2 (if not already installed)
  3. Battery life should return to the rated 18 hours after update

Your device is also protected by AppleCare+ until May 17, 2029 — if the issue persists
after the update, we can arrange a no-cost battery service.

Note: Your order #99887 is within the 14-day return window (purchased May 17, 2026)
if you'd prefer a replacement unit instead.

Is there anything else I can help you with today?
"""


def section(title):
    print(f"\n{DIVIDER}\n  {title}\n{DIVIDER}")


def assemble_context(sources: dict) -> str:
    parts = [f"=== {name} ===\n{data}" for name, data in sources.items()]
    return "\n\n".join(parts)


def call_openai(context: str, question: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key or api_key.startswith("sk-your"):
        return None

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a customer support AI for an Apple reseller. "
                        "Use only the provided context. Be specific, helpful, and proactive. "
                        "If a known fix exists in the context, always share it."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nCustomer question: {question}",
                },
            ],
            max_tokens=450,
            temperature=0.3,
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"  [OpenAI error: {e}]")
        return None


def main():
    print("\n[brain]  LAYER 6: CONTEXT")
    print("Context = runtime assembly of situational awareness across all layers.")
    print("Not a database — a dynamic pull of exactly the right information for this moment.")

    customer_question = "My MacBook Air M5 battery is draining really fast. What's happening?"

    section("CUSTOMER & QUESTION")
    print(f"  Customer: Sanjeev Mohan (ID: {CUSTOMER_ID})")
    print(f"  Question: {customer_question}")

    section("ASSEMBLING CONTEXT — ECL Pattern")
    print("\n  Extract → reaching into scattered sources:")
    for name, data in SOURCES.items():
        print(f"\n  [{name}]")
        for line in data.split("\n"):
            print(f"    {line}")

    context_payload = assemble_context(SOURCES)

    section("CONTEXT PAYLOAD (ready for AI agent)")
    print(f"  Total length: {len(context_payload)} characters")
    print(f"  Sources assembled: {len(SOURCES)}")

    section("AI AGENT RESPONSE")
    response = call_openai(context_payload, customer_question)
    if response:
        print(f"\n  [Live OpenAI response]\n")
        print(response)
    else:
        print("\n  [Simulated response — set OPENAI_API_KEY in .env for live mode]\n")
        print(SIMULATED_RESPONSE)

    section("WITHOUT CONTEXT — what partial context produces")
    minimal_sources = {"Purchase History": SOURCES["Purchase History"]}
    minimal_context = assemble_context(minimal_sources)
    print(f"\n  With only 'Purchase History' ({len(minimal_context)} chars):")
    minimal_response = call_openai(minimal_context, customer_question)
    if minimal_response:
        print(minimal_response)
    else:
        print("\n  [Simulated generic response with minimal context]")
        print("""
  Hi Sanjeev! I can see you purchased a MacBook Air M5 on May 17, 2026.

  For battery drain issues, I recommend:
  1. Check Battery Health in System Settings
  2. Reduce screen brightness
  3. Close background apps
  4. Try resetting SMC

  If the issue persists, please visit an Apple Store or contact Apple Support.
        """)
    print("  Notice: no mention of KB-2026-0412, no warranty info, no known fix. Generic response.")

    section("THE ECL PATTERN")
    print("""
  Extract  → Reach into scattered sources (DB, PDFs, logs, web, email)
             WITHOUT forcing consolidation into a single warehouse

  Context  → LLMs infer entity semantics — what each source means in
             business context, how entities relate — stored as ontologies

  Link     → Unify extracted contexts through the Knowledge Graph,
             respecting security boundaries and business processes

  Classic RAG pushes data pre-emptively.
  Context layer lets agents PULL exactly what's needed at runtime.
    """)

    section("WHY CONTEXT IS URGENT NOW")
    print("""
  Four convergences:
  1. Autonomous agents ACT (trigger refunds, escalations, orders) — not just inform
  2. Cost of incorrectness increased: wrong data → compliance violations, incorrect refunds
  3. Technology matured: LLMs + graph DBs + standards (MCP, OSI, OWL) converged
  4. Consumer changed: human (1 reconciliation/day) → agent (10,000 decisions/day)

  Without context: agent gives wrong answer to 1 of 10 queries → 1,000 wrong decisions/day.
    """)

    section("FULL STACK SUMMARY")
    stack = [
        (1, "Metadata",        "Found the right table (certified, fresh, owned)"),
        (2, "Semantics",       "Confirmed 'Delivered Sale' definition to verify order status"),
        (3, "Taxonomy",        "Classified device to pull relevant KB articles"),
        (4, "Ontology",        "Knew to traverse Customer → Order → Product → Warranty"),
        (5, "Knowledge Graph", "Fetched real warranty data in one 4-hop traversal"),
        (6, "Context",         "Assembled KB article + warranty + ticket → specific answer"),
    ]
    for layer, name, contribution in stack:
        print(f"  Layer {layer} ({name:<18}): {contribution}")

    print(f"\n{DIVIDER}")
    print('  "If we do not fix the semantic problem now, AI will not solve')
    print('   our consistency problem — it will SCALE it." — Sanjeev Mohan')
    print(f"{DIVIDER}\n")


if __name__ == "__main__":
    main()
