"""
Generates one Jupyter notebook per layer from the standalone scripts.

Run: python create_notebooks.py
Output: notebooks/01_metadata.ipynb through 06_context.ipynb
"""
import os
import re
import nbformat as nbf

SCRIPTS_DIR = os.path.join(os.path.dirname(__file__), "scripts")
NOTEBOOKS_DIR = os.path.join(os.path.dirname(__file__), "notebooks")
os.makedirs(NOTEBOOKS_DIR, exist_ok=True)

NOTEBOOKS = [
    {
        "script": "01_metadata.py",
        "title": "Layer 1: Metadata",
        "description": (
            "Metadata describes data assets. It tells you WHERE data lives, HOW healthy it is, "
            "WHO owns it, and WHAT it represents organisationally — without telling you what it MEANS. "
            "We explore the four types of metadata using the MacBook e-commerce domain."
        ),
        "sections": [
            ("Load the metadata asset", "import json\nwith open('../data/macbook_metadata.json') as f:\n    asset = json.load(f)\nprint('Asset loaded:', asset['asset_name'])"),
            ("Technical Metadata", "tech = asset['technical_metadata']\nprint(f\"Table: {tech['table_name']}\")\nprint(f\"Rows: {tech['row_count']:,}\")\nprint(f\"Format: {tech['format']}\")\nfor col in tech['columns'][:5]:\n    print(f\"  {col['name']}: {col['type']} {'NOT NULL' if not col['nullable'] else 'NULL'}\")"),
            ("Operational Metadata", "ops = asset['operational_metadata']\nprint(f\"Last updated  : {ops['last_updated']}\")\nprint(f\"Update freq   : {ops['update_frequency']}\")\nprint(f\"Error rate    : {ops['error_rate_pct']}%\")\nprint(f\"Availability  : {ops['availability_pct']}%\")"),
            ("Social Metadata", "soc = asset['social_metadata']\nprint(f\"Owner        : {soc['owner']}\")\nprint(f\"Steward      : {soc['steward']}\")\nprint(f\"Certification: {soc['certification']}\")\nprint(f\"Rating       : {soc['rating']} / 5.0\")\nprint(f\"Usage 30d    : {soc['usage_count_30d']:,} queries\")"),
            ("Business Metadata", "biz = asset['business_metadata']\nprint(f\"Domain      : {biz['domain']} > {biz['subdomain']}\")\nprint(f\"Description : {biz['description']}\")\nprint(f\"Sensitivity : {biz['sensitivity']}\")\nprint(f\"Glossary    : {', '.join(biz['glossary_terms'])}\")"),
            ("Key insight", "print('Metadata alone does NOT tell you what data MEANS.')\nprint('That is the job of Layer 2: Semantics.')\nprint('')\nprint('Metadata answers: WHERE? HOW BIG? WHO OWNS IT? IS IT FRESH?')"),
        ],
    },
    {
        "script": "02_semantics.py",
        "title": "Layer 2: Semantics",
        "description": (
            "Semantics is the governed meaning attached to data. Same column, different meanings "
            "— semantics makes data unambiguous for both humans and AI agents."
        ),
        "sections": [
            ("Business glossary", "GLOSSARY = {\n    'Active Customer': 'Customer with at least one purchase in last 90 days.',\n    'Net Revenue': 'Gross revenue minus returns, discounts, and taxes.',\n    'Return Rate': 'Returned orders / delivered orders × 100, rolling 30d.',\n    'Delivered Sale': 'Order with status=DELIVERED and no active return within 30d.',\n}\nfor term, defn in GLOSSARY.items():\n    print(f'{term}: {defn}')"),
            ("Canonical metric definitions", "METRICS = {\n    'net_revenue': {\n        'name': 'MacBook Net Revenue',\n        'formula': \"SUM(price) FILTER (status='DELIVERED' AND return_flag=FALSE)\",\n        'grain': 'Daily',\n    },\n    'return_rate': {\n        'name': 'Return Rate %',\n        'formula': 'COUNT(returns) / COUNT(delivered) * 100',\n        'grain': 'Rolling 30d',\n    },\n}\nfor k, m in METRICS.items():\n    print(f\"{m['name']}: {m['formula']}\")"),
            ("Apply semantics to sample data", "from datetime import date\n\ndef is_delivered_sale(order):\n    if order['status'] != 'DELIVERED': return False\n    return not order['return_flag']\n\norders = [\n    {'order_id': '99887', 'price': 1299.0, 'status': 'DELIVERED', 'return_flag': False},\n    {'order_id': '99001', 'price': 1699.0, 'status': 'DELIVERED', 'return_flag': False},\n    {'order_id': '88500', 'price': 1299.0, 'status': 'RETURNED',  'return_flag': True},\n]\n\nnet_revenue = sum(o['price'] for o in orders if is_delivered_sale(o))\nprint(f'Net Revenue (using governed definition): ${net_revenue:,.2f}')"),
            ("The consistency problem", "print('Same table. Three teams. Three numbers:')\nprint(f'  Finance    : $1,234,567  (includes in-transit)')\nprint(f'  Sales      : $1,189,432  (excludes returns, includes pending)')\nprint(f'  Analytics  : $1,156,010  (delivered + 30-day cleared)')\nprint()\nprint('Without semantics: AI agents scale inconsistency, not clarity.')"),
        ],
    },
    {
        "script": "03_taxonomy.py",
        "title": "Layer 3: Taxonomy",
        "description": (
            "Taxonomy is a hierarchical parent-child classification system. "
            "It creates queryable groupings without requiring you to enumerate every instance."
        ),
        "sections": [
            ("Install anytree", "# Run: pip install anytree\nfrom anytree import Node, RenderTree\nfrom anytree.search import find_by_attr"),
            ("Build product taxonomy", "electronics = Node('Electronics')\ncomputers   = Node('Computers',   parent=electronics)\nlaptops     = Node('Laptops',     parent=computers)\napple       = Node('Apple',       parent=laptops)\nmacbook     = Node('MacBook',     parent=apple)\nmba         = Node('MacBook Air', parent=macbook)\nmbp         = Node('MacBook Pro', parent=macbook)\nNode('MBA 13\" M5',    parent=mba)\nNode('MBA 15\" M4',    parent=mba)\nNode('MBP 14\" M4Pro', parent=mbp)\n\nfor pre, _, node in RenderTree(electronics):\n    print(f'{pre}{node.name}')"),
            ("Taxonomy path lookup", "leaf = find_by_attr(electronics, 'MBA 13\" M5')\npath = ' → '.join(n.name for n in leaf.path)\nprint('Full path:', path)\nprint('Depth:', leaf.depth)"),
            ("Roll-up queries", "from anytree import LevelOrderIter\n\ndef all_leaves(node):\n    return [n.name for n in LevelOrderIter(node) if n.is_leaf]\n\nprint('All MacBook Air models:', all_leaves(mba))\nprint('All MacBook models:',     all_leaves(macbook))\nprint('All Apple laptops:',      all_leaves(apple))"),
            ("Key insight", "print('Taxonomy = WHERE does this fit in the hierarchy?')\nprint('It does NOT capture how things RELATE to each other.')\nprint('That is the job of Layer 4: Ontology.')"),
        ],
    },
    {
        "script": "04_ontology.py",
        "title": "Layer 4: Ontology",
        "description": (
            "An ontology formally models entities, their attributes, and the relationships between them. "
            "It is the schema that the knowledge graph (Layer 5) is populated against."
        ),
        "sections": [
            ("Install rdflib", "# Run: pip install rdflib\nfrom rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal, XSD"),
            ("Load the pre-built ontology", "g = Graph()\ng.parse('../data/ecommerce_ontology.ttl', format='turtle')\nprint(f'Loaded {len(g)} triples')"),
            ("Query classes", "q = '''\nPREFIX owl:  <http://www.w3.org/2002/07/owl#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\nSELECT ?label WHERE { ?c a owl:Class ; rdfs:label ?label . } ORDER BY ?label\n'''\nprint('Classes (Entities):')\nfor row in g.query(q):\n    print(f'  • {row.label}')"),
            ("Query relationships", "q = '''\nPREFIX owl:  <http://www.w3.org/2002/07/owl#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\nSELECT ?label ?domain ?range WHERE {\n    ?p a owl:ObjectProperty ; rdfs:label ?label ;\n       rdfs:domain ?d ; rdfs:range ?r .\n    ?d rdfs:label ?domain . ?r rdfs:label ?range .\n}\n'''\nprint('Relationships:')\nfor row in g.query(q):\n    print(f'  {row.domain} --[{row.label}]--> {row.range}')"),
            ("Build a minimal ontology programmatically", "EX = Namespace('http://ecommerce.example.com/ontology#')\ng2 = Graph()\ng2.bind('ex', EX)\nfor cls in ['Customer', 'Product', 'Order']:\n    g2.add((EX[cls], RDF.type, OWL.Class))\n    g2.add((EX[cls], RDFS.label, Literal(cls)))\ng2.add((EX.places, RDF.type, OWL.ObjectProperty))\ng2.add((EX.places, RDFS.domain, EX.Customer))\ng2.add((EX.places, RDFS.range,  EX.Order))\ng2.add((EX.places, RDFS.label,  Literal('places')))\nprint(g2.serialize(format='turtle'))"),
        ],
    },
    {
        "script": "05_knowledge_graph.py",
        "title": "Layer 5: Knowledge Graph",
        "description": (
            "A knowledge graph is the ontology populated with real data. "
            "Nodes are specific entity instances; edges are real relationships. "
            "Multi-hop queries traverse relationships natively without JOIN chains."
        ),
        "sections": [
            ("Install networkx", "# Run: pip install networkx\nimport json, networkx as nx"),
            ("Load the knowledge graph", "with open('../data/knowledge_graph.json') as f:\n    data = json.load(f)\n\nG = nx.DiGraph()\nfor n in data['nodes']: G.add_node(n['id'], **n)\nfor e in data['edges']: G.add_edge(e['source'], e['target'], relation=e['relation'], label=e['label'])\n\nprint(f'Nodes: {G.number_of_nodes()}  Edges: {G.number_of_edges()}')"),
            ("Inspect a specific entity", "node = G.nodes['C-12345']\nprint(f\"Type  : {node['type']}\")\nprint(f\"Label : {node['label']}\")\nfor k, v in node['properties'].items():\n    print(f'  {k}: {v}')"),
            ("Multi-hop traversal", "# Traverse: C-12345 → O-99887 → P-MBA13M5 → W-C02XYZ\npath = ['C-12345', 'O-99887', 'P-MBA13M5', 'W-C02XYZ']\nfor i, nid in enumerate(path):\n    label = G.nodes[nid]['label']\n    ntype = G.nodes[nid]['type']\n    if i < len(path)-1:\n        edge = G.get_edge_data(nid, path[i+1])\n        print(f'  [{ntype}] {label} --[{edge[\"label\"]}]-->')\n    else:\n        print(f'  [{ntype}] {label}')"),
            ("Multi-hop query — open tickets", "results = []\nfor node in G.nodes:\n    if G.nodes[node].get('type') != 'Customer': continue\n    for _, ticket, _ in G.out_edges(node, data=True):\n        if G.nodes[ticket].get('type') == 'SupportTicket':\n            if G.nodes[ticket].get('properties', {}).get('status') == 'OPEN':\n                results.append(G.nodes[node]['label'])\nprint('Customers with open tickets:', results)"),
            ("Shortest path", "path = nx.shortest_path(G.to_undirected(), 'C-12345', 'W-C02XYZ')\nlabels = [G.nodes[n]['label'] for n in path]\nprint(' → '.join(labels))"),
        ],
    },
    {
        "script": "06_context.py",
        "title": "Layer 6: Context",
        "description": (
            "Context is the runtime assembly of situational awareness across all layers. "
            "An AI agent dynamically pulls exactly the right information for the moment, "
            "using the ECL pattern: Extract → Context → Link."
        ),
        "sections": [
            ("Setup", "import os\nfrom dotenv import load_dotenv\nload_dotenv()  # loads OPENAI_API_KEY from .env\nfrom openai import OpenAI\nclient = OpenAI(api_key=os.getenv('OPENAI_API_KEY', ''))"),
            ("Define context sources", "SOURCES = {\n    'Purchase History': 'Order #99887 — MacBook Air 13\" M5 — $1,299 — DELIVERED May 17 2026',\n    'Warranty Status':  'Serial C02XYZ123 — AppleCare+ — Active until May 17, 2029',\n    'Open Tickets':     'T-7001 — OPEN — Battery draining after software update',\n    'Product Docs':     'KB-2026-0412: macOS 15.3.1 causes battery drain. Fix: update to 15.3.2',\n}\n\ndef assemble(sources):\n    return '\\n\\n'.join(f'=== {k} ===\\n{v}' for k, v in sources.items())\n\ncontext = assemble(SOURCES)\nprint(f'Context assembled: {len(context)} characters from {len(SOURCES)} sources')"),
            ("Full context AI call", "question = 'My MacBook Air M5 battery is draining really fast. What is happening?'\n\nresponse = client.chat.completions.create(\n    model='gpt-4o-mini',\n    messages=[\n        {'role': 'system', 'content': 'You are a customer support AI. Use only the provided context.'},\n        {'role': 'user',   'content': f'Context:\\n{context}\\n\\nQuestion: {question}'},\n    ],\n    max_tokens=400,\n    temperature=0.3,\n)\nprint(response.choices[0].message.content)"),
            ("Minimal context — notice the difference", "minimal = assemble({'Purchase History': SOURCES['Purchase History']})\nminimal_response = client.chat.completions.create(\n    model='gpt-4o-mini',\n    messages=[\n        {'role': 'system', 'content': 'You are a customer support AI. Use only the provided context.'},\n        {'role': 'user',   'content': f'Context:\\n{minimal}\\n\\nQuestion: {question}'},\n    ],\n    max_tokens=300,\n    temperature=0.3,\n)\nprint('--- Minimal context response ---')\nprint(minimal_response.choices[0].message.content)"),
            ("The full stack in action", "print('Each layer contributed:')\nstack = [\n    (1, 'Metadata',        'Found the right certified, fresh table'),\n    (2, 'Semantics',       'Confirmed Delivered Sale definition'),\n    (3, 'Taxonomy',        'Classified device to find KB articles'),\n    (4, 'Ontology',        'Traversal schema: Customer→Order→Product→Warranty'),\n    (5, 'Knowledge Graph', 'Real 4-hop traversal to fetch warranty'),\n    (6, 'Context',         'KB article + warranty + ticket → specific answer'),\n]\nfor layer, name, contrib in stack:\n    print(f'  Layer {layer} ({name:<18}): {contrib}')"),
        ],
    },
]


def make_notebook(nb_def: dict) -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    cells = []

    cells.append(nbf.v4.new_markdown_cell(
        f"# {nb_def['title']}\n\n{nb_def['description']}\n\n"
        f"---\n*Part of the Semantic Stack teaching series.*"
    ))
    cells.append(nbf.v4.new_code_cell(
        "# Install dependencies if needed\n"
        "# !pip install networkx pyvis rdflib openai anytree python-dotenv plotly anytree"
    ))

    for section_title, code in nb_def["sections"]:
        cells.append(nbf.v4.new_markdown_cell(f"## {section_title}"))
        cells.append(nbf.v4.new_code_cell(code))

    cells.append(nbf.v4.new_markdown_cell(
        "---\n**Next:** Move to the next notebook in the series."
    ))

    nb.cells = cells
    return nb


def main():
    for i, nb_def in enumerate(NOTEBOOKS, 1):
        nb = make_notebook(nb_def)
        filename = f"{i:02d}_{nb_def['title'].split(':')[1].strip().lower().replace(' ', '_')}.ipynb"
        out_path = os.path.join(NOTEBOOKS_DIR, filename)
        with open(out_path, "w", encoding="utf-8") as f:
            nbf.write(nb, f)
        print(f"Created: notebooks/{filename}")

    print(f"\nAll {len(NOTEBOOKS)} notebooks written to ./notebooks/")
    print("Open with: jupyter lab notebooks/")


if __name__ == "__main__":
    main()
