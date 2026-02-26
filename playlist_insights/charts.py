"""Plotly chart generators for playlist analytics visualization."""

from __future__ import annotations

import json

import plotly.graph_objects as go

from .analyzer import PlaylistAnalysis


def genre_pie(analysis: PlaylistAnalysis) -> str:
    """Generate a genre distribution pie chart. Returns Plotly JSON."""
    top = analysis.genres.top_genres[:12]
    if not top:
        return _empty_chart("No genre data available")

    labels = [g for g, _ in top]
    values = [c for _, c in top]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.4,
                textinfo="label+percent",
                marker=dict(colors=_color_palette(len(labels))),
            )
        ]
    )
    fig.update_layout(
        title="Genre Distribution",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=50, b=20, l=20, r=20),
    )
    return fig.to_json()


def audio_features_radar(analysis: PlaylistAnalysis) -> str:
    """Generate a radar chart of average audio features. Returns Plotly JSON."""
    feature_names = ["energy", "danceability", "valence", "acousticness"]
    values = []
    for name in feature_names:
        stat = analysis.features.get(name)
        values.append(stat.mean if stat else 0)

    # Close the polygon
    display_names = [n.capitalize() for n in feature_names] + [feature_names[0].capitalize()]
    values = values + [values[0]]

    fig = go.Figure(
        data=[
            go.Scatterpolar(
                r=values,
                theta=display_names,
                fill="toself",
                fillcolor="rgba(99, 110, 250, 0.3)",
                line=dict(color="#636EFA", width=2),
                name="Average",
            )
        ]
    )
    fig.update_layout(
        title="Audio Feature Profile",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, range=[0, 1]),
        ),
        margin=dict(t=50, b=20, l=40, r=40),
    )
    return fig.to_json()


def mood_timeline_line(analysis: PlaylistAnalysis) -> str:
    """Generate a mood timeline (energy + valence over track order). Returns Plotly JSON."""
    if not analysis.mood_timeline:
        return _empty_chart("No mood data available")

    indices = [p.index for p in analysis.mood_timeline]
    energies = [p.energy for p in analysis.mood_timeline]
    valences = [p.valence for p in analysis.mood_timeline]
    labels = [f"{p.track_name} - {p.artist}" for p in analysis.mood_timeline]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=indices, y=energies, mode="lines+markers",
            name="Energy", text=labels, hoverinfo="text+y",
            line=dict(color="#EF553B", width=2),
            marker=dict(size=5),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=indices, y=valences, mode="lines+markers",
            name="Valence", text=labels, hoverinfo="text+y",
            line=dict(color="#00CC96", width=2),
            marker=dict(size=5),
        )
    )
    fig.update_layout(
        title="Mood Timeline",
        xaxis_title="Track Order",
        yaxis_title="Score (0-1)",
        yaxis=dict(range=[0, 1]),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=50, b=40, l=50, r=20),
        legend=dict(x=0.01, y=0.99),
    )
    return fig.to_json()


def bpm_histogram(analysis: PlaylistAnalysis) -> str:
    """Generate a BPM distribution histogram. Returns Plotly JSON."""
    bpms = analysis.bpm_stats.bpm_values
    if not bpms:
        return _empty_chart("No BPM data available")

    fig = go.Figure(
        data=[
            go.Histogram(
                x=bpms, nbinsx=20,
                marker_color="#AB63FA",
                opacity=0.85,
            )
        ]
    )
    fig.add_vline(
        x=analysis.bpm_stats.mean_bpm,
        line_dash="dash", line_color="#FECB52",
        annotation_text=f"Mean: {analysis.bpm_stats.mean_bpm}",
    )
    fig.update_layout(
        title="BPM Distribution",
        xaxis_title="BPM",
        yaxis_title="Count",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=50, b=40, l=50, r=20),
    )
    return fig.to_json()


def mood_scatter(analysis: PlaylistAnalysis) -> str:
    """Generate a valence vs energy scatter plot with mood quadrants. Returns Plotly JSON."""
    if not analysis.mood_timeline:
        return _empty_chart("No mood data available")

    valences = [p.valence for p in analysis.mood_timeline]
    energies = [p.energy for p in analysis.mood_timeline]
    labels = [f"{p.track_name} - {p.artist}" for p in analysis.mood_timeline]
    moods = [p.mood_label for p in analysis.mood_timeline]

    color_map = {"happy": "#00CC96", "sad": "#636EFA", "energetic": "#EF553B", "chill": "#FECB52"}
    colors = [color_map.get(m, "#888") for m in moods]

    fig = go.Figure(
        data=[
            go.Scatter(
                x=valences, y=energies, mode="markers",
                text=labels, hoverinfo="text",
                marker=dict(size=10, color=colors, opacity=0.8, line=dict(width=1, color="#fff")),
            )
        ]
    )
    # Quadrant lines
    fig.add_hline(y=0.5, line_dash="dot", line_color="rgba(255,255,255,0.3)")
    fig.add_vline(x=0.5, line_dash="dot", line_color="rgba(255,255,255,0.3)")
    # Quadrant labels
    annotations = [
        dict(x=0.75, y=0.95, text="Happy", showarrow=False, font=dict(color="#00CC96", size=12)),
        dict(x=0.25, y=0.95, text="Energetic", showarrow=False, font=dict(color="#EF553B", size=12)),
        dict(x=0.75, y=0.05, text="Chill", showarrow=False, font=dict(color="#FECB52", size=12)),
        dict(x=0.25, y=0.05, text="Sad", showarrow=False, font=dict(color="#636EFA", size=12)),
    ]
    fig.update_layout(
        title="Mood Map (Valence vs Energy)",
        xaxis_title="Valence",
        yaxis_title="Energy",
        xaxis=dict(range=[0, 1]),
        yaxis=dict(range=[0, 1]),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=50, b=40, l=50, r=20),
        annotations=annotations,
        showlegend=False,
    )
    return fig.to_json()


def feature_distributions(analysis: PlaylistAnalysis) -> str:
    """Generate box plots for all audio feature distributions. Returns Plotly JSON."""
    fig = go.Figure()
    colors = ["#636EFA", "#EF553B", "#00CC96", "#FECB52", "#AB63FA"]
    feature_names = ["energy", "danceability", "valence", "acousticness", "tempo"]

    for i, name in enumerate(feature_names):
        stat = analysis.features.get(name)
        if not stat:
            continue
        values = stat.values
        # Normalize tempo to 0-1 scale for comparison
        if name == "tempo":
            values = [v / 250.0 for v in values]
        fig.add_trace(
            go.Box(
                y=values, name=name.capitalize(),
                marker_color=colors[i % len(colors)],
                boxmean=True,
            )
        )

    fig.update_layout(
        title="Audio Feature Distributions",
        yaxis_title="Value (normalized)",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=50, b=40, l=50, r=20),
        showlegend=False,
    )
    return fig.to_json()


def generate_all_charts(analysis: PlaylistAnalysis) -> dict[str, str]:
    """Generate all charts and return a dict of chart_name -> Plotly JSON."""
    return {
        "genre_pie": genre_pie(analysis),
        "audio_radar": audio_features_radar(analysis),
        "mood_timeline": mood_timeline_line(analysis),
        "bpm_histogram": bpm_histogram(analysis),
        "mood_scatter": mood_scatter(analysis),
        "feature_distributions": feature_distributions(analysis),
    }


def _color_palette(n: int) -> list[str]:
    """Generate a list of n distinct colors."""
    palette = [
        "#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FECB52",
        "#19D3F3", "#FF6692", "#B6E880", "#FF97FF", "#FECB52",
        "#E45756", "#54A24B",
    ]
    return (palette * ((n // len(palette)) + 1))[:n]


def _empty_chart(message: str) -> str:
    """Return a placeholder chart with a message."""
    fig = go.Figure()
    fig.add_annotation(
        text=message, xref="paper", yref="paper",
        x=0.5, y=0.5, showarrow=False,
        font=dict(size=16, color="#888"),
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig.to_json()
