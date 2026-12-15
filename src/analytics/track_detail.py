"""Detailed per-track listening history, merged release transparency, and artist siblings."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from src.analytics.forgotten import (
    ARCHETYPE_LABELS,
    _parse_iso_utc,
    classify_archetype,
    compute_forgotten_score,
    format_dormancy_human,
    format_duration_minutes,
)


def get_track_detail(
    conn: sqlite3.Connection,
    track_key: str,
    min_dormancy_days: int = 180,
) -> dict[str, Any] | None:
    """Return full listening cadence and transparency metadata for a single canonical track."""
    row = conn.execute(
        """
        SELECT
            track_key, canonical_title, canonical_artist,
            track_name, artist_name, album_name,
            primary_track_uri, primary_track_id,
            merged_uris_json, variant_count, match_type,
            is_saved, added_at, release_date, release_year,
            duration_ms, explicit,
            total_events, qualified_plays, skip_count, total_ms_played,
            completion_rate, first_played_at, last_played_at,
            peak_year, peak_month, peak_90d_plays, active_years,
            sparkline_years_json, platforms_json
        FROM tracks
        WHERE track_key = ?
        """,
        (track_key,),
    ).fetchone()

    if row is None:
        return None

    (
        track_key,
        canonical_title,
        canonical_artist,
        track_name,
        artist_name,
        album_name,
        primary_track_uri,
        primary_track_id,
        merged_uris_json,
        variant_count,
        match_type,
        is_saved_int,
        added_at,
        release_date,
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
        platforms_json,
    ) = row

    meta = dict(conn.execute("SELECT key, value FROM ingestion_meta").fetchall())
    ref_ts = meta.get("reference_date") or meta.get("dataset_max_ts") or last_played_at
    ref_dt = _parse_iso_utc(ref_ts)
    last_dt = _parse_iso_utc(last_played_at)
    dormancy_days = max(0, (ref_dt - last_dt).days)
    is_saved = bool(is_saved_int)

    arch = classify_archetype(
        qualified_plays=qualified_plays,
        peak_90d_plays=peak_90d_plays,
        is_saved=is_saved,
        dormancy_days=dormancy_days,
        active_years=active_years,
    )
    score_parts = compute_forgotten_score(
        qualified_plays=qualified_plays,
        total_ms_played=total_ms_played,
        peak_90d_plays=peak_90d_plays,
        completion_rate=completion_rate,
        is_saved=is_saved,
        dormancy_days=dormancy_days,
    )

    monthly_rows = conn.execute(
        """
        SELECT year_month, qualified_plays, total_events, skip_count, total_ms_played
        FROM track_monthly_stats
        WHERE track_key = ?
        ORDER BY year_month ASC
        """,
        (track_key,),
    ).fetchall()

    # Fetch other dormant tracks by the same artist for serendipitous rediscovery.
    sibling_rows = conn.execute(
        """
        SELECT
            track_key, track_name, album_name, primary_track_id,
            qualified_plays, last_played_at, peak_year
        FROM tracks
        WHERE canonical_artist = ? AND track_key != ? AND qualified_plays >= 3
        ORDER BY qualified_plays DESC
        LIMIT 12
        """,
        (canonical_artist, track_key),
    ).fetchall()

    artist_siblings = []
    for s in sibling_rows:
        s_dormancy = max(0, (ref_dt - _parse_iso_utc(s[5])).days)
        if s_dormancy >= min_dormancy_days:
            artist_siblings.append(
                {
                    "track_key": s[0],
                    "track_name": s[1],
                    "album_name": s[2],
                    "primary_track_id": s[3],
                    "spotify_url": f"https://open.spotify.com/track/{s[3]}",
                    "qualified_plays": s[4],
                    "last_played_at": s[5],
                    "dormancy_days": s_dormancy,
                    "dormancy_label": format_dormancy_human(s_dormancy),
                    "peak_year": s[6],
                }
            )

    return {
        "track_key": track_key,
        "canonical_title": canonical_title,
        "canonical_artist": canonical_artist,
        "track_name": track_name,
        "artist_name": artist_name,
        "album_name": album_name,
        "primary_track_uri": primary_track_uri,
        "primary_track_id": primary_track_id,
        "spotify_url": f"https://open.spotify.com/track/{primary_track_id}",
        "merged_variants": json.loads(merged_uris_json),
        "variant_count": variant_count,
        "match_type": match_type,
        "is_saved": is_saved,
        "added_at": added_at,
        "release_date": release_date,
        "release_year": release_year,
        "duration_ms": duration_ms,
        "explicit": bool(explicit_int),
        "total_events": total_events,
        "qualified_plays": qualified_plays,
        "skip_count": skip_count,
        "total_ms_played": total_ms_played,
        "total_minutes_played": round(total_ms_played / 60_000.0, 1),
        "duration_label": format_duration_minutes(total_ms_played),
        "completion_rate": completion_rate,
        "first_played_at": first_played_at,
        "last_played_at": last_played_at,
        "dormancy_days": dormancy_days,
        "dormancy_label": format_dormancy_human(dormancy_days),
        "peak_year": peak_year,
        "peak_month": peak_month,
        "peak_90d_plays": peak_90d_plays,
        "active_years": active_years,
        "sparkline_years": json.loads(sparkline_years_json),
        "platforms": json.loads(platforms_json),
        "archetype": arch,
        "archetype_label": ARCHETYPE_LABELS[arch],
        "score": score_parts["score"],
        "affinity_score": score_parts["affinity_score"],
        "dormancy_score": score_parts["dormancy_score"],
        "monthly_history": [
            {
                "year_month": r[0],
                "qualified_plays": r[1],
                "total_events": r[2],
                "skip_count": r[3],
                "total_ms_played": r[4],
            }
            for r in monthly_rows
        ],
        "artist_siblings": artist_siblings[:6],
    }
