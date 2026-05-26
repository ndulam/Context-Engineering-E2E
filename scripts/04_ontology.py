"""
[LAYER 4]: Ontology
─────────────────
Run: python scripts/04_ontology.py
Requires: pip install rdflib
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    from rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal, XSD, URIRef
    HAS_RDFLIB = True
except ImportError:
    HAS_RDFLIB = False

TTL_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "ecommerce_ontology.ttl")
DIVIDER = "─" * 60


def section(title):
    print(f"\n{DIVIDER}\n  {title}\n{DIVIDER}")


def print_ontology_summary(g: "Graph", EX: "Namespace"):
    q_classes = """
    PREFIX owl:  <http://www.w3.org/2002/07/owl#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?label WHERE { ?c a owl:Class ; rdfs:label ?label . }
    ORDER BY ?label
    """
    print("\n  Classes (Entities):")
    for row in g.query(q_classes):
        print(f"    • {row.label}")

    q_obj = """
    PREFIX owl:  <http://www.w3.org/2002/07/owl#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?label ?domain ?range WHERE {
        ?p a owl:ObjectProperty ; rdfs:label ?label ;
           rdfs:domain ?d ; rdfs:range ?r .
        ?d rdfs:label ?domain .
        ?r rdfs:label ?range .
    }
    ORDER BY ?label
    """
    print("\n  Object Properties (Relationships):")
    for row in g.query(q_obj):
        print(f"    {row.domain} --[{row.label}]--> {row.range}")

    q_dt = """
    PREFIX owl:  <http://www.w3.org/2002/07/owl#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?label ?domain WHERE {
        ?p a owl:DatatypeProperty ; rdfs:label ?label ;
           rdfs:domain ?d .
        ?d rdfs:label ?domain .
    }
    ORDER BY ?domain ?label
    """
    print("\n  Datatype Properties (Attributes):")
    current_domain = None
    for row in g.query(q_dt):
        if row.domain != current_domain:
            print(f"    {row.domain}:")
            current_domain = row.domain
        print(f"      · {row.label}")


def demo_programmatic_ontology():
    EX = Namespace("http://ecommerce.example.com/ontology#")
    g = Graph()
    g.bind("ex", EX)

    for cls in ["Customer", "Product", "Order", "Address", "Warranty"]:
        g.add((EX[cls], RDF.type, OWL.Class))
        g.add((EX[cls], RDFS.label, Literal(cls)))

    for prop_name, domain, rng in [
        ("places",    "Customer", "Order"),
        ("contains",  "Order",    "Product"),
        ("shipsTo",   "Order",    "Address"),
        ("coveredBy", "Product",  "Warranty"),
        ("ownedBy",   "Warranty", "Customer"),
    ]:
        p = EX[prop_name]
        g.add((p, RDF.type, OWL.ObjectProperty))
        g.add((p, RDFS.domain, EX[domain]))
        g.add((p, RDFS.range,  EX[rng]))
        g.add((p, RDFS.label,  Literal(prop_name)))

    for prop_name, domain, xsd_type in [
        ("accountNumber", "Customer", XSD.string),
        ("email",         "Customer", XSD.string),
        ("productSKU",    "Product",  XSD.string),
        ("orderDate",     "Order",    XSD.date),
        ("orderTotal",    "Order",    XSD.decimal),
    ]:
        p = EX[prop_name]
        g.add((p, RDF.type, OWL.DatatypeProperty))
        g.add((p, RDFS.domain, EX[domain]))
        g.add((p, RDFS.range,  xsd_type))
        g.add((p, RDFS.label,  Literal(prop_name)))

    return g, EX


def main():
    print("\n[link]  LAYER 4: ONTOLOGY")
    print("Ontology = formal model of entities, their attributes, and relationships.")
    print("Taxonomy: 'MacBook Air is a Laptop.'")
    print("Ontology: 'MacBook Air has (chip, RAM, storage) AND Customer placed Order containing MacBook Air AND it is covered by Warranty.'")

    if not HAS_RDFLIB:
        print("\nWARNING  rdflib not installed. Run: pip install rdflib")
        return

    section("LOADING PRE-BUILT ONTOLOGY FROM TTL FILE")
    g = Graph()
    g.parse(TTL_PATH, format="turtle")
    print(f"  Loaded {len(g)} triples from {os.path.basename(TTL_PATH)}")
    EX = Namespace("http://ecommerce.example.com/ontology#")
    print_ontology_summary(g, EX)

    section("BUILDING AN ONTOLOGY PROGRAMMATICALLY")
    g2, EX2 = demo_programmatic_ontology()
    print(f"  Created ontology with {len(g2)} triples")
    print(f"\n  Sample triples:")
    for s, p, o in list(g2)[:8]:
        s_short = str(s).split("#")[-1]
        p_short = str(p).split("#")[-1].split("/")[-1]
        o_short = str(o).split("#")[-1].split("/")[-1]
        print(f"    ({s_short}, {p_short}, {o_short})")

    section("MACHINE REASONING — what ontologies enable")
    print("""
  Given:
    Customer(Sanjeev) lives_at Address(123 Main St, SF)
    Order(#99887)     ships_to  Address(123 Main St, SF)
    Order(#99887)     placed_by Customer(Sanjeev)

  A reasoning engine can infer (without being told explicitly):
    → Sanjeev's purchase was delivered to his home address
    → The shipping address is the same as the customer's residence

  This is machine reasoning — the ontology enables inferences beyond stored facts.
    """)

    section("ONTOLOGY vs TAXONOMY")
    print("""
  Taxonomy  : MacBook Air --[is_a]--> Laptop --[is_a]--> Computer
              (classification only, single parent, no attributes)

  Ontology  : MacBook Air --[has]--> {chip: M5, memory: 16GB, storage: 256GB}
              MacBook Air --[covered_by]--> Warranty
              Customer    --[places]----> Order --[contains]--> MacBook Air
              (full entity model with attributes AND cross-entity relationships)
    """)

    section("KEY INSIGHT")
    print("  Ontology is the SCHEMA of the knowledge graph ([LAYER 5]).")
    print("  Without ontology: the graph has no enforced semantics — just labelled data.")
    print("  With ontology: machine reasoning, contradiction detection, and inference are possible.")
    print(f"\n{DIVIDER}\n  Next: python scripts/05_knowledge_graph.py\n{DIVIDER}\n")


if __name__ == "__main__":
    main()
