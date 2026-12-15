"""Unit tests for Forgotten Favourites scoring, filtering, and archetypes."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from src.analytics.forgotten import (
    ForgottenFilter,
    classify_archetype,
    compute_forgotten_score,
    query_forgotten_favourites,
)
from tests.test_pipeline import _write_synthetic_dataset
from src.pipeline.ingest import build_database


def test_score_rewards_completion_and_dormancy() -> None:
    clean_fav = compute_forgotten_score(
        qualified_plays=40,
        total_ms_played=40 * 200_000,
        peak_90d_plays=20,
        completion_rate=0.95,
        is_saved=True,
        dormancy_days=900,
    )
    skip_heavy = compute_forgotten_score(
        qualified_plays=40,
        total_ms_played=40 * 200_000,
        peak_90d_plays=20,
        completion_rate=0.20,
        is_saved=True,
        dormancy_days=900,
    )
    assert clean_fav["score"] > skip_heavy["score"]
    assert 0 <= clean_fav["score"] <= 100


def test_archetype_classification() -> None:
    assert (
        classify_archetype(
            qualified_plays=25,
            peak_90d_plays=14,
            is_saved=True,
            dormancy_days=600,
            active_years=2,
        )
        == "former_obsession"
    )
    assert (
        classify_archetype(
            qualified_plays=8,
            peak_90d_plays=2,
            is_saved=True,
            dormancy_days=500,
            active_years=2,
        )
        == "saved_neglected"
    )
    assert (
        classify_archetype(
            qualified_plays=8,
            peak_90d_plays=2,
            is_saved=False,
            dormancy_days=500,
            active_years=4,
        )
        == "slow_fade"
    )


def test_query_filters_out_recent_and_low_play_tracks(tmp_path: Path) -> None:
    history_dir, saved_csv, db_path = _write_synthetic_dataset(tmp_path)
    build_database(history_dir=history_dir, saved_csv=saved_csv, output_db=db_path)

    conn = sqlite3.connect(db_path)
    try:
        res = query_forgotten_favourites(
            conn,
            ForgottenFilter(min_dormancy_days=180, min_plays=5),
        )
        assert res["total_matches"] == 1
        assert res["items"][0]["track_name"] == "Copper Lantern"
        assert res["items"][0]["peak_year"] == 2019

        # Peak year filter excluding 2019 returns 0 items while era_cadence still shows 2019=1
        res_2020 = query_forgotten_favourites(
            conn,
            ForgottenFilter(min_dormancy_days=180, min_plays=5, peak_year=2020),
        )
        assert res_2020["total_matches"] == 0
        era_2019 = next(e for e in res_2020["era_cadence"] if e["year"] == 2019)
        assert era_2019["count"] == 1
    finally:
        conn.close()
