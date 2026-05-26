"""
[LAYER 2]: Semantics
──────────────────
Run: python scripts/02_semantics.py
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import date, timedelta

DIVIDER = "─" * 60

GLOSSARY = {
    "Active Customer": {
        "definition": "A customer with at least one completed purchase in the last 90 days.",
        "owner": "Sales Analytics",
        "approved": "2026-01-10",
    },
    "Net Revenue": {
        "definition": "Gross revenue minus returns, discounts, and taxes for a given period.",
        "owner": "Finance",
        "approved": "2025-08-15",
    },
    "Return Rate": {
        "definition": "Returned orders / total delivered orders × 100, rolling 30 days.",
        "owner": "Operations",
        "approved": "2025-11-01",
    },
    "Delivered Sale": {
        "definition": "Order with status=DELIVERED and no active return within 30 days.",
        "owner": "Sales Analytics",
        "approved": "2026-01-10",
    },
}

METRICS = {
    "net_revenue": {
        "name": "MacBook Net Revenue",
        "formula": "SUM(price) FILTER (status='DELIVERED' AND return_flag=FALSE)",
        "grain": "Daily",
        "owner": "Finance",
    },
    "return_rate": {
        "name": "Return Rate %",
        "formula": "COUNT(order_id WHERE return_flag=TRUE) / COUNT(order_id WHERE status='DELIVERED') * 100",
        "grain": "Rolling 30d",
        "owner": "Operations",
    },
    "active_customers": {
        "name": "Active Customer Count",
        "formula": "COUNT(DISTINCT customer_id WHERE last_purchase_date >= CURRENT_DATE - 90)",
        "grain": "Daily snapshot",
        "owner": "Sales Analytics",
    },
}

SAMPLE_ORDERS = [
    {"order_id": "99887", "customer_id": "C-12345", "price": 1299.00, "status": "DELIVERED",
     "return_flag": False, "order_date": date(2026, 5, 17), "return_date": None},
    {"order_id": "99001", "customer_id": "C-11111", "price": 1699.00, "status": "DELIVERED",
     "return_flag": False, "order_date": date(2026, 5, 10), "return_date": None},
    {"order_id": "88500", "customer_id": "C-22222", "price": 1299.00, "status": "RETURNED",
     "return_flag": True, "order_date": date(2026, 4, 2), "return_date": date(2026, 4, 25)},
]


def section(title):
    print(f"\n{DIVIDER}\n  {title}\n{DIVIDER}")


def is_active_customer(last_purchase_date: date) -> bool:
    return (date.today() - last_purchase_date).days <= 90


def is_delivered_sale(order: dict) -> bool:
    if order["status"] != "DELIVERED":
        return False
    if order["return_flag"] and order["return_date"]:
        return (date.today() - order["return_date"]).days > 30
    return not order["return_flag"]


def calc_net_revenue(orders: list[dict]) -> float:
    return sum(o["price"] for o in orders if is_delivered_sale(o))


def calc_return_rate(orders: list[dict]) -> float:
    delivered = [o for o in orders if o["status"] == "DELIVERED"]
    returned = [o for o in delivered if o["return_flag"]]
    return (len(returned) / len(delivered) * 100) if delivered else 0.0


def main():
    print("\n[chat]  LAYER 2: SEMANTICS")
    print("Semantics = the MEANING attached to data.")
    print("Same column value, different meanings — semantics makes data actionable for business users.")

    section("BUSINESS GLOSSARY — governed term definitions")
    for term, info in GLOSSARY.items():
        print(f"\n  📖 {term}")
        print(f"     Definition : {info['definition']}")
        print(f"     Owner      : {info['owner']}  |  Approved: {info['approved']}")

    section("CANONICAL METRIC DEFINITIONS — one formula for everyone")
    for key, m in METRICS.items():
        print(f"\n  📐 {m['name']}  ({m['grain']}, owner: {m['owner']})")
        print(f"     Formula: {m['formula']}")

    section("APPLYING SEMANTICS — calculating metrics from sample data")
    print(f"\n  {'Order':<10} {'Status':<12} {'Return?':<10} {'Price':>10} {'Delivered Sale?':<18}")
    print("  " + "─" * 58)
    for o in SAMPLE_ORDERS:
        is_sale = is_delivered_sale(o)
        print(f"  {o['order_id']:<10} {o['status']:<12} {str(o['return_flag']):<10} "
              f"${o['price']:>8,.2f} {'YES YES' if is_sale else 'NO NO'}")

    net_rev = calc_net_revenue(SAMPLE_ORDERS)
    ret_rate = calc_return_rate(SAMPLE_ORDERS)
    print(f"\n  [chart] Net Revenue    : ${net_rev:,.2f}")
    print(f"  [chart] Return Rate    : {ret_rate:.1f}%")

    section("THE CONSISTENCY PROBLEM — without a semantic layer")
    print("\n  Same macbook_sales table. Three teams. Three answers:")
    print(f"    Finance reports  : ${1_234_567:,}  (includes in-transit orders)")
    print(f"    Sales reports    : ${1_189_432:,}  (excludes returns, includes pending)")
    print(f"    Analytics reports: ${1_156_010:,}  (delivered + 30-day cleared only)")
    print("\n  All defensible. All different. AI agents cannot reconcile this.")
    print('  → "AI will not solve our consistency problem — it will SCALE it."')

    section("KEY INSIGHT")
    print("  Semantics = governed meaning, not just descriptions.")
    print("  One definition, one formula, one answer — for humans AND AI agents.")
    print(f"\n{DIVIDER}\n  Next: python scripts/03_taxonomy.py\n{DIVIDER}\n")


if __name__ == "__main__":
    main()
