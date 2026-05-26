"""
[LAYER 3]: Taxonomy
─────────────────
Run: python scripts/03_taxonomy.py
Requires: pip install anytree
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    from anytree import Node, RenderTree
    from anytree.search import find_by_attr, findall_by_attr
    HAS_ANYTREE = True
except ImportError:
    HAS_ANYTREE = False

DIVIDER = "─" * 60


def section(title):
    print(f"\n{DIVIDER}\n  {title}\n{DIVIDER}")


def build_product_taxonomy() -> "Node":
    electronics = Node("Electronics")
    computers   = Node("Computers",    parent=electronics)
    laptops     = Node("Laptops",      parent=computers)
    desktops    = Node("Desktops",     parent=computers)
    apple       = Node("Apple",        parent=laptops)
    windows_pc  = Node("Windows PCs",  parent=laptops)
    macbook     = Node("MacBook",      parent=apple)
    mba         = Node("MacBook Air",  parent=macbook)
    mbp         = Node("MacBook Pro",  parent=macbook)
    Node("MBA 13\" M5",   parent=mba)
    Node("MBA 15\" M4",   parent=mba)
    Node("MBP 14\" M4Pro",parent=mbp)
    Node("MBP 16\" M4Max",parent=mbp)
    Node("MacBook Pro 13 M2", parent=macbook)  # legacy model
    return electronics


def build_support_taxonomy() -> "Node":
    support  = Node("Support")
    hardware = Node("Hardware", parent=support)
    software = Node("Software", parent=support)
    account  = Node("Account",  parent=support)
    Node("Battery",  parent=hardware)
    Node("Display",  parent=hardware)
    Node("Keyboard", parent=hardware)
    Node("macOS",    parent=software)
    Node("Apps",     parent=software)
    Node("Billing",  parent=account)
    Node("Password", parent=account)
    return support


def get_path(node) -> str:
    return " → ".join(n.name for n in node.path)


def get_all_leaves(node) -> list:
    return [n for n in node.descendants if n.is_leaf]


def rollup_query(root, target_name: str) -> list:
    target = find_by_attr(root, target_name)
    if target is None:
        return []
    return get_all_leaves(target)


def main():
    print("\n[tree]  LAYER 3: TAXONOMY")
    print("Taxonomy = hierarchical parent-child classification.")
    print("Answers: 'Where does this thing fit in the larger picture?'")
    print("Creates queryable groupings WITHOUT enumerating every instance.")

    if not HAS_ANYTREE:
        print("\nWARNING  anytree not installed. Run: pip install anytree")
        return

    root = build_product_taxonomy()
    support_root = build_support_taxonomy()

    section("PRODUCT TAXONOMY TREE")
    for pre, _, node in RenderTree(root):
        marker = "[pkg]" if node.is_leaf else "[dir]"
        print(f"  {pre}{marker} {node.name}")

    section("TAXONOMY PATH LOOKUPS")
    test_nodes = ["MBA 13\" M5", "MBA 15\" M4", "MBP 14\" M4Pro", "MBP 16\" M4Max"]
    for name in test_nodes:
        node = find_by_attr(root, name)
        if node:
            print(f"\n  {name}")
            print(f"    Path  : {get_path(node)}")
            print(f"    Depth : {node.depth}")

    section("ROLL-UP QUERIES — find all leaf nodes under a category")
    queries = ["MacBook Air", "MacBook", "Apple", "Laptops"]
    for q in queries:
        leaves = rollup_query(root, q)
        leaf_names = [n.name for n in leaves]
        print(f"\n  All models under '{q}':")
        for leaf in leaf_names:
            print(f"    • {leaf}")

    section("SUPPORT TAXONOMY")
    for pre, _, node in RenderTree(support_root):
        marker = "[ticket]" if node.is_leaf else "📂"
        print(f"  {pre}{marker} {node.name}")

    section("THE MULTIPLE TAXONOMY PROBLEM")
    print("\n  The same MacBook Air 13\" M5 appears in multiple taxonomies simultaneously:")
    print("    Product catalog  : Electronics → Computers → Laptops → Apple → MacBook Air")
    print("    Accounting       : Capital Assets → Technology → Computing Devices → Portable")
    print("    Regulatory       : Electronics → WEEE Category 3 → Portable Computing")
    print("    Support category : Hardware → Laptops → Apple → MacBook Air")
    print("\n  Enterprises manage all of these in parallel.")

    section("KEY INSIGHT")
    print("  Taxonomy classifies WHAT a thing is (its place in a hierarchy).")
    print("  It does NOT capture HOW things RELATE to each other — that is the Ontology ([LAYER 4]).")
    print(f"\n{DIVIDER}\n  Next: python scripts/04_ontology.py\n{DIVIDER}\n")


if __name__ == "__main__":
    main()
