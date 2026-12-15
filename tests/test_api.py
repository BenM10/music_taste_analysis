"""API integration and privacy contract tests using FastAPI TestClient."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from src.api.main import create_app
from src.pipeline.ingest import build_database
from tests.test_pipeline import _write_synthetic_dataset


def _make_client(tmp_path: Path) -> TestClient:
    history_dir, saved_csv, db_path = _write_synthetic_dataset(tmp_path)
    build_database(history_dir=history_dir, saved_csv=saved_csv, output_db=db_path)
    app = create_app(db_path=db_path, static_dir=None)
    return TestClient(app)


def test_health_and_summary_endpoints(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {
        "status": "ok",
        "database_ready": True,
        "canonical_tracks_count": 3,
    }

    summary = client.get("/api/summary")
    assert summary.status_code == 200
    data = summary.json()
    assert data["canonical_tracks_count"] == 3
    assert data["excluded_incognito"] == 1
    assert data["excluded_non_music"] == 1


def test_forgotten_and_track_detail_endpoints_and_privacy(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    resp = client.get("/api/forgotten?min_dormancy_days=180&min_plays=5")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["total_matches"] == 1
    item = payload["items"][0]
    assert item["track_name"] == "Copper Lantern"
    assert item["variant_count"] == 2
    assert item["spotify_url"].startswith("https://open.spotify.com/track/")

    # Privacy contract: ensure zero sensitive keys or synthetic IP appear in API JSON
    serialized = resp.text
    for forbidden in ("ip_addr", "offline_timestamp", "conn_country", "192.0.2."):
        assert forbidden not in serialized

    detail = client.get(f"/api/tracks/{item['track_key']}")
    assert detail.status_code == 200
    detail_json = detail.json()
    assert len(detail_json["merged_variants"]) == 2
    assert len(detail_json["monthly_history"]) >= 2

    missing = client.get("/api/tracks/trk_does_not_exist")
    assert missing.status_code == 404


def test_invalid_query_parameters_return_422(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    bad_range = client.get("/api/forgotten?min_dormancy_days=365&max_dormancy_days=100")
    assert bad_range.status_code == 422

    bad_arch = client.get("/api/forgotten?archetype=not_a_real_archetype")
    assert bad_arch.status_code == 422
