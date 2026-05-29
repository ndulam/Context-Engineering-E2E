"""
[MODULE 3]: State Management & Memory Structure  (F1 + F2)
───────────────────────────────────────────────────────────
Run:  python scripts/03_state_and_memory.py
      (from 02-applied-knowledge-graph/ directory)

Runtime Function 1 — State Management:
  The AKG tracks an AgentTask through 4 states:
  PENDING → IN_PROGRESS → [RESOLVED | ESCALATED]

Runtime Function 2 — Memory Structure:
  MemorySlot nodes store recalled (USED_MEMORY) and
  newly created (STORED_MEMORY) facts with TTL and relevance.
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.graph_utils import (
    build_nx_graph,
    get_nodes_by_type,
    get_agent_task,
    get_audit_trail,
)

DIVIDER = "─" * 64

TASK_STATES = {
    "PENDING":    {"desc": "Task received, not yet started",              "color": "GRAY"},
    "IN_PROGRESS":{"desc": "Agent is actively executing tools/decisions", "color": "AMBER"},
    "RESOLVED":   {"desc": "Task completed successfully",                  "color": "GREEN"},
    "ESCALATED":  {"desc": "Confidence too low — human review needed",    "color": "RED"},
}


def section(title: str):
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def state_bar(current: str) -> str:
    """ASCII state-machine diagram."""
    states = ["PENDING", "IN_PROGRESS", "RESOLVED", "ESCALATED"]
    parts = []
    for s in states:
        marker = f"[{s}]" if s == current else f" {s} "
        parts.append(marker)
    return "  " + "  -->  ".join(parts)


def format_memory_slot(mem: dict) -> None:
    """Print a formatted MemorySlot entry."""
    props   = mem.get("properties", {})
    role    = props.get("role", "?")
    content = props.get("content", "")[:90]
    rel_score = props.get("relevance_score", "?")
    ttl     = props.get("ttl_seconds", props.get("expires", "no TTL"))
    created = props.get("created_at", "?")
    node_id = mem.get("id", "?")
    label   = mem.get("label", "?")
    print(f"\n    [{node_id}] {label}")
    print(f"      Role      : {role}")
    print(f"      Relevance : {rel_score}")
    print(f"      TTL       : {ttl}")
    print(f"      Created   : {created}")
    print(f"      Content   : {content}...")


def main():
    print("\n[MODULE 3] STATE MANAGEMENT & MEMORY STRUCTURE")
    print("F1: The AKG tracks agent state through 4 possible task states.")
    print("F2: MemorySlot nodes store and recall facts with TTL and relevance.")

    G   = build_nx_graph(include_operational=True)
    trail = get_audit_trail(G, "AT-001")

    # ── F1: State machine ────────────────────────────────────────────────────
    section("F1: TASK STATE MACHINE — 4 states")
    print()
    for state, info in TASK_STATES.items():
        marker = "  <-- AT-001 final state" if state == "RESOLVED" else ""
        print(f"  [{info['color']:<6}] {state:<14} {info['desc']}{marker}")

    print("\n  State transition for AT-001:")
    print(f"  {state_bar('RESOLVED')}")
    print("  PENDING --> IN_PROGRESS --> RESOLVED  (105s total)")
    print()
    print("  How to read: ESCALATED is only reached via PR-003")
    print("  (if max decision confidence < 0.70). AT-001 stayed resolved.")

    section("F1: AGENTTASK NODE — AT-001")
    task = get_agent_task(G, "AT-001")
    props = task.get("properties", {})
    label = task.get("label", "AT-001")
    print(f"\n  [{props.get('status','?')}] {label}")
    print(f"\n  Key properties:")
    print(f"    trigger          : {props.get('trigger', '?')}")
    print(f"    model            : {props.get('model', '?')}")
    print(f"    started          : {props.get('started', '?')}")
    print(f"    completed        : {props.get('completed', '?')}")
    print(f"    duration_seconds : {props.get('duration_seconds', '?')}s")
    print(f"    tools_called     : {props.get('tools_called', [])}")
    print(f"    status           : {props.get('status', '?')}")
    print(f"\n  What the graph captures in the task node alone:")
    print(f"    - WHEN it started and ended")
    print(f"    - WHICH LLM handled it")
    print(f"    - WHAT triggered it (incoming ticket)")
    print(f"    - HOW LONG it ran (105s vs SLA)")

    section("F1: STATE-AWARE QUERIES")
    print("\n  Query 1: Which tasks are currently IN_PROGRESS?")
    in_progress = [
        n for n, d in G.nodes(data=True)
        if d.get("type") == "AgentTask"
        and d.get("properties", {}).get("status") == "IN_PROGRESS"
    ]
    print(f"    Result: {len(in_progress)} task(s) in progress (AT-001 is RESOLVED)")

    print("\n  Query 2: Which tasks were ESCALATED?")
    escalated = [
        n for n, d in G.nodes(data=True)
        if d.get("type") == "AgentTask"
        and d.get("properties", {}).get("status") == "ESCALATED"
    ]
    print(f"    Result: {len(escalated)} task(s) escalated in this demo graph")

    print("\n  Query 3: How long did AT-001 take?")
    duration = props.get("duration_seconds", "?")
    print(f"    Result: {duration}s — well within typical SLA (< 300s)")

    # ── F2: Memory structure ─────────────────────────────────────────────────
    section("F2: MEMORY SLOTS — MemorySlot nodes")
    all_memory = get_nodes_by_type(G, "MemorySlot")
    print(f"\n  {len(all_memory)} MemorySlot nodes in the graph:")

    used_ids   = [m["id"] for m in trail.get("memory_used", [])]
    stored_ids = [m["id"] for m in trail.get("memory_stored", [])]
    print(f"  AT-001 USED_MEMORY:   {used_ids}")
    print(f"  AT-001 STORED_MEMORY: {stored_ids}")

    section("F2: RECALLED MEMORY (USED_MEMORY edges from AT-001)")
    print("  These were pre-existing facts the agent read at the start:")
    for mem in trail.get("memory_used", []):
        format_memory_slot(mem)

    section("F2: STORED MEMORY (STORED_MEMORY edges from AT-001)")
    print("  These were new facts written by the agent after the run:")
    for mem in trail.get("memory_stored", []):
        format_memory_slot(mem)

    section("F2: UNLINKED MEMORY SLOT")
    print("  MEM-003 exists in the graph but was not used in AT-001:")
    mem3_list = [m for m in all_memory if m["id"] == "MEM-003"]
    if mem3_list:
        format_memory_slot(mem3_list[0])
    print("\n  This is valid — memory slots can be pre-loaded for future tasks.")

    section("F2: MEMORY LIFECYCLE")
    print("""
  1. PRE-TASK (USED_MEMORY):
       Agent queries MemorySlot WHERE ABOUT = customer
       Retrieves relevant context before tool calls start

  2. POST-TASK (STORED_MEMORY):
       After resolution, agent writes new MemorySlot
       Content: outcome, next steps, product model confirmed
       TTL set — slot expires after N seconds automatically

  3. FUTURE TASK:
       Next run for same customer picks up STORED slot
       Avoids re-fetching facts already known (latency reduction)
       Graph is the source of truth — no separate cache needed
    """)

    section("KEY INSIGHT: WHY GRAPH-BACKED STATE BEATS STATELESS AGENTS")
    rows = [
        ("Capability",          "Stateless Agent",          "AKG-backed Agent"),
        ("─"*28,                "─"*26,                     "─"*28),
        ("State persistence",   "Lost on restart",          "Stored in graph node"),
        ("Cross-task memory",   "Requires separate cache",  "MemorySlot + ABOUT edge"),
        ("Audit: who ran what", "Server log only",          "AgentTask node + edges"),
        ("Parallel task safety","Race condition risk",       "Node properties + locks"),
        ("Debugging failures",  "Reconstruct from logs",    "Graph traversal from AT-xxx"),
    ]
    print()
    for label, stateless, applied in rows:
        print(f"  {label:<28} {stateless:<26} {applied}")

    print(f"\n{DIVIDER}")
    print("  Next: python scripts/04_evidence_grounding.py")
    print(f"{DIVIDER}\n")


if __name__ == "__main__":
    main()
