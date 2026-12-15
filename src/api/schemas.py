"""Pydantic response schemas for the Music Intelligence API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    database_ready: bool
    canonical_tracks_count: int = 0


class YearPlayCount(BaseModel):
    year: int
    plays: int


class DatasetSummaryResponse(BaseModel):
    dataset_min_ts: str | None
    dataset_max_ts: str | None
    reference_date: str | None
    min_year: int
    max_year: int
    music_events_ingested: int
    excluded_non_music: int
    excluded_incognito: int
    unique_raw_uris: int
    canonical_tracks_count: int
    total_qualified_plays: int
    total_hours_played: float
    saved_tracks_count: int
    saved_tracks_matched: int
    unique_artists: int
    yearly_plays: list[YearPlayCount]


class EraCount(BaseModel):
    year: int
    count: int


class ForgottenTrackItem(BaseModel):
    track_key: str
    track_name: str
    artist_name: str
    album_name: str
    primary_track_uri: str
    primary_track_id: str
    spotify_url: str
    variant_count: int
    match_type: str
    is_saved: bool
    added_at: str | None
    release_year: int | None
    duration_ms: int | None
    explicit: bool
    total_events: int
    qualified_plays: int
    skip_count: int
    total_ms_played: int
    total_minutes_played: float
    completion_rate: float
    first_played_at: str
    last_played_at: str
    dormancy_days: int
    dormancy_label: str
    peak_year: int
    peak_month: str
    peak_90d_plays: int
    active_years: int
    sparkline_years: list[int]
    archetype: str
    archetype_label: str
    score: float
    affinity_score: float
    dormancy_score: float
    reason_summary: str


class ForgottenListResponse(BaseModel):
    reference_date: str | None
    min_year: int = 2016
    max_year: int = 2026
    total_matches: int
    era_cadence: list[EraCount]
    archetype_counts: dict[str, int]
    items: list[ForgottenTrackItem]


class MergedVariant(BaseModel):
    uri: str
    track_id: str
    track_name: str
    album_name: str
    events: int
    qualified_plays: int
    is_saved: bool


class MonthlyStat(BaseModel):
    year_month: str
    qualified_plays: int
    total_events: int
    skip_count: int
    total_ms_played: int


class ArtistSibling(BaseModel):
    track_key: str
    track_name: str
    album_name: str
    primary_track_id: str
    spotify_url: str
    qualified_plays: int
    last_played_at: str
    dormancy_days: int
    dormancy_label: str
    peak_year: int


class TrackDetailResponse(BaseModel):
    track_key: str
    canonical_title: str
    canonical_artist: str
    track_name: str
    artist_name: str
    album_name: str
    primary_track_uri: str
    primary_track_id: str
    spotify_url: str
    merged_variants: list[MergedVariant]
    variant_count: int
    match_type: str
    is_saved: bool
    added_at: str | None
    release_date: str | None
    release_year: int | None
    duration_ms: int | None
    explicit: bool
    total_events: int
    qualified_plays: int
    skip_count: int
    total_ms_played: int
    total_minutes_played: float
    duration_label: str
    completion_rate: float
    first_played_at: str
    last_played_at: str
    dormancy_days: int
    dormancy_label: str
    peak_year: int
    peak_month: str
    peak_90d_plays: int
    active_years: int
    sparkline_years: list[int]
    platforms: dict[str, int] = Field(default_factory=dict)
    archetype: str
    archetype_label: str
    score: float
    affinity_score: float
    dormancy_score: float
    monthly_history: list[MonthlyStat]
    artist_siblings: list[ArtistSibling]
