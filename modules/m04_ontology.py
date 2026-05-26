import streamlit as st
import streamlit.components.v1 as components
import os
from shared.styles import css, LAYER_INFO

_INFO = LAYER_INFO[4]
_TTL = os.path.join(os.path.dirname(__file__), "..", "data", "ecommerce_ontology.ttl")

ENTITIES = {
    "Customer":      {"attrs": ["account_number", "name", "email", "tier", "total_lifetime_value"], "color": "#3498DB"},
    "Product":       {"attrs": ["sku", "name", "chip", "memory_gb", "storage_gb", "price_usd"],     "color": "#2ECC71"},
    "Order":         {"attrs": ["order_id", "order_date", "status", "total_usd", "payment_method"], "color": "#E74C3C"},
    "Address":       {"attrs": ["street", "city", "state", "zip", "country"],                       "color": "#F39C12"},
    "Warranty":      {"attrs": ["warranty_id", "type", "start_date", "end_date", "coverage"],       "color": "#9B59B6"},
    "Return":        {"attrs": ["return_id", "date", "reason", "refund_usd", "status"],             "color": "#E67E22"},
    "SupportTicket": {"attrs": ["ticket_id", "category", "priority", "status", "description"],      "color": "#1ABC9C"},
}

RELATIONSHIPS = [
    ("Customer",  "places",       "Order"),
    ("Order",     "contains",     "Product"),
    ("Order",     "ships to",     "Address"),
    ("Customer",  "lives at",     "Address"),
    ("Product",   "covered by",   "Warranty"),
    ("Warranty",  "owned by",     "Customer"),
    ("Order",     "has return",   "Return"),
    ("Customer",  "submits",      "SupportTicket"),
]

QUIZ = [
    {
        "q": "What is the key difference between a taxonomy and an ontology?",
        "options": [
            "Taxonomy is digital; ontology is on paper",
            "Taxonomy only classifies things hierarchically; ontology defines entities, their attributes, AND relationships between them",
            "Ontology is used only by AI systems",
            "They are the same thing with different names",
        ],
        "answer": "Taxonomy only classifies things hierarchically; ontology defines entities, their attributes, AND relationships between them",
        "explanation": "A taxonomy tells you 'MacBook Air is a Laptop'. An ontology tells you 'MacBook Air has attributes (chip, RAM, storage) AND a Customer placed an Order that contains a MacBook Air which is covered by a Warranty.'",
    },
]

_ER_HTML = """
<style>
body { margin:0; font-family: sans-serif; background:#1a1a2e; }
svg { display:block; }
.entity rect  { rx:8; ry:8; }
.entity text  { fill:white; font-size:13px; font-weight:bold; dominant-baseline:middle; text-anchor:middle; }
.attr-text    { fill:#ddd; font-size:11px; }
line          { stroke:#888; stroke-width:1.5; marker-end:url(#arrow); }
.rel-label    { fill:#aaa; font-size:11px; }
</style>
<svg width="900" height="560" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
      <path d="M0,0 L0,6 L8,3 z" fill="#888"/>
    </marker>
  </defs>

  <!-- Customer -->
  <g class="entity" transform="translate(30,180)">
    <rect width="150" height="40" fill="#3498DB"/>
    <text x="75" y="20">Customer</text>
  </g>
  <text class="attr-text" x="35" y="238">account_number, name</text>
  <text class="attr-text" x="35" y="252">email, tier, lifetime_value</text>

  <!-- Order -->
  <g class="entity" transform="translate(340,180)">
    <rect width="150" height="40" fill="#E74C3C"/>
    <text x="75" y="20">Order</text>
  </g>
  <text class="attr-text" x="345" y="238">order_id, order_date</text>
  <text class="attr-text" x="345" y="252">status, total_usd</text>

  <!-- Product -->
  <g class="entity" transform="translate(650,180)">
    <rect width="150" height="40" fill="#2ECC71"/>
    <text x="75" y="20">Product</text>
  </g>
  <text class="attr-text" x="655" y="238">sku, name, chip</text>
  <text class="attr-text" x="655" y="252">memory_gb, price_usd</text>

  <!-- Address -->
  <g class="entity" transform="translate(340,320)">
    <rect width="150" height="40" fill="#F39C12"/>
    <text x="75" y="20">Address</text>
  </g>
  <text class="attr-text" x="345" y="378">street, city, state, zip</text>

  <!-- Warranty -->
  <g class="entity" transform="translate(650,50)">
    <rect width="150" height="40" fill="#9B59B6"/>
    <text x="75" y="20">Warranty</text>
  </g>
  <text class="attr-text" x="655" y="108">type, start_date, end_date</text>

  <!-- Return -->
  <g class="entity" transform="translate(650,320)">
    <rect width="150" height="40" fill="#E67E22"/>
    <text x="75" y="20">Return</text>
  </g>
  <text class="attr-text" x="655" y="378">reason, refund_usd, status</text>

  <!-- SupportTicket -->
  <g class="entity" transform="translate(30,50)">
    <rect width="150" height="40" fill="#1ABC9C"/>
    <text x="75" y="20">SupportTicket</text>
  </g>
  <text class="attr-text" x="35" y="108">category, priority, status</text>

  <!-- Edges -->
  <!-- Customer → places → Order -->
  <line x1="180" y1="200" x2="338" y2="200"/>
  <text class="rel-label" x="240" y="193">places</text>

  <!-- Order → contains → Product -->
  <line x1="490" y1="200" x2="648" y2="200"/>
  <text class="rel-label" x="535" y="193">contains</text>

  <!-- Order → ships to → Address -->
  <line x1="415" y1="220" x2="415" y2="318"/>
  <text class="rel-label" x="420" y="278">ships to</text>

  <!-- Customer → lives at → Address -->
  <line x1="105" y1="220" x2="360" y2="320"/>
  <text class="rel-label" x="190" y="295">lives at</text>

  <!-- Product → covered by → Warranty -->
  <line x1="725" y1="180" x2="725" y2="92"/>
  <text class="rel-label" x="728" y="140">covered by</text>

  <!-- Order → has return → Return -->
  <line x1="490" y1="210" x2="648" y2="340"/>
  <text class="rel-label" x="558" y="290">has return</text>

  <!-- Customer → submits → SupportTicket -->
  <line x1="105" y1="180" x2="105" y2="92"/>
  <text class="rel-label" x="108" y="140">submits</text>
</svg>
"""


def render():
    st.markdown(css(), unsafe_allow_html=True)
    color = _INFO["color"]
    st.markdown(
        f'<div class="layer-banner" style="background:{color}">'
        f'{_INFO["emoji"]} Layer 4 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    tab_concept, tab_demo, tab_code, tab_quiz = st.tabs(["Concept", "Interactive Demo", "Code", "Quiz"])

    with tab_concept:
        st.markdown("""
An **ontology** is a formal, machine-readable model that defines:
- **Entities (Classes):** the types of things that exist — Customer, Product, Order
- **Attributes:** properties that describe those entities — a Customer has a name, email, tier
- **Relationships:** legally defined connections — a Customer *places* an Order; an Order *contains* Products

Taxonomy classifies *what a thing is*. Ontology also captures *what a thing does and how it connects.*

### Why formal?
Ontologies are written in standard languages (RDFS, OWL) enabling *machine reasoning* — software can
infer new facts, detect contradictions, and answer questions never explicitly asked.

**Example inference:** If `Order #99887 ships_to Address(SF)` and `Customer(Sanjeev) lives_at Address(SF)`,
a reasoning engine can infer: *Sanjeev's purchase was delivered to his home address.*
        """)

        st.markdown("### Entities in the MacBook e-commerce ontology")
        for entity, info in ENTITIES.items():
            st.markdown(
                f'<div class="concept-box" style="border-color:{info["color"]}">'
                f'<b style="color:{info["color"]}">{entity}</b> — attributes: '
                f'<code>{", ".join(info["attrs"])}</code></div>',
                unsafe_allow_html=True,
            )

        st.markdown("### Relationships (Object Properties)")
        for src, rel, dst in RELATIONSHIPS:
            st.markdown(f"- **{src}** —[ *{rel}* ]→ **{dst}**")

        st.markdown('<div class="breaks-box">⚠️ <b>What breaks without this layer?</b><br>'
                    'Without a formal ontology, the knowledge graph has no schema — it is just labelled '
                    'data with no enforced semantics. Machine reasoning becomes impossible, and AI agents '
                    'cannot reliably traverse relationships or detect contradictions.</div>', unsafe_allow_html=True)

    with tab_demo:
        st.markdown("### Entity-Relationship Diagram")
        components.html(_ER_HTML, height=420)
        st.caption("Entities (coloured boxes) connected by named relationships — the MacBook e-commerce ontology.")

        st.markdown("---")
        st.markdown("### Inspect a relationship")
        src = st.selectbox("From entity", [r[0] for r in RELATIONSHIPS])
        rels_for_src = [(r[1], r[2]) for r in RELATIONSHIPS if r[0] == src]
        for rel, dst in rels_for_src:
            st.info(f"**{src}** —[ *{rel}* ]→ **{dst}**")

    with tab_code:
        st.markdown("### Formal ontology with rdflib (OWL/RDFS)")
        st.code('''
from rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal

g = Graph()
EX = Namespace("http://ecommerce.example.com/ontology#")
g.bind("ex", EX)

# Declare classes
for cls in ["Customer", "Product", "Order", "Address", "Warranty"]:
    g.add((EX[cls], RDF.type, OWL.Class))
    g.add((EX[cls], RDFS.label, Literal(cls)))

# Declare object property: Customer places Order
g.add((EX.places, RDF.type, OWL.ObjectProperty))
g.add((EX.places, RDFS.domain, EX.Customer))
g.add((EX.places, RDFS.range,  EX.Order))
g.add((EX.places, RDFS.label,  Literal("places")))

# Declare datatype property: Customer has email
g.add((EX.email, RDF.type, OWL.DatatypeProperty))
g.add((EX.email, RDFS.domain, EX.Customer))
g.add((EX.email, RDFS.range,  XSD.string))

# Save to Turtle format
g.serialize("ecommerce_ontology.ttl", format="turtle")
print(g.serialize(format="turtle"))
''', language="python")

        st.markdown("**Or load the pre-built ontology from file:**")
        st.code('''
from rdflib import Graph

g = Graph()
g.parse("data/ecommerce_ontology.ttl", format="turtle")

# Query: list all classes
q = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?class ?label WHERE {
    ?class a owl:Class .
    ?class rdfs:label ?label .
}
"""
for row in g.query(q):
    print(f"Class: {row.label}")
''', language="python")

        with st.expander("View the raw .ttl ontology file"):
            with open(_TTL) as f:
                st.code(f.read(), language="turtle")

    with tab_quiz:
        st.markdown("### Test your understanding")
        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio("", q["options"], key=f"m4_q{i}", index=None, label_visibility="collapsed")
            if choice:
                if choice == q["answer"]:
                    st.markdown(f'<div class="quiz-correct">✅ Correct! {q["explanation"]}</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="quiz-incorrect">❌ Not quite. {q["explanation"]}</div>', unsafe_allow_html=True)
