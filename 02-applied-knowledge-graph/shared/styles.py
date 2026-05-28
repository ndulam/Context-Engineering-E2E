"""
shared/styles.py — visual design tokens for 02-applied-knowledge-graph

Two-layer colour philosophy:
  Domain layer   → cool blues / greens / grays  (familiar, stable world facts)
  Operational layer → warm oranges / reds / purples  (agent activity, decisions)

The contrast lets learners instantly distinguish "what exists in the world"
from "what the agent did and why."
"""

# ── Domain node colours (cool palette) ────────────────────────────────────────
DOMAIN_NODE_COLORS = {
    "Customer":      "#3498DB",   # blue
    "Product":       "#27AE60",   # green
    "Order":         "#16A085",   # teal
    "Address":       "#7F8C8D",   # gray
    "Warranty":      "#2471A3",   # dark blue
    "Return":        "#566573",   # dark gray
    "SupportTicket": "#1ABC9C",   # mint
    "Category":      "#AAB7B8",   # light gray
    "KBArticle":     "#0E6655",   # dark teal (knowledge = grounded, stable)
    "WebActivity":   "#5DADE2",   # sky blue
}

# ── Operational node colours (warm palette) ────────────────────────────────────
OPERATIONAL_NODE_COLORS = {
    "AgentTask":  "#E74C3C",   # red    — the orchestrating task
    "Evidence":   "#F39C12",   # amber  — gathered facts
    "Decision":   "#E67E22",   # orange — choices made
    "PolicyRule": "#8E44AD",   # purple — rules / authority
    "MemorySlot": "#CB4335",   # dark red — stored memory
}

# ── Combined lookup (used by graph_utils) ─────────────────────────────────────
NODE_COLORS = {**DOMAIN_NODE_COLORS, **OPERATIONAL_NODE_COLORS}

# ── Node shapes: domain = dot, operational = diamond ─────────────────────────
NODE_SHAPES = {
    # Domain
    "Customer":      "dot",
    "Product":       "dot",
    "Order":         "dot",
    "Address":       "dot",
    "Warranty":      "dot",
    "Return":        "dot",
    "SupportTicket": "dot",
    "Category":      "dot",
    "KBArticle":     "dot",
    "WebActivity":   "dot",
    # Operational — diamond shape signals "agent-generated"
    "AgentTask":  "diamond",
    "Evidence":   "diamond",
    "Decision":   "diamond",
    "PolicyRule": "diamond",
    "MemorySlot": "diamond",
}

# ── Which types belong to which layer ─────────────────────────────────────────
DOMAIN_TYPES      = set(DOMAIN_NODE_COLORS.keys())
OPERATIONAL_TYPES = set(OPERATIONAL_NODE_COLORS.keys())

# ── Runtime function mapping (article's 6 functions) ─────────────────────────
RUNTIME_FUNCTIONS = {
    1: {
        "name":    "State Management",
        "node":    "AgentTask",
        "color":   OPERATIONAL_NODE_COLORS["AgentTask"],
        "emoji":   "⚙️",
        "tagline": "Explicit, queryable task status — not buried in a prompt",
        "article_quote": "Explicit, queryable task status replacing buried prompt context",
    },
    2: {
        "name":    "Memory Structure",
        "node":    "MemorySlot",
        "color":   OPERATIONAL_NODE_COLORS["MemorySlot"],
        "emoji":   "🧩",
        "tagline": "Selective, connected memory — not a flat chat summary",
        "article_quote": "Selective, connected information rather than flat summaries",
    },
    3: {
        "name":    "Evidence Grounding",
        "node":    "Evidence",
        "color":   OPERATIONAL_NODE_COLORS["Evidence"],
        "emoji":   "🔍",
        "tagline": "Every decision linked to its sources and confidence score",
        "article_quote": "Decisions linked to sources, confidence scores, and extraction methods",
    },
    4: {
        "name":    "Tool Routing",
        "node":    "PolicyRule",
        "color":   OPERATIONAL_NODE_COLORS["PolicyRule"],
        "emoji":   "🔀",
        "tagline": "Graph-encoded policies select tools — not hardcoded logic",
        "article_quote": "Policy-governed selection based on task type, roles, and data access",
    },
    5: {
        "name":    "Operational Policy",
        "node":    "PolicyRule",
        "color":   OPERATIONAL_NODE_COLORS["PolicyRule"],
        "emoji":   "📋",
        "tagline": "Rules as executable graph structures — not text documents",
        "article_quote": "Rules encoded as executable graph structures, not documents",
    },
    6: {
        "name":    "Decision Traceability",
        "node":    "Decision",
        "color":   OPERATIONAL_NODE_COLORS["Decision"],
        "emoji":   "🔎",
        "tagline": "Full audit trail: what the agent decided, how, and why",
        "article_quote": "Connected audit trails showing what, how, and why",
    },
}

# ── Module registry (mirrors LAYER_INFO in P1) ────────────────────────────────
MODULE_INFO = {
    1: {
        "name":    "Descriptive vs Applied KG",
        "emoji":   "🔄",
        "color":   "#2C3E50",
        "tagline": "Same domain — operational layer added",
        "runtime_functions": [],
    },
    2: {
        "name":    "AKG Architecture",
        "emoji":   "🏗️",
        "color":   "#1A5276",
        "tagline": "Domain nodes + Operational nodes: the two-layer model",
        "runtime_functions": [1, 2, 3, 4, 5, 6],
    },
    3: {
        "name":    "State & Memory",
        "emoji":   "⚙️",
        "color":   OPERATIONAL_NODE_COLORS["AgentTask"],
        "tagline": "Runtime Functions 1 & 2",
        "runtime_functions": [1, 2],
    },
    4: {
        "name":    "Evidence Grounding",
        "emoji":   "🔍",
        "color":   OPERATIONAL_NODE_COLORS["Evidence"],
        "tagline": "Runtime Function 3",
        "runtime_functions": [3],
    },
    5: {
        "name":    "Tool Routing & Policy",
        "emoji":   "🔀",
        "color":   OPERATIONAL_NODE_COLORS["PolicyRule"],
        "tagline": "Runtime Functions 4 & 5",
        "runtime_functions": [4, 5],
    },
    6: {
        "name":    "Decision Traceability",
        "emoji":   "🔎",
        "color":   OPERATIONAL_NODE_COLORS["Decision"],
        "tagline": "Runtime Function 6",
        "runtime_functions": [6],
    },
    7: {
        "name":    "End-to-End Agent Demo",
        "emoji":   "🤖",
        "color":   "#117A65",
        "tagline": "All 6 runtime functions — live agent reads/writes the AKG",
        "runtime_functions": [1, 2, 3, 4, 5, 6],
    },
}


# ── CSS ────────────────────────────────────────────────────────────────────────
def css() -> str:
    return """
<style>
.module-banner {
    border-radius: 8px;
    padding: 16px 20px;
    margin-bottom: 20px;
    color: white;
    font-size: 1.1rem;
    font-weight: 500;
}
.layer-chip {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 600;
    margin: 3px 2px;
    color: white;
}
.domain-chip {
    background: #2471A3;
    border: 1px solid #5DADE2;
}
.operational-chip {
    background: #784212;
    border: 1px solid #E67E22;
}
.function-card {
    border-radius: 8px;
    padding: 14px 16px;
    margin: 8px 0;
    border-left: 5px solid;
}
.evidence-box {
    background: #FEF9E7;
    border-left: 4px solid #F39C12;
    border-radius: 6px;
    padding: 12px;
    margin: 8px 0;
    font-size: 13px;
}
.decision-box {
    background: #FDF2E9;
    border-left: 4px solid #E67E22;
    border-radius: 6px;
    padding: 12px;
    margin: 8px 0;
}
.policy-box {
    background: #F5EEF8;
    border-left: 4px solid #8E44AD;
    border-radius: 6px;
    padding: 12px;
    margin: 8px 0;
}
.memory-box {
    background: #FDEDEC;
    border-left: 4px solid #CB4335;
    border-radius: 6px;
    padding: 12px;
    margin: 8px 0;
}
.audit-step {
    background: #EBF5FB;
    border-left: 4px solid #2471A3;
    border-radius: 6px;
    padding: 10px 14px;
    margin: 6px 0;
    font-size: 13px;
}
.breaks-box {
    background: #FDFEFE;
    border: 1px solid #F1948A;
    border-left: 5px solid #E74C3C;
    border-radius: 6px;
    padding: 14px 16px;
    margin: 14px 0;
    font-size: 13px;
}
.quiz-correct   { background:#d4edda; border-left:4px solid #28a745; border-radius:6px; padding:12px; margin:6px 0; }
.quiz-incorrect { background:#f8d7da; border-left:4px solid #dc3545; border-radius:6px; padding:12px; margin:6px 0; }
.teaching-note  { background:#EAF2FF; border-left:4px solid #2980B9; border-radius:6px; padding:10px; margin:8px 0; font-size:12px; color:#1A5276; }
.confidence-bar-wrap { background:#eee; border-radius:4px; height:14px; width:100%; margin:4px 0; }
.confidence-bar      { height:14px; border-radius:4px; transition: width 0.3s; }
</style>
"""
