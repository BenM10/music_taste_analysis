"""API route handlers for Milestone 1: Forgotten Favourites."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request

from src.analytics.forgotten import (
    ARCHETYPE_LABELS,
    ForgottenFilter,
    get_ingestion_summary,
    query_forgotten_favourites,
)
from src.analytics.track_detail import get_track_detail
from src.api.db import open_readonly_connection, resolve_db_path
from src.api.schemas import (
    DatasetSummaryResponse,
    ForgottenListResponse,
    HealthResponse,
    TrackDetailResponse,
)

router = APIRouter(prefix="/api", tags=["forgotten-favourites"])


def _get_db_path(request: Request) -> Path:
    explicit = getattr(request.app.state, "db_path", None)
    return resolve_db_path(explicit)


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    db_path = _get_db_path(request)
    if not db_path.exists():
        return HealthResponse(status="ok", database_ready=False, canonical_tracks_count=0)
    conn = open_readonly_connection(db_path)
    try:
        count = conn.execute("SELECT COUNT(*) FROM tracks").fetchone()[0]
        return HealthResponse(
            status="ok",
            database_ready=True,
            canonical_tracks_count=int(count),
        )
    finally:
        conn.close()


@router.get("/summary", response_model=DatasetSummaryResponse)
def summary(request: Request) -> DatasetSummaryResponse:
    db_path = _get_db_path(request)
    try:
        conn = open_readonly_connection(db_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    try:
        data = get_ingestion_summary(conn)
        return DatasetSummaryResponse(**data)
    finally:
        conn.close()


@router.get("/forgotten", response_model=ForgottenListResponse)
def list_forgotten(
    request: Request,
    min_dormancy_days: int = Query(180, ge=30, le=3650),
    max_dormancy_days: int | None = Query(None, ge=30, le=5000),
    min_plays: int = Query(5, ge=1, le=500),
    saved_only: bool = Query(False),
    peak_year: int | None = Query(None, ge=2006, le=2100),
    archetype: str | None = Query(None),
    search: str | None = Query(None, max_length=120),
    sort_by: Literal["score", "plays", "dormancy", "peak_90d", "minutes"] = Query("score"),
    limit: int = Query(60, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> ForgottenListResponse:
    if max_dormancy_days is not None and max_dormancy_days < min_dormancy_days:
        raise HTTPException(
            status_code=422,
            detail="max_dormancy_days must be greater than or equal to min_dormancy_days",
        )
    if archetype is not None and archetype not in ARCHETYPE_LABELS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid archetype. Expected one of: {', '.join(ARCHETYPE_LABELS)}",
        )

    db_path = _get_db_path(request)
    try:
        conn = open_readonly_connection(db_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    try:
        filters = ForgottenFilter(
            min_dormancy_days=min_dormancy_days,
            max_dormancy_days=max_dormancy_days,
            min_plays=min_plays,
            saved_only=saved_only,
            peak_year=peak_year,
            archetype=archetype,
            search=search,
            sort_by=sort_by,
            limit=limit,
            offset=offset,
        )
        result = query_forgotten_favourites(conn, filters)
        return ForgottenListResponse(**result)
    finally:
        conn.close()


@router.get("/tracks/{track_key}", response_model=TrackDetailResponse)
def track_detail(
    request: Request,
    track_key: str,
    min_dormancy_days: int = Query(180, ge=30, le=3650),
) -> TrackDetailResponse:
    db_path = _get_db_path(request)
    try:
        conn = open_readonly_connection(db_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    try:
        detail = get_track_detail(conn, track_key, min_dormancy_days=min_dormancy_days)
        if detail is None:
            raise HTTPException(status_code=404, detail="Track not found")
        return TrackDetailResponse(**detail)
    finally:
        conn.close()
