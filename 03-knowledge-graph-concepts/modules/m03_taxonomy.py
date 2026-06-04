"""Module 3 — Taxonomy"""
import streamlit as st
import plotly.graph_objects as go

from shared.styles import css, MODULE_INFO
from shared.rdf_utils import load_ontology, get_class_hierarchy, get_taxonomy_tree, uri_label, KG


def _hierarchy_tree_fig(hierarchy: dict, root_uri: str, title: str, color: str) -> go.Figure:
    """Build a top-down tree figure for a given root class."""
    tree = get_taxonomy_tree(None, root_uri) if False else _build_tree_from_hierarchy(hierarchy, root_uri)

    nodes_x, nodes_y, node_labels, node_hover = [], [], [], []
    edges_x, edges_y = [], []

    def _layout(node: dict, x: float, y: float, x_span: float):
        node["_x"] = x
        node["_y"] = y
        children = node.get("children", [])
        if children:
            step = x_span / len(children)
            start = x - x_span / 2 + step / 2
            for i, child in enumerate(children):
                cx = start + i * step
                cy = y - 1.2
                edges_x.extend([x, cx, None])
                edges_y.extend([y, cy, None])
                _layout(child, cx, cy, step * 0.9)

    _layout(tree, 0, 0, 8)

    def _collect(node):
        nodes_x.append(node["_x"])
        nodes_y.append(node["_y"])
        node_labels.append(node["label"])
        node_hover.append(f"<b>{node['label']}</b><br>{node['uri'].split('/')[-1]}")
        for child in node.get("children", []):
            _collect(child)

    _collect(tree)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=edges_x, y=edges_y,
        mode="lines",
        line=dict(color="#aaa", width=1.5),
        hoverinfo="none", showlegend=False,
    ))
    fig.add_trace(go.Scatter(
        x=nodes_x, y=nodes_y,
        mode="markers+text",
        marker=dict(size=28, color=color, line=dict(color="#fff", width=2)),
        text=node_labels,
        textposition="middle center",
        textfont=dict(size=10, color="white"),
        hovertext=node_hover,
        hoverinfo="text",
        showlegend=False,
    ))
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color="#2C3E50"), x=0.5),
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        height=280, margin=dict(l=10, r=10, t=40, b=10),
    )
    return fig


def _build_tree_from_hierarchy(hierarchy: dict, root_uri: str) -> dict:
    label = uri_label(root_uri)
    children_uris = hierarchy.get(root_uri, [])
    children = [_build_tree_from_hierarchy(hierarchy, c) for c in sorted(children_uris)]
    return {"uri": root_uri, "label": label, "children": children}


def _combined_hierarchy_fig(hierarchy: dict) -> go.Figure:
    """Single figure showing both condition and medication trees side by side."""
    # Collect nodes + edges for both trees
    all_nodes = []  # (x, y, label, color)
    all_edges_x, all_edges_y = [], []

    def _place(node, x, y, x_span, color):
        node["_x"] = x
        node["_y"] = y
        all_nodes.append((x, y, node["label"], color))
        children = node.get("children", [])
        if children:
            step = x_span / len(children)
            start = x - x_span / 2 + step / 2
            for i, child in enumerate(children):
                cx = start + i * step
                cy = y - 1.4
                all_edges_x.extend([x, cx, None])
                all_edges_y.extend([y, cy, None])
                _place(child, cx, cy, step * 0.85, color)

    cond_root = str(KG) + "MedicalCondition"
    med_root  = str(KG) + "Medication"

    cond_tree = _build_tree_from_hierarchy(hierarchy, cond_root)
    med_tree  = _build_tree_from_hierarchy(hierarchy, med_root)

    _place(cond_tree, -4.5, 0, 7,   "#2471A3")
    _place(med_tree,   4.5, 0, 7,   "#1E8449")

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=all_edges_x, y=all_edges_y,
        mode="lines", line=dict(color="#bbb", width=1.5),
        hoverinfo="none", showlegend=False,
    ))

    xs = [n[0] for n in all_nodes]
    ys = [n[1] for n in all_nodes]
    labels = [n[2] for n in all_nodes]
    colors = [n[3] for n in all_nodes]

    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="markers+text",
        marker=dict(size=24, color=colors, line=dict(color="#fff", width=2)),
        text=labels, textposition="middle center",
        textfont=dict(size=9, color="white"),
        hoverinfo="text", showlegend=False,
    ))

    # Legend annotations
    fig.add_annotation(x=-4.5, y=0.6, text="<b>Medical Conditions</b>",
                       showarrow=False, font=dict(size=13, color="#2471A3"))
    fig.add_annotation(x=4.5, y=0.6, text="<b>Medications</b>",
                       showarrow=False, font=dict(size=13, color="#1E8449"))

    fig.update_layout(
        title=dict(text="Healthcare Taxonomy — is-a Hierarchy",
                   font=dict(size=14, color="#2C3E50"), x=0.5),
        xaxis=dict(visible=False, range=[-10, 10]),
        yaxis=dict(visible=False),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        height=400, margin=dict(l=10, r=10, t=50, b=10),
    )
    return fig


def render():
    info = MODULE_INFO[3]
    st.markdown(css(), unsafe_allow_html=True)
    st.markdown(
        f'<div class="module-banner" style="background:{info["color"]}">'
        f'{info["emoji"]} Module 3 — <b>{info["name"]}</b>: {info["tagline"]}'
        f'</div>', unsafe_allow_html=True
    )

    g = load_ontology()
    hierarchy = get_class_hierarchy(g)

    tab1, tab2, tab3, tab4 = st.tabs(["📋 Concept", "🌳 The Trees", "⚖️ Compare", "🧠 Quiz"])

    with tab1:
        st.markdown("### What is a taxonomy?")
        st.markdown("""
A **taxonomy** adds the *is-a* relationship to a shared vocabulary.

A shared vocabulary tells you that `Patient` and `Member` both mean **Person**.
A taxonomy tells you that **Type 2 Diabetes** *is a* **Diabetes** *is a* **Medical Condition**.

This is classification — a directed acyclic hierarchy where each child inherits
the meaning of every parent above it.
""")
        st.success(
            "**The fix for Vocabulary's limit:**\n\n"
            "When John's policy covers `Diabetes` (the parent class), and Type 2 Diabetes "
            "*is-a* Diabetes, a system with taxonomy knows coverage applies — "
            "without needing to list every subtype explicitly."
        )
        st.markdown("---")
        st.markdown("### Our taxonomy — two trees")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Medical Condition hierarchy**")
            st.markdown("""
```
MedicalCondition
├── Diabetes
│   ├── Type2Diabetes  ← John's diagnosis
│   └── Type1Diabetes  ← Alice's diagnosis
└── HeartDisease
    └── Hypertension   ← Bob's diagnosis
```
""")
        with col2:
            st.markdown("**Medication hierarchy**")
            st.markdown("""
```
Medication
├── DiabetesMedication   ← covered by John's policy
│   ├── OralAntidiabetic ← Metformin IS this
│   └── InsulinTherapy   ← Alice's Insulin IS this
└── CardiacMedication    ← Lisinopril IS this
```
""")

        st.markdown("---")
        st.warning(
            "**What a taxonomy does NOT do:**\n\n"
            "It classifies things. It does NOT encode *how* they relate across classes.\n\n"
            "It knows Metformin *is-a* OralAntidiabetic. "
            "It does NOT know Metformin *treats* Diabetes. "
            "That is a **relationship** — encoded in an Ontology (Module 4 onward) and "
            "surfaced by OWL inference (Module 5)."
        )

    with tab2:
        fig = _combined_hierarchy_fig(hierarchy)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")
        st.markdown("#### Explorer: trace any class up to its root")

        all_classes = sorted([
            uri_label(str(c))
            for c in g.subjects()
            if str(c).startswith(str(KG)) and uri_label(str(c)) not in
               ("Person", "HealthcareProvider", "InsurancePolicy")
        ])
        # Filter to actual taxonomy classes
        taxonomy_classes = [
            "Type2Diabetes", "Type1Diabetes", "Diabetes",
            "Hypertension", "HeartDisease", "MedicalCondition",
            "OralAntidiabetic", "InsulinTherapy", "DiabetesMedication",
            "CardiacMedication", "Medication",
        ]

        chosen = st.selectbox("Select a class:", taxonomy_classes, index=0)

        # Build ancestry chain
        def get_ancestry(cls_label: str) -> list[str]:
            uri = str(KG) + cls_label
            chain = [cls_label]
            visited = set()
            while True:
                if uri in visited:
                    break
                visited.add(uri)
                parents = [
                    str(p) for p in g.objects(
                        subject=__import__("rdflib").URIRef(uri),
                        predicate=__import__("rdflib").RDFS.subClassOf
                    )
                    if str(p).startswith(str(KG))
                ]
                if not parents:
                    break
                uri = parents[0]
                chain.append(uri_label(uri))
            return chain

        chain = get_ancestry(chosen)
        arrow_chain = " → ".join(chain)
        st.info(f"**Ancestry chain:** {arrow_chain}")

        # Show siblings
        parent_uri = str(KG) + chain[1] if len(chain) > 1 else None
        if parent_uri and parent_uri in hierarchy:
            siblings = [uri_label(s) for s in hierarchy[parent_uri] if uri_label(s) != chosen]
            if siblings:
                st.markdown(f"**Siblings under `{chain[1]}`:** " + ", ".join(f"`{s}`" for s in siblings))

        # Key insight for OWL
        if chosen in ("OralAntidiabetic", "DiabetesMedication", "Medication"):
            st.success(
                "**Key for Module 5 (OWL Inference):**\n\n"
                "Metformin is explicitly typed as `OralAntidiabetic`. "
                "Via the `subClassOf` chain, OWL-RL will *infer* that Metformin is also "
                "a `DiabetesMedication` and a `Medication` — without storing those facts explicitly. "
                "John's policy covers `DiabetesMedication`. "
                "**This is why inference is needed to answer his question.**"
            )

    with tab3:
        st.markdown("### Vocabulary vs Taxonomy")
        rows = [
            ("Capability",                  "Shared Vocabulary",        "Taxonomy"),
            ("─"*28,                        "─"*26,                     "─"*26),
            ("Define 'Person'",             "Yes — unified concept",    "Inherited from vocab"),
            ("Map Patient→Person",          "Yes — term mapping",       "Inherited from vocab"),
            ("Type2Diabetes is-a Diabetes", "No — just a term",         "Yes — subClassOf"),
            ("Diabetes is-a MedicalCond.",  "No",                       "Yes — subClassOf"),
            ("Coverage via parent class",   "No — must match exactly",  "Yes — hierarchy enables it"),
            ("New subtype added",           "Add a term mapping",       "Add subClassOf triple"),
            ("Query 'all Diabetes types'",  "Not possible",             "Traverse the hierarchy"),
            ("Inference needed?",           "No",                       "Yes (Module 5)"),
        ]
        for label, before, after in rows:
            st.markdown(f"`{label:<28}` | `{before:<26}` | `{after}`")

    with tab4:
        st.markdown("### Quiz — Module 3")
        q1 = st.radio(
            "What does a taxonomy add that a shared vocabulary does not?",
            [
                "Term definitions and source system mappings",
                "is-a (subClassOf) relationships that form a classification hierarchy",
                "Subject-predicate-object triple encoding",
                "Data quality validation rules",
            ], index=None
        )
        if q1:
            if "is-a" in q1:
                st.success("✅ Correct! A taxonomy classifies concepts into a parent–child hierarchy.")
            else:
                st.error("❌ A taxonomy's core contribution is the `rdfs:subClassOf` hierarchy — not definitions or data quality.")

        st.markdown("---")
        q2 = st.radio(
            "John's policy covers DiabetesMedication. Metformin is typed as OralAntidiabetic. "
            "What needs to happen for the policy to cover Metformin?",
            [
                "Metformin must be explicitly typed as DiabetesMedication in the data",
                "A new policy must be created for OralAntidiabetic",
                "OWL inference must traverse the subClassOf chain to infer Metformin is a DiabetesMedication",
                "The taxonomy must be deleted and rebuilt",
            ], index=None
        )
        if q2:
            if "OWL inference" in q2:
                st.success("✅ Correct! The taxonomy defines the chain. OWL inference (Module 5) traverses it.")
            else:
                st.error("❌ The taxonomy provides the subClassOf chain. OWL-RL inference materialises the implied type — no data change needed.")
