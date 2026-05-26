import json
import os
import streamlit as st
import pandas as pd
from shared.styles import css, LAYER_INFO

_DATA = os.path.join(os.path.dirname(__file__), "..", "data", "macbook_metadata.json")
_INFO = LAYER_INFO[1]

TYPES = {
    "Technical":   {"icon": "⚙️", "desc": "Structure, schema, data types, size, format, location."},
    "Operational": {"icon": "📊", "desc": "Freshness, pipeline health, latency, availability, SLA status."},
    "Social":      {"icon": "👥", "desc": "Ownership, endorsements, ratings, usage signals, certification."},
    "Business":    {"icon": "💼", "desc": "Domain, business owner, sensitivity, glossary terms, SLA."},
}

QUIZ = [
    {
        "q": "A column description saying 'customer's state, two-letter US postal code' is which metadata type?",
        "options": ["Technical", "Business", "Operational", "Social"],
        "answer": "Business",
        "explanation": "Column descriptions that capture *meaning* for business users are business metadata — they tell stakeholders what the value represents organisationally.",
    },
    {
        "q": "Which metadata type tells you how stale a table is?",
        "options": ["Social", "Technical", "Operational", "Business"],
        "answer": "Operational",
        "explanation": "Freshness (last_updated, update_frequency) belongs to operational metadata — it describes the runtime health of a data asset.",
    },
]


def render():
    st.markdown(css(), unsafe_allow_html=True)

    color = _INFO["color"]
    st.markdown(
        f'<div class="layer-banner" style="background:{color}">'
        f'{_INFO["emoji"]} Layer 1 — <b>{_INFO["name"]}</b>: {_INFO["tagline"]}</div>',
        unsafe_allow_html=True,
    )

    tab_concept, tab_demo, tab_code, tab_quiz = st.tabs(["Concept", "Interactive Demo", "Code", "Quiz"])

    with tab_concept:
        st.markdown("""
**Metadata** is *data that describes other data*. It doesn't tell you what the sales figures are —
it tells you where those figures live, what they mean, who owns them, and whether you can trust them.

Think of it like the label on a MacBook box:
- The serial number, manufacture date, and warranty start are all metadata about the device inside.
- The device itself is the *data*; the label is the *metadata*.

### The four types of metadata
        """)
        cols = st.columns(2)
        for i, (mtype, info) in enumerate(TYPES.items()):
            with cols[i % 2]:
                st.markdown(
                    f'<div class="concept-box" style="border-color:{color}">'
                    f'<b>{info["icon"]} {mtype} Metadata</b><br>{info["desc"]}</div>',
                    unsafe_allow_html=True,
                )

        st.info("""
**Key insight:** Metadata alone doesn't tell you *what* data means to the business — that's the job
of the **Semantic layer** (Layer 2). Metadata answers "where is it, how big is it, and who owns it."
        """)

        st.markdown('<div class="breaks-box">⚠️ <b>What breaks without this layer?</b><br>'
                    'Without metadata, analysts spend 60–80% of their time searching for data rather '
                    'than analysing it. Data consumers cannot assess quality, lineage, or ownership — '
                    'every question about "which table should I use?" requires a Slack thread.</div>',
                    unsafe_allow_html=True)

    with tab_demo:
        st.markdown("### Explore the `macbook_sales` asset metadata")

        with open(_DATA) as f:
            asset = json.load(f)

        mtype = st.selectbox("Select metadata type to inspect", list(TYPES.keys()))
        key = f"{mtype.lower()}_metadata"
        section = asset[key]

        if mtype == "Technical" and "columns" in section:
            cols_df = pd.DataFrame(section["columns"])
            st.dataframe(cols_df, use_container_width=True)
            other = {k: v for k, v in section.items() if k != "columns"}
            st.json(other)
        else:
            st.json(section)

        st.caption(f"Source: `data/macbook_metadata.json` → `{key}`")

        with st.expander("Show full raw JSON"):
            st.json(asset)

    with tab_code:
        st.markdown("### How metadata is modelled in Python")
        st.code('''
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class TechnicalMetadata:
    table_name:  str
    schema:      str
    row_count:   int
    format:      str          # Parquet, CSV, Delta ...
    columns:     list[dict]   # [{name, type, nullable, description}, ...]

@dataclass
class OperationalMetadata:
    last_updated:     datetime
    update_frequency: str     # "hourly", "daily" ...
    error_rate_pct:   float
    availability_pct: float

@dataclass
class SocialMetadata:
    owner:        str
    steward:      str
    endorsements: list[str]
    rating:       float
    tags:         list[str]

@dataclass
class BusinessMetadata:
    domain:       str
    description:  str
    sensitivity:  str         # PUBLIC, INTERNAL, CONFIDENTIAL, SECRET
    glossary_terms: list[str]

@dataclass
class DataAsset:
    asset_id:    str
    asset_name:  str
    technical:   TechnicalMetadata
    operational: OperationalMetadata
    social:      SocialMetadata
    business:    BusinessMetadata
''', language="python")

        st.markdown("**Loading from JSON:**")
        st.code('''
import json

with open("data/macbook_metadata.json") as f:
    raw = json.load(f)

asset_name   = raw["asset_name"]
steward      = raw["social_metadata"]["steward"]
row_count    = raw["technical_metadata"]["row_count"]
last_updated = raw["operational_metadata"]["last_updated"]

print(f"{asset_name}: {row_count:,} rows — steward: {steward}")
# macbook_sales: 1,250,000 rows — steward: Alice Chen
''', language="python")

    with tab_quiz:
        st.markdown("### Test your understanding")
        for i, q in enumerate(QUIZ):
            st.markdown(f"**Q{i+1}. {q['q']}**")
            choice = st.radio("", q["options"], key=f"m1_q{i}", index=None, label_visibility="collapsed")
            if choice:
                if choice == q["answer"]:
                    st.markdown(f'<div class="quiz-correct">✅ Correct! {q["explanation"]}</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="quiz-incorrect">❌ Not quite. {q["explanation"]}</div>', unsafe_allow_html=True)
            st.markdown("---")
