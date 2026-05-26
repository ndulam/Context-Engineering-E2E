"""
[LAYER 1]: Metadata
-----------------
Run: python scripts/01_metadata.py
"""
import json, sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "macbook_metadata.json")

DIVIDER = "─" * 60


def section(title: str):
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def main():
    print("\n[LAYER 1] METADATA")
    print("Metadata = data that describes other data assets.")
    print("It tells you WHERE data lives, HOW healthy it is, WHO owns it, and WHAT it means organisationally.")

    with open(DATA) as f:
        asset = json.load(f)

    section("TECHNICAL METADATA — structure, schema, format")
    tech = asset["technical_metadata"]
    print(f"  Table   : {tech['table_name']} ({tech['schema']}.{tech['database']})")
    print(f"  Format  : {tech['format']} | Compression: {tech['compression']}")
    print(f"  Rows    : {tech['row_count']:,} | Size: {tech['size_bytes'] / 1e6:.0f} MB")
    print(f"  Location: {tech['location']}")
    print(f"\n  Columns ({len(tech['columns'])}):")
    for col in tech["columns"]:
        nullable = "NULL" if col["nullable"] else "NOT NULL"
        print(f"    {col['name']:<20} {col['type']:<18} {nullable}")

    section("OPERATIONAL METADATA — freshness, health, SLA")
    ops = asset["operational_metadata"]
    print(f"  Last updated : {ops['last_updated']}")
    print(f"  Frequency    : {ops['update_frequency']}")
    print(f"  Avg pipeline : {ops['pipeline_duration_avg_s']}s  (p95: {ops['pipeline_duration_p95_s']}s)")
    print(f"  Error rate   : {ops['error_rate_pct']}%")
    print(f"  Availability : {ops['availability_pct']}%")
    print(f"  SLA breaches : {ops['sla_breach_count_30d']} (last 30d)")

    section("SOCIAL METADATA — ownership, ratings, usage")
    soc = asset["social_metadata"]
    print(f"  Owner        : {soc['owner']}")
    print(f"  Steward      : {soc['steward']}")
    print(f"  Certification: {soc['certification']} (since {soc['certification_date']})")
    print(f"  Rating       : {soc['rating']} / 5.0 ({soc['rating_count']} ratings)")
    print(f"  Usage 30d    : {soc['usage_count_30d']:,} queries by {soc['unique_users_30d']} users")
    print(f"  Endorsed by  : {', '.join(soc['endorsements'])}")
    print(f"  Tags         : {', '.join(soc['tags'])}")

    section("BUSINESS METADATA — domain, meaning, governance")
    biz = asset["business_metadata"]
    print(f"  Domain       : {biz['domain']} > {biz['subdomain']}")
    print(f"  Owner        : {biz['business_owner']}")
    print(f"  Description  : {biz['description']}")
    print(f"  Sensitivity  : {biz['sensitivity']}")
    print(f"  Regulation   : {biz['regulatory_classification']}")
    print(f"  Retention    : {biz['retention_policy_days']} days")
    print(f"  SLA          : {biz['sla']}")
    print(f"  Glossary     : {', '.join(biz['glossary_terms'])}")

    section("KEY INSIGHT")
    print("  Metadata alone does NOT tell you what data MEANS to the business.")
    print("  That's the Semantic layer ([LAYER 2]).")
    print("  Metadata answers: WHERE is it? HOW big? WHO owns it? IS IT fresh?")

    print(f"\n{DIVIDER}")
    print("  Next: python scripts/02_semantics.py")
    print(DIVIDER + "\n")


if __name__ == "__main__":
    main()
