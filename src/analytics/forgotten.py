"""Forgotten Favourites scoring, filtering, and era cadence analytics."""

from __future__ import annotations

import json
import math
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


ARCHETYPE_LABELS = {
    "former_obsession": "Former Obsession",
    "saved_neglected": "Saved & Neglected",
    "slow_fade": "Slow Fade",
    "deep_cut": "Vault Deep Cut",
}


@dataclass(frozen=True)
class ForgottenFilter:
    min_dormancy_days: int = 180
    max_dormancy_days: int | None = None
    min_plays: int = 5
    saved_only: bool = False
    peak_year: int | None = None
    archetype: str | None = None
    search: str | None = None
    sort_by: str = "score"
    limit: int = 50
    offset: int = 0


def _parse_iso_utc(ts_str: str) -> datetime:
    if ts_str.endswith("Z"):
        ts_str = ts_str[:-1] + "+00:00"
    dt = datetime.fromisoformat(ts_str)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def format_dormancy_human(days: int) -> str:
    if days < 30:
        return f"{days}d ago"
    if days < 365:
        months = round(days / 30.4)
        return f"{months}mo ago"
    years = days // 365
    rem_months = round((days % 365) / 30.4)
    if rem_months == 12:
        years += 1
        rem_months = 0
    if rem_months == 0:
        return f"{years}y ago"
    return f"{years}y {rem_months}mo ago"


def format_duration_minutes(total_ms: int) -> str:
    minutes = round(total_ms / 60_000)
    if minutes < 60:
        return f"{minutes}m"
    hours = minutes // 60
    rem = minutes % 60
    return f"{hours}h {rem}m" if rem else f"{hours}h"


def classify_archetype(
    *,
    qualified_plays: int,
    peak_90d_plays: int,
    is_saved: bool,
    dormancy_days: int,
    active_years: int,
) -> str:
    if peak_90d_plays >= 10 or (qualified_plays >= 8 and peak_90d_plays >= 0.45 * qualified_plays):
        return "former_obsession"
    if is_saved and dormancy_days >= 365:
        return "saved_neglected"
    if active_years >= 3:
        return "slow_fade"
    return "deep_cut"


def compute_forgotten_score(
    *,
    qualified_plays: int,
    total_ms_played: int,
    peak_90d_plays: int,
    completion_rate: float,
    is_saved: bool,
    dormancy_days: int,
) -> dict[str, float]:
    """Compute an explainable 0-100 Forgotten Favourite score and its components."""
    total_minutes = total_ms_played / 60_000.0

    plays_pts = min(28.0, 28.0 * (math.log1p(qualified_plays) / math.log1p(60)))
    intensity_pts = min(14.0, 14.0 * (math.log1p(peak_90d_plays) / math.log1p(25)))
    time_pts = min(8.0, 8.0 * (math.log1p(total_minutes) / math.log1p(180)))
    saved_pts = 5.0 if is_saved else 0.0

    quality_multiplier = 0.55 + 0.45 * max(0.0, min(1.0, completion_rate))
    affinity_score = (plays_pts + intensity_pts + time_pts + saved_pts) * quality_multiplier

    dormancy_score = 45.0 * (1.0 - math.exp(-max(0, dormancy_days) / 730.0))
    total_score = min(100.0, affinity_score + dormancy_score)

    return {
        "score": round(total_score, 1),
        "affinity_score": round(affinity_score, 1),
        "dormancy_score": round(dormancy_score, 1),
    }


def get_ingestion_summary(conn: sqlite3.Connection) -> dict[str, Any]:
    """Return high-level dataset summary and metadata without exposing raw events."""
    meta_rows = conn.execute("SELECT key, value FROM ingestion_meta").fetchall()
    meta = {k: v for k, v in meta_rows}

    totals = conn.execute(
        """
        SELECT
            COUNT(*) AS canonical_tracks,
            SUM(qualified_plays) AS total_qualified_plays,
            SUM(total_ms_played) AS total_ms_played,
            SUM(CASE WHEN is_saved = 1 THEN 1 ELSE 0 END) AS saved_tracks_in_history,
            COUNT(DISTINCT canonical_artist) AS unique_artists
        FROM tracks
        """
    ).fetchone()

    year_rows = conn.execute(
        """
        SELECT SUBSTR(year_month, 1, 4) AS yr, SUM(qualified_plays) AS plays
        FROM track_monthly_stats
        GROUP BY yr
        ORDER BY yr ASC
        """
    ).fetchall()

    return {
        "dataset_min_ts": meta.get("dataset_min_ts"),
        "dataset_max_ts": meta.get("dataset_max_ts"),
        "reference_date": meta.get("reference_date"),
        "min_year": int(meta.get("min_year", 2016)),
        "max_year": int(meta.get("max_year", 2026)),
        "music_events_ingested": int(meta.get("music_events_ingested", 0)),
        "excluded_non_music": int(meta.get("excluded_non_music", 0)),
        "excluded_incognito": int(meta.get("excluded_incognito", 0)),
        "unique_raw_uris": int(meta.get("unique_raw_uris", 0)),
        "canonical_tracks_count": int(totals[0] or 0),
        "total_qualified_plays": int(totals[1] or 0),
        "total_hours_played": round((totals[2] or 0) / 3_600_000.0, 1),
        "saved_tracks_count": int(meta.get("saved_tracks_count", 0)),
        "saved_tracks_matched": int(totals[3] or 0),
        "unique_artists": int(totals[4] or 0),
        "yearly_plays": [{"year": int(r[0]), "plays": int(r[1] or 0)} for r in year_rows],
    }


def query_forgotten_favourites(
    conn: sqlite3.Connection, filters: ForgottenFilter
) -> dict[str, Any]:
    """
    Query and score Forgotten Favourites candidates according to interactive user filters.
    Returns ranked tracks, total match count, and era cadence counts across all dataset years.
    """
    meta = dict(conn.execute("SELECT key, value FROM ingestion_meta").fetchall())
    ref_ts = meta.get("reference_date") or meta.get("dataset_max_ts")
    if not ref_ts:
        return {
            "reference_date": None,
            "total_matches": 0,
            "era_cadence": [],
            "archetype_counts": {},
            "items": [],
        }

    ref_dt = _parse_iso_utc(ref_ts)
    min_year = int(meta.get("min_year", 2016))
    max_year = int(meta.get("max_year", 2026))

    where_clauses = ["qualified_plays >= ?"]
    params: list[Any] = [filters.min_plays]

    if filters.saved_only:
        where_clauses.append("is_saved = 1")

    if filters.search and filters.search.strip():
        needle = f"%{filters.search.strip().lower()}%"
        where_clauses.append(
            "(LOWER(track_name) LIKE ? OR LOWER(artist_name) LIKE ? OR LOWER(album_name) LIKE ?)"
        )
        params.extend([needle, needle, needle])

    sql = f"""
        SELECT
            track_key, track_name, artist_name, album_name,
            primary_track_uri, primary_track_id,
            variant_count, match_type, is_saved, added_at,
            release_year, duration_ms, explicit,
            total_events, qualified_plays, skip_count, total_ms_played,
            completion_rate, first_played_at, last_played_at,
            peak_year, peak_month, peak_90d_plays, active_years,
            sparkline_years_json
        FROM tracks
        WHERE {' AND '.join(where_clauses)}
    """

    rows = conn.execute(sql, params).fetchall()

    era_counts: dict[int, int] = {y: 0 for y in range(min_year, max_year + 1)}
    archetype_counts: dict[str, int] = {k: 0 for k in ARCHETYPE_LABELS}
    candidates: list[dict[str, Any]] = []

    for row in rows:
        (
            track_key,
            track_name,
            artist_name,
            album_name,
            primary_track_uri,
            primary_track_id,
            variant_count,
            match_type,
            is_saved_int,
            added_at,
            release_year,
            duration_ms,
            explicit_int,
            total_events,
            qualified_plays,
            skip_count,
            total_ms_played,
            completion_rate,
            first_played_at,
            last_played_at,
            peak_year,
            peak_month,
            peak_90d_plays,
            active_years,
            sparkline_years_json,
        ) = row

        last_dt = _parse_iso_utc(last_played_at)
        dormancy_days = max(0, (ref_dt - last_dt).days)

        if dormancy_days < filters.min_dormancy_days:
            continue
        if filters.max_dormancy_days is not None and dormancy_days > filters.max_dormancy_days:
            continue

        is_saved = bool(is_saved_int)
        arch = classify_archetype(
            qualified_plays=qualified_plays,
            peak_90d_plays=peak_90d_plays,
            is_saved=is_saved,
            dormancy_days=dormancy_days,
            active_years=active_years,
        )

        archetype_counts[arch] = archetype_counts.get(arch, 0) + 1
        if filters.archetype and arch != filters.archetype:
            continue

        era_counts[peak_year] = era_counts.get(peak_year, 0) + 1
        if filters.peak_year is not None and peak_year != filters.peak_year:
            continue

        score_parts = compute_forgotten_score(
            qualified_plays=qualified_plays,
            total_ms_played=total_ms_played,
            peak_90d_plays=peak_90d_plays,
            completion_rate=completion_rate,
            is_saved=is_saved,
            dormancy_days=dormancy_days,
        )

        dormancy_label = format_dormancy_human(dormancy_days)
        duration_label = format_duration_minutes(total_ms_played)
        pct = round(completion_rate * 100)
        reason_summary = (
            f"{qualified_plays} plays ({duration_label}) · "
            f"Peaked {peak_year} · Last heard {dormancy_label} · {pct}% completion"
        )

        candidates.append(
            {
                "track_key": track_key,
                "track_name": track_name,
                "artist_name": artist_name,
                "album_name": album_name,
                "primary_track_uri": primary_track_uri,
                "primary_track_id": primary_track_id,
                "spotify_url": f"https://open.spotify.com/track/{primary_track_id}",
                "variant_count": variant_count,
                "match_type": match_type,
                "is_saved": is_saved,
                "added_at": added_at,
                "release_year": release_year,
                "duration_ms": duration_ms,
                "explicit": bool(explicit_int),
                "total_events": total_events,
                "qualified_plays": qualified_plays,
                "skip_count": skip_count,
                "total_ms_played": total_ms_played,
                "total_minutes_played": round(total_ms_played / 60_000.0, 1),
                "completion_rate": completion_rate,
                "first_played_at": first_played_at,
                "last_played_at": last_played_at,
                "dormancy_days": dormancy_days,
                "dormancy_label": dormancy_label,
                "peak_year": peak_year,
                "peak_month": peak_month,
                "peak_90d_plays": peak_90d_plays,
                "active_years": active_years,
                "sparkline_years": json.loads(sparkline_years_json),
                "archetype": arch,
                "archetype_label": ARCHETYPE_LABELS[arch],
                "score": score_parts["score"],
                "affinity_score": score_parts["affinity_score"],
                "dormancy_score": score_parts["dormancy_score"],
                "reason_summary": reason_summary,
            }
        )

    sort_key_map = {
        "score": lambda c: (c["score"], c["qualified_plays"], c["dormancy_days"]),
        "plays": lambda c: (c["qualified_plays"], c["score"], c["dormancy_days"]),
        "dormancy": lambda c: (c["dormancy_days"], c["score"], c["qualified_plays"]),
        "peak_90d": lambda c: (c["peak_90d_plays"], c["score"], c["qualified_plays"]),
        "minutes": lambda c: (c["total_ms_played"], c["score"], c["qualified_plays"]),
    }
    sorter = sort_key_map.get(filters.sort_by, sort_key_map["score"])
    candidates.sort(key=sorter, reverse=True)

    total_matches = len(candidates)
    paginated = candidates[filters.offset : filters.offset + filters.limit]

    return {
        "reference_date": ref_ts,
        "min_year": min_year,
        "max_year": max_year,
        "total_matches": total_matches,
        "era_cadence": [
            {"year": yr, "count": era_counts[yr]} for yr in range(min_year, max_year + 1)
        ],
        "archetype_counts": archetype_counts,
        "items": paginated,
    }
