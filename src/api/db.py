"""SQLite database connection helpers for the FastAPI application."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from src.pipeline.ingest import DEFAULT_DB_PATH


def resolve_db_path(explicit_path: Path | None = None) -> Path:
    if explicit_path is not None:
        return Path(explicit_path)
    env_path = os.getenv("MUSIC_INTELLIGENCE_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def open_readonly_connection(db_path: Path) -> sqlite3.Connection:
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found at {db_path}. Run `python -m src.pipeline.ingest` first."
        )
    # Open in read-only mode so the web layer cannot mutate processed data.
    conn = sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True)
    return conn
