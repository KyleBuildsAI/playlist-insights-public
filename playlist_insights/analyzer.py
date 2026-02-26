"""Analyze playlist data: genre distribution, audio features, mood, diversity, and outliers."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from statistics import mean, median, stdev

from .spotify_client import PlaylistData, TrackData


@dataclass
class GenreDistribution:
    """Genre frequency counts and percentages."""

    counts: dict[str, int] = field(default_factory=dict)
    percentages: dict[str, float] = field(default_factory=dict)
    top_genres: list[tuple[str, int]] = field(default_factory=list)


@dataclass
class FeatureStats:
    """Descriptive statistics for a single audio feature."""

    name: str
    mean: float
    median: float
    std: float
    min: float
    max: float
    values: list[float] = field(default_factory=list)


@dataclass
class MoodPoint:
    """A single point on the mood timeline."""

    index: int
    track_name: str
    artist: str
    energy: float
    valence: float
    mood_label: str


@dataclass
class MoodCluster:
    """Tracks grouped into mood quadrants based on valence and energy."""

    happy: list[str] = field(default_factory=list)       # high valence, high energy
    sad: list[str] = field(default_factory=list)          # low valence, low energy
    energetic: list[str] = field(default_factory=list)    # low valence, high energy
    chill: list[str] = field(default_factory=list)        # high valence, low energy


@dataclass
class BPMStats:
    """Tempo / BPM statistics."""

    mean_bpm: float
    median_bpm: float
    min_bpm: float
    max_bpm: float
    std_bpm: float
    bpm_values: list[float] = field(default_factory=list)


@dataclass
class OutlierTrack:
    """A track flagged as an outlier in one or more features."""

    track_name: str
    artist: str
    reasons: list[str] = field(default_factory=list)


@dataclass
class PlaylistAnalysis:
    """Complete analysis results for a playlist."""

    playlist_name: str
    total_tracks: int
    total_duration_min: float
    genres: GenreDistribution
    features: dict[str, FeatureStats]
    mood_timeline: list[MoodPoint]
    mood_clusters: MoodCluster
    diversity_score: float
    bpm_stats: BPMStats
    outliers: list[OutlierTrack]


def _classify_mood(valence: float, energy: float) -> str:
    """Classify a track into a mood quadrant."""
    if valence >= 0.5 and energy >= 0.5:
        return "happy"
    elif valence < 0.5 and energy < 0.5:
        return "sad"
    elif valence < 0.5 and energy >= 0.5:
        return "energetic"
    else:
        return "chill"


def analyze_genres(tracks: list[TrackData]) -> GenreDistribution:
    """Compute genre frequency distribution across all tracks."""
    counter: Counter[str] = Counter()
    for track in tracks:
        for genre in track.genres:
            counter[genre] += 1

    total = sum(counter.values()) or 1
    percentages = {g: round(c / total * 100, 1) for g, c in counter.items()}
    top = counter.most_common(15)

    return GenreDistribution(counts=dict(counter), percentages=percentages, top_genres=top)


def analyze_feature(tracks: list[TrackData], feature_name: str) -> FeatureStats:
    """Compute descriptive statistics for a single audio feature."""
    values = [getattr(t, feature_name) for t in tracks]
    if not values:
        return FeatureStats(name=feature_name, mean=0, median=0, std=0, min=0, max=0)

    return FeatureStats(
        name=feature_name,
        mean=round(mean(values), 3),
        median=round(median(values), 3),
        std=round(stdev(values), 3) if len(values) > 1 else 0.0,
        min=round(min(values), 3),
        max=round(max(values), 3),
        values=values,
    )


def build_mood_timeline(tracks: list[TrackData]) -> list[MoodPoint]:
    """Build a mood timeline following track order in the playlist."""
    timeline = []
    for i, track in enumerate(tracks):
        label = _classify_mood(track.valence, track.energy)
        timeline.append(
            MoodPoint(
                index=i + 1,
                track_name=track.name,
                artist=track.artist,
                energy=track.energy,
                valence=track.valence,
                mood_label=label,
            )
        )
    return timeline


def cluster_moods(tracks: list[TrackData]) -> MoodCluster:
    """Assign tracks to mood quadrants (happy/sad/energetic/chill)."""
    clusters = MoodCluster()
    for track in tracks:
        label = _classify_mood(track.valence, track.energy)
        display = f"{track.name} - {track.artist}"
        getattr(clusters, label).append(display)
    return clusters


def compute_diversity_score(genres: GenreDistribution, tracks: list[TrackData]) -> float:
    """Compute a 0-1 diversity score based on genre spread and artist uniqueness.

    Higher values indicate more diverse playlists.
    """
    unique_genres = len(genres.counts)
    unique_artists = len(set(t.artist for t in tracks))
    total = len(tracks) or 1

    genre_diversity = min(unique_genres / max(total * 0.5, 1), 1.0)
    artist_diversity = min(unique_artists / total, 1.0)

    return round((genre_diversity * 0.6 + artist_diversity * 0.4), 3)


def compute_bpm_stats(tracks: list[TrackData]) -> BPMStats:
    """Compute BPM / tempo statistics."""
    tempos = [t.tempo for t in tracks if t.tempo > 0]
    if not tempos:
        return BPMStats(0, 0, 0, 0, 0)

    return BPMStats(
        mean_bpm=round(mean(tempos), 1),
        median_bpm=round(median(tempos), 1),
        min_bpm=round(min(tempos), 1),
        max_bpm=round(max(tempos), 1),
        std_bpm=round(stdev(tempos), 1) if len(tempos) > 1 else 0.0,
        bpm_values=tempos,
    )


def detect_outliers(tracks: list[TrackData]) -> list[OutlierTrack]:
    """Detect tracks that are statistical outliers in key audio features.

    A track is an outlier if any feature is more than 2 standard deviations
    from the mean.
    """
    features = ["energy", "danceability", "valence", "tempo", "acousticness"]
    stats = {}
    for feat in features:
        values = [getattr(t, feat) for t in tracks]
        if len(values) > 1:
            m = mean(values)
            s = stdev(values)
            stats[feat] = (m, s)

    outliers = []
    for track in tracks:
        reasons = []
        for feat in features:
            if feat not in stats:
                continue
            m, s = stats[feat]
            if s == 0:
                continue
            val = getattr(track, feat)
            z = abs(val - m) / s
            if z > 2.0:
                direction = "high" if val > m else "low"
                reasons.append(f"{feat} is unusually {direction} ({val:.2f}, z={z:.1f})")
        if reasons:
            outliers.append(OutlierTrack(track.name, track.artist, reasons))

    return outliers


def analyze_playlist(playlist: PlaylistData) -> PlaylistAnalysis:
    """Run the full analysis pipeline on a playlist.

    Returns a PlaylistAnalysis with all computed metrics.
    """
    tracks = playlist.tracks

    genres = analyze_genres(tracks)

    feature_names = ["energy", "danceability", "valence", "tempo", "acousticness"]
    features = {name: analyze_feature(tracks, name) for name in feature_names}

    mood_timeline = build_mood_timeline(tracks)
    mood_clusters = cluster_moods(tracks)
    diversity = compute_diversity_score(genres, tracks)
    bpm = compute_bpm_stats(tracks)
    outliers = detect_outliers(tracks)

    total_duration = sum(t.duration_ms for t in tracks) / 60000.0

    return PlaylistAnalysis(
        playlist_name=playlist.name,
        total_tracks=playlist.total_tracks,
        total_duration_min=round(total_duration, 1),
        genres=genres,
        features=features,
        mood_timeline=mood_timeline,
        mood_clusters=mood_clusters,
        diversity_score=diversity,
        bpm_stats=bpm,
        outliers=outliers,
    )
