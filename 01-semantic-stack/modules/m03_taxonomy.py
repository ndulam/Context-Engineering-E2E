import streamlit as st
import plotly.express as px
import pandas as pd
from shared.styles import css, LAYER_INFO

_INFO = LAYER_INFO[3]

PRODUCT_TAXONOMY = {
    "id": "Electronics", "parent": "", "label": "Electronics",
    "children": [{
        "id": "Computers", "parent": "Electronics", "label": "Computers",
        "children": [{
            "id": "Laptops", "parent": "Computers", "label": "Laptops",
            "children": [{
                "id": "Apple", "parent": "Laptops", "label": "Apple",
                "children": [{
                    "id": "MacBook", "parent": "Apple", "label": "MacBook",
                    "children": [
                        {"id": "MacBook Air",  "parent": "MacBook", "label": "MacBook Air",
                         "children": [
                             {"id": "MBA 13\" M5", "parent": "MacBook Air", "label": "13\" M5", "children": []},
                             {"id": "MBA 15\" M4", "parent": "MacBook Air", "label": "15\" M4", "children": []},
                         ]},
                        {"id": "MacBook Pro", "parent": "MacBook", "label": "MacBook Pro",
                         "children": [
                             {"id": "MBP 14\" M4 Pro", "parent": "MacBook Pro", "label": "14\" M4 Pro", "children": []},
                             {"id": "MBP 16\" M4 Max", "parent": "MacBook Pro", "label": "16\" M4 Max", "children": []},
                         ]},
                    ]
                }]
            }]
        }]
    }]
}

SUPPORT_TAXONOMY = [
    ("Support", ""), ("Hardware", "Support"), ("Software", "Support"), ("Account", "Support"),
    ("Battery", "Hardware"), ("Display", "Hardware"), ("Keyboard", "Hardware"),
    ("macOS", "Software"), ("Apps", "Software"),
    ("Billing", "Account"), ("Password", "Account"),
]

QUIZ = [
    {
        "q": "An enterprise uses taxonomy to classify MacBook Air as 'Electronics > Computers > Laptops > Apple > MacBook Air'. What is the PRIMARY benefit of this?",
        "options": [
            "It tells you the price of a MacBook Air",
            "It enables grouping and querying without enumerating every SKU",
            "It defines what a MacBook Air does",
            "It records who purchased a MacBook Air",
        ],
        "answer": "It enables grouping and querying without enumerating every SKU",
        "explanation": "Taxonomy creates queryable groupings. 'Show all Laptop sales' works because every laptop SKU is classified under Laptops — you don't need to list every model.",
    },
]


def _flatten(node, rows=None, depth=0):
    if rows is None:
        rows = []
    rows.append({"id": node["id"], "parent": node["parent"], "label": node["label"], "depth": depth})
    for child in node.get("children", []):
        _flatten(child, rows, depth + 1)
    return rows


def render():
    st.markdown(css(), unsafe_allow_html=True)
    color = _INFO["color"]
    st.markdown(
        f'<div class="layer-banner" style="background:{color}">'
        f'{_INFO["emoji"]} Layer 3 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    tab_concept, tab_demo, tab_code, tab_quiz = st.tabs(["Concept", "Interactive Demo", "Code", "Quiz"])

    with tab_concept:
        st.markdown("""
A **taxonomy** is a hierarchical classification system that organises concepts in strict parent-child
relationships. It answers the question: *"Where does this thing fit in the larger picture?"*

Unlike a flat tag list, a taxonomy creates *queryable groupings* — you can ask for all sales under
"Laptops" without enumerating every MacBook SKU.

### MacBook product taxonomy path
```
Electronics
  └── Computers
        └── Laptops
              └── Apple
                    └── MacBook
                          ├── MacBook Air
                          │     ├── 13" M5
                          │     └── 15" M4
                          └── MacBook Pro
                                ├── 14" M4 Pro
                                └── 16" M4 Max
```

### Key characteristics
        """)
        cols = st.columns(2)
        characteristics = [
            ("Single parent", "Each node has exactly one parent — strict hierarchy, no ambiguity."),
            ("Queryable rollup", "Aggregations propagate upward: SKU → MacBook Air → MacBook → Laptops."),
            ("Multiple taxonomies", "The same product sits in different taxonomies: product catalog, accounting classification, regulatory taxonomy."),
            ("No relationships", "Taxonomy only defines *what a thing is*, not *how it connects* to other things (that's ontology)."),
        ]
        for i, (title, desc) in enumerate(characteristics):
            with cols[i % 2]:
                st.markdown(f'<div class="concept-box" style="border-color:{color}"><b>{title}</b><br>{desc}</div>',
                             unsafe_allow_html=True)

        st.markdown('<div class="breaks-box">⚠️ <b>What breaks without this layer?</b><br>'
                    'Queries require hard-coded SKU lists. Adding a new MacBook model means updating '
                    'every report and dashboard manually. Cross-product roll-ups become brittle '
                    'SQL WHERE clauses instead of taxonomy traversals.</div>', unsafe_allow_html=True)

    with tab_demo:
        st.markdown("### Product Taxonomy — Interactive Treemap")
        rows = _flatten(PRODUCT_TAXONOMY)
        df = pd.DataFrame(rows)
        fig = px.treemap(
            df, ids="id", names="label", parents="parent",
            color="depth",
            color_continuous_scale=["#E67E22", "#F39C12", "#F7DC6F", "#FDEBD0"],
            title="MacBook Product Taxonomy",
        )
        fig.update_layout(height=450, margin=dict(l=10, r=10, t=40, b=10))
        fig.update_traces(textfont_size=14)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Click any node to drill into it. The path from root to leaf is the taxonomy.")

        st.markdown("---")
        st.markdown("### Support Category Taxonomy")
        support_df = pd.DataFrame(SUPPORT_TAXONOMY, columns=["id", "parent"])
        support_df["label"] = support_df["id"]
        fig2 = px.treemap(support_df, ids="id", names="label", parents="parent",
                          color_discrete_sequence=px.colors.qualitative.Set2,
                          title="Customer Support Taxonomy")
        fig2.update_layout(height=300, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig2, use_container_width=True)
        st.caption("Enterprises maintain multiple taxonomies simultaneously for the same assets.")

        st.markdown("---")
        st.markdown("### Query a taxonomy path")
        target = st.selectbox("Select a product", ["MBA 13\" M5", "MBA 15\" M4", "MBP 14\" M4 Pro", "MBP 16\" M4 Max"])
        paths = {
            'MBA 13" M5':    "Electronics → Computers → Laptops → Apple → MacBook → MacBook Air → 13\" M5",
            'MBA 15" M4':    "Electronics → Computers → Laptops → Apple → MacBook → MacBook Air → 15\" M4",
            'MBP 14" M4 Pro':"Electronics → Computers → Laptops → Apple → MacBook → MacBook Pro → 14\" M4 Pro",
            'MBP 16" M4 Max':"Electronics → Computers → Laptops → Apple → MacBook → MacBook Pro → 16\" M4 Max",
        }
        st.success(f"**Full taxonomy path:** {paths.get(target, 'N/A')}")

    with tab_code:
        st.markdown("### Building a taxonomy in Python with anytree")
        st.code('''
from anytree import Node, RenderTree
from anytree.search import find_by_attr

# Build the taxonomy tree
electronics = Node("Electronics")
computers   = Node("Computers",  parent=electronics)
laptops     = Node("Laptops",    parent=computers)
apple       = Node("Apple",      parent=laptops)
macbook     = Node("MacBook",    parent=apple)
mba         = Node("MacBook Air",parent=macbook)
mbp         = Node("MacBook Pro",parent=macbook)
mba_13_m5   = Node("MBA 13\\" M5", parent=mba)
mba_15_m4   = Node("MBA 15\\" M4", parent=mba)

# Print the tree
for pre, _, node in RenderTree(electronics):
    print(f"{pre}{node.name}")

# Get the full path for any leaf
leaf = find_by_attr(electronics, "MBA 13\\" M5")
path = " → ".join(n.name for n in leaf.path)
print(path)
# Electronics → Computers → Laptops → Apple → MacBook → MacBook Air → MBA 13" M5

# Roll-up: find all MacBook Air models
from anytree import LevelOrderIter
mba_models = [n.name for n in LevelOrderIter(mba) if n.is_leaf]
print(mba_models)
# ['MBA 13" M5', 'MBA 15" M4']
''', language="python")

    with tab_quiz:
        st.markdown("### Test your understanding")
        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio("", q["options"], key=f"m3_q{i}", index=None, label_visibility="collapsed")
            if choice:
                if choice == q["answer"]:
                    st.markdown(f'<div class="quiz-correct">✅ Correct! {q["explanation"]}</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="quiz-incorrect">❌ Not quite. {q["explanation"]}</div>', unsafe_allow_html=True)
