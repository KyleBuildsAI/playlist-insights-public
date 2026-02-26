"""Typer CLI for playlist-insights: analyze playlists and launch the web server."""

from __future__ import annotations

import json
import sys

import typer

app = typer.Typer(
    name="playlist-insights",
    help="Spotify playlist analytics - visualize genres, audio features, mood timelines, and listening patterns.",
)


@app.command()
def analyze(
    playlist_url: str = typer.Argument(..., help="Spotify playlist URL or ID"),
    output: str = typer.Option(None, "--output", "-o", help="Write JSON output to file"),
    pretty: bool = typer.Option(True, "--pretty/--compact", help="Pretty-print JSON output"),
):
    """Analyze a Spotify playlist and print analytics as JSON."""
    from .analyzer import analyze_playlist
    from .spotify_client import fetch_playlist

    typer.echo(f"Fetching playlist: {playlist_url}")
    try:
        playlist = fetch_playlist(playlist_url)
    except Exception as e:
        typer.secho(f"Error: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)

    typer.echo(f"Analyzing {playlist.total_tracks} tracks from '{playlist.name}'...")
    analysis = analyze_playlist(playlist)

    result = {
        "playlist_name": analysis.playlist_name,
        "total_tracks": analysis.total_tracks,
        "total_duration_min": analysis.total_duration_min,
        "diversity_score": analysis.diversity_score,
        "top_genres": analysis.genres.top_genres[:10],
        "features": {
            name: {"mean": stat.mean, "median": stat.median, "std": stat.std}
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
        "outlier_count": len(analysis.outliers),
    }

    indent = 2 if pretty else None
    json_str = json.dumps(result, indent=indent)

    if output:
        with open(output, "w") as f:
            f.write(json_str + "\n")
        typer.secho(f"Results written to {output}", fg=typer.colors.GREEN)
    else:
        typer.echo(json_str)

    typer.echo()
    typer.secho(f"Playlist: {analysis.playlist_name}", fg=typer.colors.CYAN, bold=True)
    typer.echo(f"  Tracks: {analysis.total_tracks}")
    typer.echo(f"  Duration: {analysis.total_duration_min} min")
    typer.echo(f"  Diversity Score: {analysis.diversity_score}")
    typer.echo(f"  Top Genre: {analysis.genres.top_genres[0][0] if analysis.genres.top_genres else 'N/A'}")
    typer.echo(f"  Avg BPM: {analysis.bpm_stats.mean_bpm}")
    typer.echo(f"  Outliers: {len(analysis.outliers)}")


@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", "--host", "-h", help="Bind host"),
    port: int = typer.Option(8000, "--port", "-p", help="Bind port"),
    reload: bool = typer.Option(False, "--reload", help="Enable auto-reload for development"),
):
    """Launch the Playlist Insights web dashboard."""
    import uvicorn

    typer.secho(f"Starting Playlist Insights on http://{host}:{port}", fg=typer.colors.GREEN)
    uvicorn.run(
        "playlist_insights.api:app",
        host=host,
        port=port,
        reload=reload,
    )


def main():
    """Entry point."""
    app()
