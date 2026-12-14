# Playlist Insights

AI-assisted prototype &middot; [Download source](https://github.com/KyleBuildsAI/playlist-insights-public/archive/refs/heads/main.zip)

Run the setup commands from the extracted project folder in a Python virtual environment.

Spotify playlist analytics dashboard. Visualize genres, audio features, mood timelines, and listening patterns for any public playlist.

## Features

- **Genre Distribution** - See which genres dominate your playlist
- **Audio Feature Profiles** - Radar and box plots for energy, danceability, valence, acousticness, and tempo
- **Mood Timeline** - Track energy and valence progression through the playlist order
- **Mood Map** - Scatter plot with quadrants: happy, sad, energetic, chill
- **BPM Analysis** - Tempo distribution with statistics
- **Diversity Score** - Measure how varied your playlist is across genres and artists
- **Outlier Detection** - Find tracks that stand out statistically from the rest

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Spotify API credentials

Create a Spotify app at https://developer.spotify.com/dashboard and set environment variables:

```bash
export SPOTIPY_CLIENT_ID="your_client_id"
export SPOTIPY_CLIENT_SECRET="your_client_secret"
```

## Usage

### CLI

Analyze a playlist and print JSON results:

```bash
playlist-insights analyze https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M
```

Save results to a file:

```bash
playlist-insights analyze https://open.spotify.com/playlist/... -o results.json
```

### Web Dashboard

Start the web server:

```bash
playlist-insights serve
```

Then open http://localhost:8000 in your browser, paste a playlist URL, and view the interactive dashboard.

### As a module

```bash
python -m playlist_insights analyze PLAYLIST_URL
python -m playlist_insights serve --port 8080
```

### API

The FastAPI server exposes these endpoints:

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Landing page with URL input |
| `/analyze?playlist_url=...` | GET | Raw analytics JSON |
| `/dashboard?playlist_url=...` | GET | Rendered HTML dashboard |
| `/health` | GET | Health check |

## Project Structure

```
playlist_insights/
    __init__.py          # Package init, version
    __main__.py          # python -m entry point
    spotify_client.py    # Spotipy wrapper, data fetching
    analyzer.py          # Analytics engine
    charts.py            # Plotly chart generators
    api.py               # FastAPI web application
    cli.py               # Typer CLI
templates/
    dashboard.html       # Dashboard HTML template
```

## License

MIT
