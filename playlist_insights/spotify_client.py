"""Spotipy wrapper for fetching playlist data, audio features, and artist genres."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth


@dataclass
class TrackData:
    """Represents a single track with its metadata and audio features."""

    track_id: str
    name: str
    artist: str
    artist_id: str
    album: str
    duration_ms: int
    popularity: int
    genres: list[str] = field(default_factory=list)
    energy: float = 0.0
    danceability: float = 0.0
    valence: float = 0.0
    tempo: float = 0.0
    acousticness: float = 0.0
    instrumentalness: float = 0.0
    speechiness: float = 0.0
    liveness: float = 0.0
    loudness: float = 0.0
    key: int = 0
    mode: int = 0
    time_signature: int = 4


@dataclass
class PlaylistData:
    """Complete playlist with tracks and metadata."""

    playlist_id: str
    name: str
    description: str
    owner: str
    total_tracks: int
    followers: int
    image_url: str
    tracks: list[TrackData] = field(default_factory=list)


def extract_playlist_id(url_or_id: str) -> str:
    """Extract Spotify playlist ID from a URL or return the ID as-is."""
    match = re.search(r"playlist[/:]([a-zA-Z0-9]+)", url_or_id)
    if match:
        return match.group(1)
    # Strip query params if present
    return url_or_id.split("?")[0].strip()


def get_client(use_auth_code: bool = False) -> spotipy.Spotify:
    """Create an authenticated Spotipy client.

    Uses SPOTIPY_CLIENT_ID and SPOTIPY_CLIENT_SECRET environment variables.
    If use_auth_code is True, uses Authorization Code flow for user-scoped access.
    Otherwise uses Client Credentials flow (no user context).
    """
    if use_auth_code:
        scope = "playlist-read-private playlist-read-collaborative"
        auth_manager = SpotifyOAuth(
            client_id=os.getenv("SPOTIPY_CLIENT_ID"),
            client_secret=os.getenv("SPOTIPY_CLIENT_SECRET"),
            redirect_uri=os.getenv("SPOTIPY_REDIRECT_URI", "http://localhost:8888/callback"),
            scope=scope,
            cache_path=".spotify_token",
        )
    else:
        auth_manager = SpotifyClientCredentials(
            client_id=os.getenv("SPOTIPY_CLIENT_ID"),
            client_secret=os.getenv("SPOTIPY_CLIENT_SECRET"),
        )
    return spotipy.Spotify(auth_manager=auth_manager)


def fetch_playlist_tracks(sp: spotipy.Spotify, playlist_id: str) -> tuple[dict, list[dict]]:
    """Fetch all tracks from a playlist, handling pagination.

    Returns the playlist metadata dict and a list of track item dicts.
    """
    results = sp.playlist(playlist_id)
    metadata = {
        "id": results["id"],
        "name": results["name"],
        "description": results.get("description", ""),
        "owner": results["owner"]["display_name"],
        "followers": results["followers"]["total"],
        "image_url": results["images"][0]["url"] if results.get("images") else "",
    }

    items = []
    tracks_page = results["tracks"]
    while True:
        for item in tracks_page["items"]:
            track = item.get("track")
            if track and track.get("id"):
                items.append(track)
        if tracks_page["next"]:
            tracks_page = sp.next(tracks_page)
        else:
            break

    return metadata, items


def fetch_audio_features_batch(sp: spotipy.Spotify, track_ids: list[str]) -> dict[str, dict]:
    """Fetch audio features for tracks in batches of 100.

    Returns a dict mapping track_id -> audio features dict.
    """
    features_map = {}
    for i in range(0, len(track_ids), 100):
        batch = track_ids[i : i + 100]
        results = sp.audio_features(batch)
        for feat in results:
            if feat:
                features_map[feat["id"]] = feat
    return features_map


def fetch_artist_genres(sp: spotipy.Spotify, artist_ids: list[str]) -> dict[str, list[str]]:
    """Fetch genres for artists in batches of 50.

    Returns a dict mapping artist_id -> list of genre strings.
    """
    genres_map = {}
    unique_ids = list(set(artist_ids))
    for i in range(0, len(unique_ids), 50):
        batch = unique_ids[i : i + 50]
        results = sp.artists(batch)
        for artist in results["artists"]:
            if artist:
                genres_map[artist["id"]] = artist.get("genres", [])
    return genres_map


def fetch_playlist(url_or_id: str, use_auth_code: bool = False) -> PlaylistData:
    """High-level function: fetch a complete playlist with audio features and genres.

    Args:
        url_or_id: Spotify playlist URL or ID.
        use_auth_code: Whether to use Authorization Code flow.

    Returns:
        PlaylistData with all tracks populated.
    """
    playlist_id = extract_playlist_id(url_or_id)
    sp = get_client(use_auth_code=use_auth_code)

    metadata, raw_tracks = fetch_playlist_tracks(sp, playlist_id)

    track_ids = [t["id"] for t in raw_tracks]
    artist_ids = [t["artists"][0]["id"] for t in raw_tracks if t.get("artists")]

    features_map = fetch_audio_features_batch(sp, track_ids)
    genres_map = fetch_artist_genres(sp, artist_ids)

    tracks = []
    for raw in raw_tracks:
        tid = raw["id"]
        feat = features_map.get(tid, {})
        primary_artist = raw["artists"][0] if raw.get("artists") else {}
        aid = primary_artist.get("id", "")

        track = TrackData(
            track_id=tid,
            name=raw["name"],
            artist=primary_artist.get("name", "Unknown"),
            artist_id=aid,
            album=raw.get("album", {}).get("name", ""),
            duration_ms=raw.get("duration_ms", 0),
            popularity=raw.get("popularity", 0),
            genres=genres_map.get(aid, []),
            energy=feat.get("energy", 0.0),
            danceability=feat.get("danceability", 0.0),
            valence=feat.get("valence", 0.0),
            tempo=feat.get("tempo", 0.0),
            acousticness=feat.get("acousticness", 0.0),
            instrumentalness=feat.get("instrumentalness", 0.0),
            speechiness=feat.get("speechiness", 0.0),
            liveness=feat.get("liveness", 0.0),
            loudness=feat.get("loudness", 0.0),
            key=feat.get("key", 0),
            mode=feat.get("mode", 0),
            time_signature=feat.get("time_signature", 4),
        )
        tracks.append(track)

    return PlaylistData(
        playlist_id=metadata["id"],
        name=metadata["name"],
        description=metadata["description"],
        owner=metadata["owner"],
        total_tracks=len(tracks),
        followers=metadata["followers"],
        image_url=metadata["image_url"],
        tracks=tracks,
    )
