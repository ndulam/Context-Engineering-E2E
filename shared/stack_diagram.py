import plotly.graph_objects as go
from shared.styles import LAYER_INFO


def build_stack_figure(highlight_layer: int | None = None) -> go.Figure:
    layers = list(LAYER_INFO.items())[::-1]  # top = Layer 6

    fig = go.Figure()
    for i, (layer_num, info) in enumerate(layers):
        opacity = 1.0 if highlight_layer is None or highlight_layer == layer_num else 0.35
        color = info["color"]

        fig.add_trace(go.Bar(
            x=[1],
            y=[1],
            base=i,
            orientation="v",
            marker=dict(color=color, opacity=opacity, line=dict(color="white", width=2)),
            text=f"{info['emoji']} Layer {layer_num}: {info['name']}<br><sub>{info['tagline']}</sub>",
            textposition="inside",
            insidetextanchor="middle",
            hovertemplate=f"<b>Layer {layer_num}: {info['name']}</b><br>{info['tagline']}<extra></extra>",
            name=info["name"],
            showlegend=False,
        ))

    fig.update_layout(
        barmode="stack",
        title=dict(text="The Semantic Stack", font=dict(size=20, color="#2c3e50"), x=0.5),
        xaxis=dict(visible=False, range=[0, 1.5]),
        yaxis=dict(visible=False),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=420,
        margin=dict(l=10, r=10, t=50, b=10),
        font=dict(color="white", size=13),
    )
    return fig


def build_ecl_flow() -> go.Figure:
    steps = [
        ("Extract",  "#E74C3C", "Reach into scattered sources\n(DB, PDFs, logs, emails)"),
        ("Context",  "#8E44AD", "LLMs infer entity semantics\n— stored as ontologies"),
        ("Link",     "#16A085", "Unify via Knowledge Graph\nrespecting security & policy"),
    ]

    fig = go.Figure()
    for i, (step, color, desc) in enumerate(steps):
        fig.add_annotation(
            x=i, y=0.5,
            text=f"<b>{step}</b><br><span style='font-size:11px'>{desc}</span>",
            showarrow=False,
            bordercolor=color, borderwidth=3,
            borderpad=12, bgcolor=color,
            font=dict(color="white", size=13),
            align="center",
        )
        if i < len(steps) - 1:
            fig.add_annotation(
                x=i + 0.55, y=0.5,
                text="→", showarrow=False,
                font=dict(size=28, color="#555"),
            )

    fig.update_layout(
        title=dict(text="Extract → Context → Link (ECL Pattern)", x=0.5, font=dict(size=16)),
        xaxis=dict(visible=False, range=[-0.5, 2.5]),
        yaxis=dict(visible=False, range=[0, 1]),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=180,
        margin=dict(l=10, r=10, t=40, b=10),
    )
    return fig
