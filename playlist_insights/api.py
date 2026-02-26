"""FastAPI application for the playlist insights web dashboard and API."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from jinja2 import Environment, FileSystemLoader

from .analyzer import analyze_playlist
from .charts import generate_all_charts
from .spotify_client import fetch_playlist

app = FastAPI(
    title="Playlist Insights",
    description="Spotify playlist analytics dashboard",
    version="0.1.0",
)

# Resolve template directory relative to this file
_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
_jinja_env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)), autoescape=True)


@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the landing page with a playlist URL input form."""
    html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Playlist Insights</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #0d1117 0%, #161b22 50%, #1a1e2e 100%);
            color: #e6edf3; min-height: 100vh;
            display: flex; align-items: center; justify-content: center;
        }
        .container { text-align: center; max-width: 600px; padding: 40px; }
        h1 { font-size: 2.5rem; margin-bottom: 8px; }
        h1 span { color: #1DB954; }
        p { color: #8b949e; margin-bottom: 32px; font-size: 1.1rem; }
        form { display: flex; gap: 12px; }
        input[type="text"] {
            flex: 1; padding: 14px 18px; border-radius: 8px; border: 1px solid #30363d;
            background: #0d1117; color: #e6edf3; font-size: 1rem;
        }
        input[type="text"]::placeholder { color: #484f58; }
        button {
            padding: 14px 28px; border-radius: 8px; border: none;
            background: #1DB954; color: #fff; font-size: 1rem; font-weight: 600;
            cursor: pointer; transition: background 0.2s;
        }
        button:hover { background: #1ed760; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Playlist <span>Insights</span></h1>
        <p>Paste a Spotify playlist URL to analyze genres, mood, audio features, and more.</p>
        <form action="/dashboard" method="get">
            <input type="text" name="playlist_url" placeholder="https://open.spotify.com/playlist/..." required>
            <button type="submit">Analyze</button>
        </form>
    </div>
</body>
</html>"""
    return HTMLResponse(content=html)


@app.get("/analyze")
async def analyze_endpoint(playlist_url: str = Query(..., description="Spotify playlist URL or ID")):
    """Analyze a playlist and return raw analytics as JSON."""
    try:
        playlist = fetch_playlist(playlist_url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch playlist: {e}")

    analysis = analyze_playlist(playlist)

    return JSONResponse(content={
        "playlist_name": analysis.playlist_name,
        "total_tracks": analysis.total_tracks,
        "total_duration_min": analysis.total_duration_min,
        "diversity_score": analysis.diversity_score,
        "top_genres": analysis.genres.top_genres[:10],
        "features": {
            name: {
                "mean": stat.mean,
                "median": stat.median,
                "std": stat.std,
                "min": stat.min,
                "max": stat.max,
            }
            for name, stat in analysis.features.items()
        },
        "bpm": {
            "mean": analysis.bpm_stats.mean_bpm,
            "median": analysis.bpm_stats.median_bpm,
            "min": analysis.bpm_stats.min_bpm,
            "max": analysis.bpm_stats.max_bpm,
        },
        "mood_clusters": {
            "happy": len(analysis.mood_clusters.happy),
            "sad": len(analysis.mood_clusters.sad),
            "energetic": len(analysis.mood_clusters.energetic),
            "chill": len(analysis.mood_clusters.chill),
        },
        "outliers": [
            {"track": o.track_name, "artist": o.artist, "reasons": o.reasons}
            for o in analysis.outliers
        ],
    })


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_endpoint(playlist_url: str = Query(..., description="Spotify playlist URL or ID")):
    """Analyze a playlist and render the full HTML dashboard."""
    try:
        playlist = fetch_playlist(playlist_url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch playlist: {e}")

    analysis = analyze_playlist(playlist)
    charts = generate_all_charts(analysis)

    template = _jinja_env.get_template("dashboard.html")
    html = template.render(
        playlist=playlist,
        analysis=analysis,
        charts=charts,
        mood_cluster_counts={
            "happy": len(analysis.mood_clusters.happy),
            "sad": len(analysis.mood_clusters.sad),
            "energetic": len(analysis.mood_clusters.energetic),
            "chill": len(analysis.mood_clusters.chill),
        },
    )
    return HTMLResponse(content=html)


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "playlist-insights", "version": "0.1.0"}
