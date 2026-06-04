"""
shared/styles.py — visual constants for 03-knowledge-graph-concepts
"""

# ── Node colours ─────────────────────────────────────────────────────────────
# Keyed by rdfs:label / local name of the class.

NODE_COLORS: dict[str, str] = {
    # Domain classes
    "Person":              "#2E86C1",   # blue
    "MedicalCondition":    "#E74C3C",   # red
    "Diabetes":            "#C0392B",   # dark red
    "Type2Diabetes":       "#A93226",   # deeper red
    "Type1Diabetes":       "#B03A2E",
    "HeartDisease":        "#CB4335",
    "Hypertension":        "#D35400",   # orange-red
    "Medication":          "#27AE60",   # green
    "DiabetesMedication":  "#1E8449",   # dark green
    "OralAntidiabetic":    "#196F3D",   # deeper green
    "InsulinTherapy":      "#17A589",   # teal-green
    "CardiacMedication":   "#148F77",
    "HealthcareProvider":  "#8E44AD",   # purple
    "InsurancePolicy":     "#E67E22",   # orange
    # Fallback
    "Unknown":             "#888888",
}

# ── Edge colours ──────────────────────────────────────────────────────────────
EDGE_COLORS: dict[str, str] = {
    "hasDiagnosis":         "#E74C3C",   # red — person-condition
    "hasPolicy":            "#E67E22",   # orange — person-policy
    "treats":               "#27AE60",   # green — med-condition
    "prescribedBy":         "#8E44AD",   # purple — med-provider
    "coversMedicationType": "#F39C12",   # amber — policy-medication
    "coversConditionType":  "#D35400",   # dark orange
    "subClassOf":           "#95A5A6",   # grey — hierarchy (dashed)
    "type":                 "#BDC3C7",   # light grey — rdf:type
    "default":              "#7F8C8D",
}

# ── Module metadata ───────────────────────────────────────────────────────────
MODULE_INFO: dict[int, dict] = {
    1: {
        "name":    "The Problem",
        "emoji":   "🧩",
        "tagline": "Data in silos — why AI alone cannot bridge the gap",
        "color":   "#E74C3C",
    },
    2: {
        "name":    "Shared Vocabulary",
        "emoji":   "📖",
        "tagline": "Mapping Patient/Member → Person across systems",
        "color":   "#3498DB",
    },
    3: {
        "name":    "Taxonomy",
        "emoji":   "🌳",
        "tagline": "Type2Diabetes → Diabetes → MedicalCondition (is-a hierarchy)",
        "color":   "#27AE60",
    },
    4: {
        "name":    "RDF Triples",
        "emoji":   "🔺",
        "tagline": "Subject–Predicate–Object: the atomic unit of a Knowledge Graph",
        "color":   "#8E44AD",
    },
    5: {
        "name":    "OWL Inference",
        "emoji":   "🦉",
        "tagline": "Infer what is not explicitly stored — logic from the ontology",
        "color":   "#E67E22",
    },
    6: {
        "name":    "SHACL Validation",
        "emoji":   "🛡️",
        "tagline": "Data quality constraints — every Person must have a name",
        "color":   "#16A085",
    },
    7: {
        "name":    "Complete Knowledge Graph",
        "emoji":   "🕸️",
        "tagline": "All layers integrated — answering John's insurance question",
        "color":   "#2C3E50",
    },
}

# ── CSS ───────────────────────────────────────────────────────────────────────
def css() -> str:
    return """
<style>
.module-banner {
    color: white; font-size: 18px; font-weight: bold;
    padding: 10px 16px; border-radius: 8px; margin-bottom: 16px;
}
.triple-card {
    background: #f8f9fa; border-left: 4px solid #8E44AD;
    padding: 10px 14px; margin: 6px 0; border-radius: 0 6px 6px 0;
    font-family: monospace; font-size: 13px;
}
.vocab-card {
    background: #EBF5FB; border-left: 4px solid #2E86C1;
    padding: 8px 12px; margin: 4px 0; border-radius: 0 6px 6px 0;
}
.violation-card {
    background: #FDEDEC; border-left: 4px solid #E74C3C;
    padding: 8px 12px; margin: 4px 0; border-radius: 0 6px 6px 0;
}
.valid-card {
    background: #EAFAF1; border-left: 4px solid #27AE60;
    padding: 8px 12px; margin: 4px 0; border-radius: 0 6px 6px 0;
}
.inferred-fact {
    background: #FEF9E7; border-left: 4px solid #F39C12;
    padding: 8px 12px; margin: 4px 0; border-radius: 0 6px 6px 0;
    font-style: italic;
}
.step-box {
    background: #F4F6F7; border-radius: 8px;
    padding: 12px 16px; margin: 8px 0;
}
.coverage-yes {
    background: #EAFAF1; border: 2px solid #27AE60;
    border-radius: 8px; padding: 16px; text-align: center;
    font-size: 20px; font-weight: bold; color: #1E8449;
}
.coverage-no {
    background: #FDEDEC; border: 2px solid #E74C3C;
    border-radius: 8px; padding: 16px; text-align: center;
    font-size: 20px; font-weight: bold; color: #922B21;
}
</style>
"""
