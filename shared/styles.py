LAYER_COLORS = {
    1: "#27AE60",
    2: "#2980B9",
    3: "#E67E22",
    4: "#8E44AD",
    5: "#C0392B",
    6: "#16A085",
}

LAYER_INFO = {
    1: {"name": "Metadata",        "emoji": "🏷️",  "color": "#27AE60", "tagline": "Describing the data asset"},
    2: {"name": "Semantics",       "emoji": "💬",  "color": "#2980B9", "tagline": "Meaning behind the data"},
    3: {"name": "Taxonomy",        "emoji": "🌳",  "color": "#E67E22", "tagline": "Hierarchical classification"},
    4: {"name": "Ontology",        "emoji": "🔗",  "color": "#8E44AD", "tagline": "Formal entity relationships"},
    5: {"name": "Knowledge Graph", "emoji": "🕸️",  "color": "#C0392B", "tagline": "Populated graph of real data"},
    6: {"name": "Context",         "emoji": "🧠",  "color": "#16A085", "tagline": "Runtime situational awareness"},
}

NODE_COLORS = {
    "Customer":      "#3498DB",
    "Product":       "#2ECC71",
    "Order":         "#E74C3C",
    "Address":       "#F39C12",
    "Warranty":      "#9B59B6",
    "Return":        "#E67E22",
    "SupportTicket": "#1ABC9C",
    "Category":      "#95A5A6",
}

def css() -> str:
    return """
<style>
.layer-banner {
    border-radius: 8px;
    padding: 16px 20px;
    margin-bottom: 20px;
    color: white;
    font-size: 1.1rem;
    font-weight: 500;
}
.concept-box {
    background: #f8f9fa;
    border-radius: 8px;
    padding: 16px;
    margin: 12px 0;
    border-left: 4px solid #6c757d;
}
.quiz-correct   { background:#d4edda; border-left:4px solid #28a745; border-radius:6px; padding:12px; }
.quiz-incorrect { background:#f8d7da; border-left:4px solid #dc3545; border-radius:6px; padding:12px; }
.stack-layer {
    border-radius: 6px;
    padding: 10px 16px;
    margin: 4px 0;
    color: white;
    font-weight: 500;
    cursor: pointer;
}
.breaks-box {
    background: #fff3cd;
    border-left: 4px solid #ffc107;
    border-radius: 6px;
    padding: 14px;
    margin-top: 16px;
}
</style>
"""
