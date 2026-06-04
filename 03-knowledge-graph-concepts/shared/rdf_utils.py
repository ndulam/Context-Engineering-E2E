"""
shared/rdf_utils.py — rdflib / OWL / SHACL / Pyvis helpers
for 03-knowledge-graph-concepts.

Key functions:
  load_ontology()           → rdflib.Graph (ontology only)
  load_graph()              → rdflib.Graph (ontology + instances, no inference)
  load_graph_with_inference() → rdflib.Graph (full OWL-RL closure applied)
  run_sparql(g, query)      → list[dict] of result rows
  triples_as_dicts(g)       → list[{subject, predicate, object, s_label, p_label, o_label}]
  get_class_hierarchy(g)    → dict {class_uri: [subclass_uri, ...]}
  validate(data_ttl, shapes_ttl) → (conforms: bool, report_text: str, violations: list[dict])
  graph_to_networkx(g)      → nx.DiGraph
  build_pyvis(nx_graph)     → HTML string for st.components.html()
  uri_label(uri)            → readable local name
  KG                        → the kg: namespace
"""

import os
import json
import tempfile
import networkx as nx
from pyvis.network import Network

from rdflib import Graph, Namespace, RDF, RDFS, OWL, XSD, Literal, URIRef, BNode
from rdflib.namespace import NamespaceManager

from shared.styles import NODE_COLORS, EDGE_COLORS

# ── Namespace ─────────────────────────────────────────────────────────────────
KG = Namespace("http://kg-concepts.org/")
SHACL = Namespace("http://www.w3.org/ns/shacl#")

# ── Paths ─────────────────────────────────────────────────────────────────────
_BASE      = os.path.dirname(__file__)
_DATA      = os.path.join(_BASE, "..", "data")

ONTOLOGY_PATH          = os.path.join(_DATA, "ontology.ttl")
INSTANCES_PATH         = os.path.join(_DATA, "instances.ttl")
SHAPES_PATH            = os.path.join(_DATA, "shapes.ttl")
INVALID_INSTANCES_PATH = os.path.join(_DATA, "invalid_instances.ttl")


# ── Graph loaders ─────────────────────────────────────────────────────────────

def _bind_namespaces(g: Graph) -> Graph:
    g.bind("kg",   KG)
    g.bind("rdf",  RDF)
    g.bind("rdfs", RDFS)
    g.bind("owl",  OWL)
    g.bind("xsd",  XSD)
    return g


def load_ontology() -> Graph:
    """Load ontology.ttl only (classes, properties, hierarchy — no instances)."""
    g = Graph()
    g.parse(ONTOLOGY_PATH, format="turtle")
    return _bind_namespaces(g)


def load_graph(include_instances: bool = True) -> Graph:
    """
    Load ontology + optionally instances into a single rdflib Graph.
    No OWL inference applied.
    """
    g = Graph()
    g.parse(ONTOLOGY_PATH, format="turtle")
    if include_instances:
        g.parse(INSTANCES_PATH, format="turtle")
    return _bind_namespaces(g)


def load_graph_with_inference(include_instances: bool = True) -> Graph:
    """
    Load ontology (+ instances) and apply OWL-RL closure.

    After this call, subclass/subproperty chains are materialised:
      kg:Metformin a kg:OralAntidiabetic (explicit)
                   a kg:DiabetesMedication (inferred)
                   a kg:Medication         (inferred)
                   a owl:Thing             (inferred)
    """
    import owlrl
    g = load_graph(include_instances=include_instances)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return _bind_namespaces(g)


def load_invalid_graph() -> Graph:
    """Load ontology + invalid instances for SHACL violation demos."""
    g = Graph()
    g.parse(ONTOLOGY_PATH,          format="turtle")
    g.parse(INVALID_INSTANCES_PATH, format="turtle")
    return _bind_namespaces(g)


# ── SPARQL helpers ────────────────────────────────────────────────────────────

def run_sparql(g: Graph, query: str) -> list[dict]:
    """
    Execute a SPARQL SELECT query and return results as a list of dicts.
    Each dict maps variable name → readable string value.
    """
    initNs = {"kg": KG, "rdf": RDF, "rdfs": RDFS, "owl": OWL, "xsd": XSD}
    results = []
    for row in g.query(query, initNs=initNs):
        row_dict = {}
        for var in row.labels:
            val = row[var]
            if val is None:
                row_dict[str(var)] = ""
            elif isinstance(val, Literal):
                row_dict[str(var)] = str(val)
            elif isinstance(val, URIRef):
                row_dict[str(var)] = uri_label(str(val))
            elif isinstance(val, BNode):
                row_dict[str(var)] = f"_:{str(val)[:8]}"
            else:
                row_dict[str(var)] = str(val)
        results.append(row_dict)
    return results


def ask_sparql(g: Graph, query: str) -> bool:
    """Execute a SPARQL ASK query and return the boolean result."""
    initNs = {"kg": KG, "rdf": RDF, "rdfs": RDFS, "owl": OWL, "xsd": XSD}
    return bool(g.query(query, initNs=initNs))


# ── Triple inspection ─────────────────────────────────────────────────────────

def triples_as_dicts(
    g: Graph,
    exclude_ontology: bool = True,
    exclude_bnodes: bool = True,
) -> list[dict]:
    """
    Return all triples as a list of dicts with readable labels.
    Optionally exclude OWL/RDFS ontology triples and blank nodes.
    """
    skip_predicates = {
        RDF.type,
        RDFS.subClassOf, RDFS.domain, RDFS.range,
        RDFS.label, RDFS.comment,
        OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.Ontology,
    } if exclude_ontology else set()

    results = []
    for s, p, o in g:
        if exclude_bnodes and (isinstance(s, BNode) or isinstance(o, BNode)):
            continue
        if p in skip_predicates:
            continue
        if exclude_ontology and (
            (s, RDF.type, OWL.Class) in g or
            (s, RDF.type, OWL.ObjectProperty) in g or
            (s, RDF.type, OWL.DatatypeProperty) in g or
            (s, RDF.type, OWL.Ontology) in g
        ):
            continue
        results.append({
            "subject":   str(s),
            "predicate": str(p),
            "object":    str(o),
            "s_label":   uri_label(str(s)),
            "p_label":   uri_label(str(p)),
            "o_label":   uri_label(str(o)) if isinstance(o, URIRef) else str(o),
            "o_is_uri":  isinstance(o, URIRef),
        })
    return results


# ── Class hierarchy ───────────────────────────────────────────────────────────

def get_class_hierarchy(g: Graph) -> dict[str, list[str]]:
    """
    Return {parent_uri: [child_uri, ...]} from rdfs:subClassOf triples.
    Only includes kg: classes.
    """
    hierarchy: dict[str, list[str]] = {}
    for child, _, parent in g.triples((None, RDFS.subClassOf, None)):
        if str(parent).startswith(str(KG)) and str(child).startswith(str(KG)):
            parent_str = str(parent)
            child_str  = str(child)
            if parent_str not in hierarchy:
                hierarchy[parent_str] = []
            hierarchy[parent_str].append(child_str)
    return hierarchy


def get_taxonomy_tree(g: Graph, root_uri: str) -> dict:
    """
    Build a nested taxonomy tree starting at root_uri.
    Returns {label, uri, children: [...]}
    """
    hierarchy = get_class_hierarchy(g)

    def _build(uri: str) -> dict:
        label = uri_label(uri)
        children = [_build(c) for c in hierarchy.get(uri, [])]
        return {"uri": uri, "label": label, "children": children}

    return _build(root_uri)


def get_all_types_of(g: Graph, instance_uri: str) -> list[str]:
    """Return all rdf:type values for an instance (including inferred)."""
    return [
        uri_label(str(t))
        for t in g.objects(URIRef(instance_uri), RDF.type)
        if str(t).startswith(str(KG))
    ]


# ── SHACL validation ─────────────────────────────────────────────────────────

def validate(
    data_graph: Graph,
    shapes_graph: Graph | None = None,
) -> tuple[bool, str, list[dict]]:
    """
    Run SHACL validation against the provided shapes.

    Returns:
        conforms      (bool)   — True if all shapes satisfied
        report_text   (str)    — human-readable validation report
        violations    (list)   — list of {focus_node, path, message} dicts
    """
    import pyshacl
    if shapes_graph is None:
        shapes_graph = Graph()
        shapes_graph.parse(SHAPES_PATH, format="turtle")

    conforms, results_graph, report_text = pyshacl.validate(
        data_graph,
        shacl_graph=shapes_graph,
        inference=None,        # no RDFS inference — validate explicit types only
        abort_on_first=False,
        allow_warnings=False,
        meta_shacl=False,
    )

    # Parse violations from results_graph
    violations = []
    SH = Namespace("http://www.w3.org/ns/shacl#")
    for result in results_graph.subjects(RDF.type, SH.ValidationResult):
        focus = results_graph.value(result, SH.focusNode)
        path  = results_graph.value(result, SH.resultPath)
        msg   = results_graph.value(result, SH.resultMessage)
        severity = results_graph.value(result, SH.resultSeverity)
        violations.append({
            "focus_node": uri_label(str(focus)) if focus else "?",
            "path":       uri_label(str(path))  if path  else "?",
            "message":    str(msg) if msg else "Constraint violation",
            "severity":   uri_label(str(severity)) if severity else "Violation",
        })

    return conforms, report_text, violations


# ── Vocabulary helpers ────────────────────────────────────────────────────────

def load_vocabulary() -> dict:
    """Load the unified vocabulary JSON."""
    vocab_path = os.path.join(_DATA, "vocabulary.json")
    with open(vocab_path, encoding="utf-8") as f:
        return json.load(f)


# ── NetworkX conversion ───────────────────────────────────────────────────────

def graph_to_networkx(
    g: Graph,
    include_literals: bool = False,
    include_owl_triples: bool = False,
    focus_relations: list[str] | None = None,
) -> nx.DiGraph:
    """
    Convert an rdflib Graph to a NetworkX DiGraph for visualisation.

    focus_relations: if provided, only include edges whose predicate local name
                     matches one of these strings (e.g. ["hasDiagnosis", "treats"])
    """
    nxg = nx.DiGraph()

    kg_base = str(KG)
    skip_types = {str(OWL.Class), str(OWL.ObjectProperty), str(OWL.DatatypeProperty), str(OWL.Ontology)}
    skip_predicates_owl = {
        str(OWL.equivalentClass), str(OWL.disjointWith),
    }

    for s, p, o in g:
        if isinstance(s, BNode) or isinstance(o, BNode):
            continue
        if not include_literals and isinstance(o, Literal):
            continue

        p_local = uri_label(str(p))
        s_local = uri_label(str(s))

        # Filter by focus relations if specified
        if focus_relations and p_local not in focus_relations:
            continue

        # Skip pure OWL machinery
        if not include_owl_triples:
            if str(p) in skip_predicates_owl:
                continue
            # Skip class/property declarations
            for typ in [OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.Ontology]:
                if (s, RDF.type, typ) in g:
                    if p != RDFS.subClassOf:
                        continue

        s_str = str(s)
        o_str = str(o)

        # Add nodes
        if s_str not in nxg:
            nxg.add_node(
                s_str,
                label=_node_label(g, URIRef(s_str) if not isinstance(s, BNode) else s),
                type=_node_type(g, s),
            )
        if o_str not in nxg:
            nxg.add_node(
                o_str,
                label=_node_label(g, URIRef(o_str) if isinstance(o, URIRef) else o),
                type=_node_type(g, o) if isinstance(o, URIRef) else "Literal",
            )

        nxg.add_edge(s_str, o_str, label=p_local, predicate=str(p))

    return nxg


def _node_label(g: Graph, node) -> str:
    """Get a human-readable label for a node."""
    if isinstance(node, Literal):
        return str(node)
    label = g.value(node, RDFS.label)
    if label:
        return str(label)
    name = g.value(node, KG.name)
    if name:
        return str(name)
    return uri_label(str(node))


def _node_type(g: Graph, node) -> str:
    """Determine the most specific kg: class type of a node."""
    if not isinstance(node, URIRef):
        return "Literal"
    for t in g.objects(node, RDF.type):
        if str(t).startswith(str(KG)):
            return uri_label(str(t))
    return "Unknown"


# ── Pyvis rendering ───────────────────────────────────────────────────────────

def build_pyvis(
    nxg: nx.DiGraph,
    height: str = "520px",
    dark: bool = True,
    highlight_nodes: list[str] | None = None,
    dim_nodes:       list[str] | None = None,
) -> str:
    """
    Render a NetworkX DiGraph as a Pyvis HTML string.
    Returns the HTML string for use with st.components.v1.html().
    """
    bg         = "#1a1a2e" if dark else "#f8f9fa"
    font_color = "white"   if dark else "#222"

    net = Network(
        height=height, width="100%",
        bgcolor=bg, font_color=font_color,
        directed=True,
    )
    net.set_options("""
    {
      "physics": {
        "stabilization": {"iterations": 250},
        "barnesHut": {"gravitationalConstant": -14000, "springLength": 160}
      },
      "edges": {
        "arrows": {"to": {"enabled": true, "scaleFactor": 0.7}},
        "smooth": {"type": "curvedCW", "roundness": 0.2},
        "font":   {"size": 10, "align": "middle"}
      },
      "nodes": {"borderWidth": 2, "shadow": true, "font": {"size": 12}}
    }
    """)

    highlighted = set(highlight_nodes or [])
    dimmed      = set(dim_nodes or [])

    for node_id, attrs in nxg.nodes(data=True):
        node_type  = attrs.get("type", "Unknown")
        label      = attrs.get("label", uri_label(node_id))
        base_color = NODE_COLORS.get(node_type, "#888888")

        if node_id in dimmed:
            color, border, size = "#555555", "#444444", 14
        elif node_id in highlighted:
            color, border, size = base_color, "#FFD700", 34
        else:
            color, border, size = base_color, ("#FFF" if dark else "#333"), 22

        net.add_node(
            node_id,
            label=label[:30],
            color={"background": color, "border": border,
                   "highlight": {"border": "#FFD700", "background": color}},
            size=size,
            shape="dot",
            title=f"{node_type}: {label}",
            group=node_type,
        )

    for src, dst, attrs in nxg.edges(data=True):
        p_label = attrs.get("label", "")
        color   = EDGE_COLORS.get(p_label, EDGE_COLORS["default"])
        dashes  = (p_label == "subClassOf")
        net.add_edge(
            src, dst,
            label=p_label,
            color=color,
            dashes=dashes,
            width=2 if p_label in ("hasDiagnosis", "treats", "coversMedicationType") else 1,
        )

    tmp = os.path.join(tempfile.gettempdir(), "kg_concepts_render.html")
    net.save_graph(tmp)
    with open(tmp, "r", encoding="utf-8") as f:
        return f.read()


# ── URI utilities ─────────────────────────────────────────────────────────────

def uri_label(uri: str) -> str:
    """Strip namespace prefix and return the local name."""
    for ns in (str(KG), str(OWL), str(RDFS), str(RDF), str(XSD),
               "http://www.w3.org/ns/shacl#", "http://example.org/"):
        if uri.startswith(ns):
            return uri[len(ns):]
    if "#" in uri:
        return uri.split("#")[-1]
    if "/" in uri:
        return uri.split("/")[-1]
    return uri


def sparql_coverage_query() -> str:
    """
    SPARQL SELECT query to check John's Metformin coverage.
    Requires OWL inference for the subclass chain to fire.
    """
    return """
PREFIX kg:   <http://kg-concepts.org/>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?personName ?medication ?medType ?policyNumber ?covered
WHERE {
    kg:John  kg:name           ?personName .
    kg:John  kg:hasDiagnosis   ?diagnosis .
    kg:John  kg:hasPolicy      ?policy .
    ?policy  kg:policyNumber   ?policyNumber .

    kg:Metformin  rdf:type     ?medType .
    ?policy       kg:coversMedicationType  ?medType .

    kg:Metformin  rdfs:label   ?medication .

    BIND ("YES — COVERED" AS ?covered)
}
LIMIT 1
"""


def sparql_coverage_ask() -> str:
    """ASK form of the coverage query."""
    return """
PREFIX kg:  <http://kg-concepts.org/>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

ASK {
    kg:John      kg:hasDiagnosis    ?diag .
    kg:John      kg:hasPolicy       ?policy .
    kg:Metformin rdf:type           ?medType .
    ?policy      kg:coversMedicationType  ?medType .
}
"""
