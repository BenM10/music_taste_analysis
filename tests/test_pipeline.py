"""Tests for privacy-first ingestion pipeline using synthetic fixtures."""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

from src.pipeline.ingest import build_database


def _write_synthetic_dataset(tmp_path: Path) -> tuple[Path, Path, Path]:
    history_dir = tmp_path / "history"
    history_dir.mkdir()
    saved_csv = tmp_path / "saved_tracks.csv"
    db_path = tmp_path / "processed" / "test.db"

    events = [
        # Track A (Album URI) - heavy 2019 plays
        *[
            {
                "ts": f"2019-05-{10 + i:02d}T18:00:00Z",
                "ms_played": 210_000,
                "master_metadata_track_name": "Copper Lantern",
                "master_metadata_album_artist_name": "Glass Harbor",
                "master_metadata_album_album_name": "Harbor Lights",
                "spotify_track_uri": "spotify:track:1000000000000000000001",
                "reason_end": "trackdone",
                "skipped": False,
                "incognito_mode": False,
                "platform": "OS X 13.0",
                "ip_addr": "192.0.2.50",
                "conn_country": "GB",
                "offline_timestamp": 1557511200,
            }
            for i in range(6)
        ],
        # Track A (2019 Remaster URI) - merged into Track A; 2 more plays in 2020
        *[
            {
                "ts": f"2020-02-{10 + i:02d}T18:00:00Z",
                "ms_played": 215_000,
                "master_metadata_track_name": "Copper Lantern - 2019 Remaster",
                "master_metadata_album_artist_name": "Glass Harbor",
                "master_metadata_album_album_name": "Harbor Lights (Deluxe Edition)",
                "spotify_track_uri": "spotify:track:1000000000000000000002",
                "reason_end": "trackdone",
                "skipped": False,
                "incognito_mode": False,
                "platform": "iOS 15.1",
                "ip_addr": "192.0.2.51",
            }
            for i in range(2)
        ],
        # Accidental 1.5s skip of Track A in 2026 must NOT erase dormancy
        {
            "ts": "2026-09-15T12:00:00Z",
            "ms_played": 1_500,
            "master_metadata_track_name": "Copper Lantern",
            "master_metadata_album_artist_name": "Glass Harbor",
            "master_metadata_album_album_name": "Harbor Lights",
            "spotify_track_uri": "spotify:track:1000000000000000000001",
            "reason_end": "fwdbtn",
            "skipped": True,
            "incognito_mode": False,
            "platform": "iOS 19.0",
            "ip_addr": "192.0.2.52",
        },
        # Live version of Track A MUST remain separate
        {
            "ts": "2021-07-01T20:00:00Z",
            "ms_played": 260_000,
            "master_metadata_track_name": "Copper Lantern - Live",
            "master_metadata_album_artist_name": "Glass Harbor",
            "master_metadata_album_album_name": "Live Sessions",
            "spotify_track_uri": "spotify:track:1000000000000000000003",
            "reason_end": "trackdone",
            "skipped": False,
            "incognito_mode": False,
            "platform": "OS X 13.0",
        },
        # Recent track in 2026 (should serve as reference_date anchor)
        {
            "ts": "2026-10-01T10:00:00Z",
            "ms_played": 195_000,
            "master_metadata_track_name": "Fresh Current",
            "master_metadata_album_artist_name": "North Pier",
            "master_metadata_album_album_name": "Tide Tables",
            "spotify_track_uri": "spotify:track:2000000000000000000001",
            "reason_end": "trackdone",
            "skipped": False,
            "incognito_mode": False,
            "platform": "OS X 15.0",
        },
        # Podcast episode (must be excluded)
        {
            "ts": "2024-03-01T08:00:00Z",
            "ms_played": 1_200_000,
            "episode_name": "Episode 1",
            "episode_show_name": "Audio Show",
            "spotify_episode_uri": "spotify:episode:9999999999999999999999",
            "spotify_track_uri": None,
            "incognito_mode": False,
        },
        # Incognito play (must be excluded)
        {
            "ts": "2025-01-01T23:00:00Z",
            "ms_played": 180_000,
            "master_metadata_track_name": "Private Track",
            "master_metadata_album_artist_name": "Secret Artist",
            "master_metadata_album_album_name": "Hidden",
            "spotify_track_uri": "spotify:track:3000000000000000000001",
            "incognito_mode": True,
        },
    ]

    with (history_dir / "Streaming_History_Audio_2019_2026.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(events, f)

    with saved_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "track_id",
                "track_name",
                "artist_names",
                "album_name",
                "release_date",
                "popularity",
                "duration_ms",
                "explicit",
                "added_at",
            ]
        )
        writer.writerow(
            [
                "1000000000000000000001",
                "Copper Lantern",
                "Glass Harbor",
                "Harbor Lights",
                "2019-04-01",
                "",
                "212000",
                "False",
                "2019-05-11T09:00:00Z",
            ]
        )

    return history_dir, saved_csv, db_path


def test_ingest_strips_pii_excludes_non_music_and_merges_remasters(tmp_path: Path) -> None:
    history_dir, saved_csv, db_path = _write_synthetic_dataset(tmp_path)
    meta = build_database(history_dir=history_dir, saved_csv=saved_csv, output_db=db_path)

    assert meta["excluded_non_music"] == "1"
    assert meta["excluded_incognito"] == "1"
    assert meta["canonical_tracks_count"] == "3"  # Copper Lantern (merged), Live, Fresh Current

    conn = sqlite3.connect(db_path)
    try:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(tracks)").fetchall()}
        assert "ip_addr" not in cols
        assert "conn_country" not in cols
        assert "offline_timestamp" not in cols

        # Ensure private/incognito track is completely absent
        secret = conn.execute(
            "SELECT COUNT(*) FROM tracks WHERE track_name = 'Private Track'"
        ).fetchone()[0]
        assert secret == 0

        # Ensure merged Copper Lantern kept 8 qualified plays and 2020 last qualified date
        row = conn.execute(
            """
            SELECT qualified_plays, total_events, skip_count, variant_count,
                   match_type, is_saved, last_played_at
            FROM tracks
            WHERE track_name = 'Copper Lantern'
            """
        ).fetchone()
        assert row is not None
        assert row[0] == 8  # 6 + 2 qualified plays
        assert row[1] == 9  # includes 1 skip
        assert row[2] == 1
        assert row[3] == 2  # merged 2 URIs
        assert row[4] == "canonical_merged"
        assert row[5] == 1
        assert row[6].startswith("2020-02-")  # 2026 skip did not overwrite dormancy

        # Ensure no raw test IP strings exist anywhere in serialized JSON columns
        all_text = str(conn.execute("SELECT * FROM tracks").fetchall())
        assert "192.0.2." not in all_text
    finally:
        conn.close()
