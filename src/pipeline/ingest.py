"""Privacy-first ingestion pipeline from raw Spotify exports to local SQLite."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.pipeline.normalize import (
    build_canonical_identity,
    categorize_platform,
    extract_track_id,
    is_qualified_play,
    is_skip_event,
)

# Explicit privacy allowlist: only analytical fields required for music intelligence.
# Sensitive identifiers such as ip_addr, conn_country, and offline_timestamp are never retained.
ALLOWED_STREAM_FIELDS = frozenset(
    {
        "ts",
        "ms_played",
        "master_metadata_track_name",
        "master_metadata_album_artist_name",
        "master_metadata_album_album_name",
        "spotify_track_uri",
        "reason_end",
        "skipped",
        "incognito_mode",
        "platform",
    }
)

ALLOWED_SAVED_FIELDS = frozenset(
    {
        "track_id",
        "track_name",
        "artist_names",
        "album_name",
        "release_date",
        "duration_ms",
        "explicit",
        "added_at",
    }
)

DEFAULT_HISTORY_DIR = Path("data/Spotify Extended Streaming History")
DEFAULT_SAVED_CSV = Path("data/saved_tracks.csv")
DEFAULT_DB_PATH = Path("data/processed/music_intelligence.db")

_NINETY_DAYS_SECONDS = 90 * 86_400


@dataclass
class _TrackAccumulator:
    track_key: str
    canonical_title: str
    canonical_artist: str
    stripped_edition_tag: bool
    total_events: int = 0
    qualified_plays: int = 0
    skip_count: int = 0
    total_ms_played: int = 0
    first_played_at: str | None = None
    last_played_at: str | None = None
    first_qualified_at: str | None = None
    last_qualified_at: str | None = None
    qualified_timestamps: list[int] = field(default_factory=list)
    year_counts: Counter[int] = field(default_factory=Counter)
    month_qualified: Counter[str] = field(default_factory=Counter)
    month_events: Counter[str] = field(default_factory=Counter)
    month_skips: Counter[str] = field(default_factory=Counter)
    month_ms: Counter[str] = field(default_factory=Counter)
    platforms: Counter[str] = field(default_factory=Counter)
    uri_variants: dict[str, dict[str, Any]] = field(default_factory=dict)
    raw_title_counts: Counter[str] = field(default_factory=Counter)
    raw_artist_counts: Counter[str] = field(default_factory=Counter)
    raw_album_counts: Counter[str] = field(default_factory=Counter)


def _parse_iso_utc(ts_str: str) -> datetime:
    if ts_str.endswith("Z"):
        ts_str = ts_str[:-1] + "+00:00"
    dt = datetime.fromisoformat(ts_str)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _compute_peak_90d_plays(sorted_epochs: list[int]) -> int:
    if not sorted_epochs:
        return 0
    best = 1
    left = 0
    for right, ts in enumerate(sorted_epochs):
        while ts - sorted_epochs[left] > _NINETY_DAYS_SECONDS:
            left += 1
        window = right - left + 1
        if window > best:
            best = window
    return best


def _load_saved_tracks(saved_csv: Path) -> dict[str, dict[str, Any]]:
    saved_by_id: dict[str, dict[str, Any]] = {}
    if not saved_csv.exists():
        return saved_by_id

    with saved_csv.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            clean_row = {k: row.get(k) for k in ALLOWED_SAVED_FIELDS}
            tid = (clean_row.get("track_id") or "").strip()
            if not tid:
                continue
            try:
                duration_ms = int(clean_row["duration_ms"]) if clean_row.get("duration_ms") else None
            except ValueError:
                duration_ms = None
            release_date = (clean_row.get("release_date") or "").strip() or None
            release_year = None
            if release_date and len(release_date) >= 4 and release_date[:4].isdigit():
                release_year = int(release_date[:4])
            explicit_raw = str(clean_row.get("explicit") or "").strip().lower()
            saved_by_id[tid] = {
                "track_id": tid,
                "track_name": (clean_row.get("track_name") or "").strip(),
                "artist_names": (clean_row.get("artist_names") or "").strip(),
                "album_name": (clean_row.get("album_name") or "").strip(),
                "release_date": release_date,
                "release_year": release_year,
                "duration_ms": duration_ms,
                "explicit": 1 if explicit_raw in {"true", "1", "yes"} else 0,
                "added_at": (clean_row.get("added_at") or "").strip() or None,
            }
    return saved_by_id


def _create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA journal_mode = WAL;
        PRAGMA synchronous = NORMAL;

        DROP TABLE IF EXISTS track_monthly_stats;
        DROP TABLE IF EXISTS tracks;
        DROP TABLE IF EXISTS ingestion_meta;

        CREATE TABLE tracks (
            track_key TEXT PRIMARY KEY,
            canonical_title TEXT NOT NULL,
            canonical_artist TEXT NOT NULL,
            track_name TEXT NOT NULL,
            artist_name TEXT NOT NULL,
            album_name TEXT NOT NULL,
            primary_track_uri TEXT NOT NULL,
            primary_track_id TEXT NOT NULL,
            merged_uris_json TEXT NOT NULL,
            variant_count INTEGER NOT NULL,
            match_type TEXT NOT NULL,
            is_saved INTEGER NOT NULL DEFAULT 0,
            added_at TEXT,
            release_date TEXT,
            release_year INTEGER,
            duration_ms INTEGER,
            explicit INTEGER NOT NULL DEFAULT 0,
            total_events INTEGER NOT NULL,
            qualified_plays INTEGER NOT NULL,
            skip_count INTEGER NOT NULL,
            total_ms_played INTEGER NOT NULL,
            completion_rate REAL NOT NULL,
            first_played_at TEXT NOT NULL,
            last_played_at TEXT NOT NULL,
            peak_year INTEGER NOT NULL,
            peak_month TEXT NOT NULL,
            peak_90d_plays INTEGER NOT NULL,
            active_years INTEGER NOT NULL,
            sparkline_years_json TEXT NOT NULL,
            platforms_json TEXT NOT NULL
        );

        CREATE INDEX idx_tracks_last_played ON tracks(last_played_at);
        CREATE INDEX idx_tracks_qualified_plays ON tracks(qualified_plays);
        CREATE INDEX idx_tracks_peak_year ON tracks(peak_year);
        CREATE INDEX idx_tracks_is_saved ON tracks(is_saved);
        CREATE INDEX idx_tracks_artist ON tracks(canonical_artist);

        CREATE TABLE track_monthly_stats (
            track_key TEXT NOT NULL,
            year_month TEXT NOT NULL,
            qualified_plays INTEGER NOT NULL,
            total_events INTEGER NOT NULL,
            skip_count INTEGER NOT NULL,
            total_ms_played INTEGER NOT NULL,
            PRIMARY KEY (track_key, year_month),
            FOREIGN KEY (track_key) REFERENCES tracks(track_key) ON DELETE CASCADE
        );

        CREATE INDEX idx_monthly_ym ON track_monthly_stats(year_month);

        CREATE TABLE ingestion_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )


def build_database(
    history_dir: Path = DEFAULT_HISTORY_DIR,
    saved_csv: Path = DEFAULT_SAVED_CSV,
    output_db: Path = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """
    Ingest local Spotify Extended Streaming History JSON files and saved_tracks.csv
    into an anonymized, indexed analytical SQLite database.
    """
    if not history_dir.exists():
        raise FileNotFoundError(f"Streaming history directory not found: {history_dir}")

    json_files = sorted(history_dir.glob("Streaming_History_Audio_*.json"))
    if not json_files:
        raise FileNotFoundError(f"No Streaming_History_Audio_*.json files found in {history_dir}")

    saved_by_id = _load_saved_tracks(saved_csv)

    accumulators: dict[str, _TrackAccumulator] = {}
    unique_raw_uris: set[str] = set()
    saved_ids_matched: set[str] = set()

    total_raw_audio_records = 0
    music_events_ingested = 0
    excluded_non_music = 0
    excluded_incognito = 0
    min_ts: str | None = None
    max_ts: str | None = None

    for json_path in json_files:
        with json_path.open("r", encoding="utf-8") as handle:
            records = json.load(handle)

        for raw in records:
            total_raw_audio_records += 1
            # Project immediately onto the strict allowlist; discard all other keys.
            rec = {k: raw.get(k) for k in ALLOWED_STREAM_FIELDS}

            if rec.get("incognito_mode"):
                excluded_incognito += 1
                continue

            uri = rec.get("spotify_track_uri")
            track_id = extract_track_id(uri)
            track_name = rec.get("master_metadata_track_name")
            artist_name = rec.get("master_metadata_album_artist_name")
            ts_str = rec.get("ts")

            if not track_id or not track_name or not artist_name or not ts_str:
                excluded_non_music += 1
                continue

            music_events_ingested += 1
            unique_raw_uris.add(uri)

            dt = _parse_iso_utc(ts_str)
            ts_iso = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            epoch_sec = int(dt.timestamp())
            ym = dt.strftime("%Y-%m")
            year = dt.year

            if min_ts is None or ts_iso < min_ts:
                min_ts = ts_iso
            if max_ts is None or ts_iso > max_ts:
                max_ts = ts_iso

            identity = build_canonical_identity(track_name, artist_name)
            acc = accumulators.get(identity.track_key)
            if acc is None:
                acc = _TrackAccumulator(
                    track_key=identity.track_key,
                    canonical_title=identity.canonical_title,
                    canonical_artist=identity.canonical_artist,
                    stripped_edition_tag=identity.stripped_edition_tag,
                )
                accumulators[identity.track_key] = acc

            saved_meta = saved_by_id.get(track_id)
            if saved_meta:
                saved_ids_matched.add(track_id)
            duration_ms = saved_meta["duration_ms"] if saved_meta else None

            ms_played = max(0, int(rec.get("ms_played") or 0))
            qualified = is_qualified_play(ms_played, duration_ms=duration_ms)
            skipped = is_skip_event(ms_played, rec.get("skipped"), rec.get("reason_end"))

            acc.total_events += 1
            acc.total_ms_played += ms_played
            acc.month_events[ym] += 1
            acc.month_ms[ym] += ms_played

            if acc.first_played_at is None or ts_iso < acc.first_played_at:
                acc.first_played_at = ts_iso
            if acc.last_played_at is None or ts_iso > acc.last_played_at:
                acc.last_played_at = ts_iso

            album_name = (rec.get("master_metadata_album_album_name") or "").strip() or "Unknown Album"
            acc.raw_title_counts[track_name.strip()] += 1
            acc.raw_artist_counts[artist_name.strip()] += 1
            acc.raw_album_counts[album_name] += 1

            variant = acc.uri_variants.get(uri)
            if variant is None:
                variant = {
                    "uri": uri,
                    "track_id": track_id,
                    "track_name": track_name.strip(),
                    "album_name": album_name,
                    "events": 0,
                    "qualified_plays": 0,
                    "is_saved": bool(saved_meta),
                }
                acc.uri_variants[uri] = variant
            variant["events"] += 1

            if qualified:
                acc.qualified_plays += 1
                acc.qualified_timestamps.append(epoch_sec)
                acc.year_counts[year] += 1
                acc.month_qualified[ym] += 1
                acc.platforms[categorize_platform(rec.get("platform"))] += 1
                variant["qualified_plays"] += 1
                if acc.first_qualified_at is None or ts_iso < acc.first_qualified_at:
                    acc.first_qualified_at = ts_iso
                if acc.last_qualified_at is None or ts_iso > acc.last_qualified_at:
                    acc.last_qualified_at = ts_iso
            elif skipped:
                acc.skip_count += 1
                acc.month_skips[ym] += 1

    if min_ts is None or max_ts is None:
        raise ValueError("No valid music listening events found in streaming history.")

    min_year = int(min_ts[:4])
    max_year = int(max_ts[:4])
    all_years = list(range(min_year, max_year + 1))

    output_db.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = output_db.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    conn = sqlite3.connect(tmp_db)
    try:
        _create_schema(conn)

        track_rows = []
        monthly_rows = []

        for acc in accumulators.values():
            # Choose primary variant: prefer a saved variant, otherwise highest qualified plays.
            variants_sorted = sorted(
                acc.uri_variants.values(),
                key=lambda v: (v["is_saved"], v["qualified_plays"], v["events"]),
                reverse=True,
            )
            primary_variant = variants_sorted[0]
            saved_matches = [
                saved_by_id[v["track_id"]]
                for v in variants_sorted
                if v["track_id"] in saved_by_id
            ]
            primary_saved = saved_matches[0] if saved_matches else None

            display_title = (
                primary_saved["track_name"]
                if primary_saved and primary_saved["track_name"]
                else acc.raw_title_counts.most_common(1)[0][0]
            )
            display_artist = acc.raw_artist_counts.most_common(1)[0][0]
            display_album = (
                primary_saved["album_name"]
                if primary_saved and primary_saved["album_name"]
                else acc.raw_album_counts.most_common(1)[0][0]
            )

            sorted_epochs = sorted(acc.qualified_timestamps)
            peak_90d = _compute_peak_90d_plays(sorted_epochs)

            if acc.year_counts:
                peak_year = max(
                    acc.year_counts.items(), key=lambda kv: (kv[1], -kv[0])
                )[0]
                peak_month = max(
                    acc.month_qualified.items(), key=lambda kv: (kv[1], kv[0])
                )[0]
            else:
                peak_year = int((acc.first_played_at or min_ts)[:4])
                peak_month = (acc.first_played_at or min_ts)[:7]

            completion_rate = (
                round(acc.qualified_plays / acc.total_events, 4)
                if acc.total_events > 0
                else 0.0
            )
            sparkline = [acc.year_counts.get(y, 0) for y in all_years]

            variant_count = len(variants_sorted)
            if variant_count > 1:
                match_type = "canonical_merged"
            elif acc.stripped_edition_tag:
                match_type = "edition_normalized"
            else:
                match_type = "single_uri"

            earliest_added = None
            if saved_matches:
                added_dates = [s["added_at"] for s in saved_matches if s.get("added_at")]
                earliest_added = min(added_dates) if added_dates else None

            track_rows.append(
                (
                    acc.track_key,
                    acc.canonical_title,
                    acc.canonical_artist,
                    display_title,
                    display_artist,
                    display_album,
                    primary_variant["uri"],
                    primary_variant["track_id"],
                    json.dumps(variants_sorted, ensure_ascii=False),
                    variant_count,
                    match_type,
                    1 if primary_saved else 0,
                    earliest_added,
                    primary_saved["release_date"] if primary_saved else None,
                    primary_saved["release_year"] if primary_saved else None,
                    primary_saved["duration_ms"] if primary_saved else None,
                    primary_saved["explicit"] if primary_saved else 0,
                    acc.total_events,
                    acc.qualified_plays,
                    acc.skip_count,
                    acc.total_ms_played,
                    completion_rate,
                    acc.first_qualified_at or acc.first_played_at,
                    acc.last_qualified_at or acc.last_played_at,
                    peak_year,
                    peak_month,
                    peak_90d,
                    len(acc.year_counts),
                    json.dumps(sparkline),
                    json.dumps(dict(acc.platforms)),
                )
            )

            for ym, ev_count in sorted(acc.month_events.items()):
                monthly_rows.append(
                    (
                        acc.track_key,
                        ym,
                        acc.month_qualified.get(ym, 0),
                        ev_count,
                        acc.month_skips.get(ym, 0),
                        acc.month_ms.get(ym, 0),
                    )
                )

        conn.executemany(
            """
            INSERT INTO tracks (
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
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            track_rows,
        )

        conn.executemany(
            """
            INSERT INTO track_monthly_stats (
                track_key, year_month, qualified_plays,
                total_events, skip_count, total_ms_played
            ) VALUES (?,?,?,?,?,?)
            """,
            monthly_rows,
        )

        meta = {
            "dataset_min_ts": min_ts,
            "dataset_max_ts": max_ts,
            "reference_date": max_ts,
            "min_year": str(min_year),
            "max_year": str(max_year),
            "total_raw_audio_records": str(total_raw_audio_records),
            "music_events_ingested": str(music_events_ingested),
            "excluded_non_music": str(excluded_non_music),
            "excluded_incognito": str(excluded_incognito),
            "unique_raw_uris": str(len(unique_raw_uris)),
            "canonical_tracks_count": str(len(track_rows)),
            "saved_tracks_count": str(len(saved_by_id)),
            "saved_tracks_matched": str(len(saved_ids_matched)),
            "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        conn.executemany(
            "INSERT INTO ingestion_meta (key, value) VALUES (?, ?)",
            list(meta.items()),
        )
        conn.commit()
    finally:
        conn.close()

    os.replace(tmp_db, output_db)
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build the local SQLite database for Music Intelligence."
    )
    parser.add_argument("--history-dir", type=Path, default=DEFAULT_HISTORY_DIR)
    parser.add_argument("--saved-csv", type=Path, default=DEFAULT_SAVED_CSV)
    parser.add_argument("--output-db", type=Path, default=DEFAULT_DB_PATH)
    args = parser.parse_args()

    meta = build_database(
        history_dir=args.history_dir,
        saved_csv=args.saved_csv,
        output_db=args.output_db,
    )
    print(
        f"Built {args.output_db}: {meta['canonical_tracks_count']} canonical tracks "
        f"from {meta['music_events_ingested']} music plays "
        f"({meta['dataset_min_ts'][:10]} to {meta['dataset_max_ts'][:10]})."
    )


if __name__ == "__main__":
    main()
