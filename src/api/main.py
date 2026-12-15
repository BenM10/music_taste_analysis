"""Local FastAPI server for the Music Intelligence web application."""

from __future__ import annotations

import argparse
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.api.routes_forgotten import router as forgotten_router

DEFAULT_STATIC_DIR = Path("frontend/dist")

LOCALHOST_ORIGINS = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
]


def create_app(
    db_path: Path | None = None,
    static_dir: Path | None = DEFAULT_STATIC_DIR,
) -> FastAPI:
    app = FastAPI(
        title="Music Intelligence — Forgotten Favourites",
        version="0.1.0",
        description="Local-only personal music taste intelligence API.",
    )
    app.state.db_path = db_path

    app.add_middleware(
        CORSMiddleware,
        allow_origins=LOCALHOST_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    app.include_router(forgotten_router)

    if static_dir and static_dir.exists() and (static_dir / "index.html").exists():
        assets_dir = static_dir / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        index_file = static_dir / "index.html"

        @app.get("/", include_in_schema=False)
        def serve_root() -> FileResponse:
            return FileResponse(index_file)

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str) -> FileResponse:
            # Never swallow API routes.
            candidate = (static_dir / full_path).resolve()
            if (
                full_path
                and not full_path.startswith("api/")
                and candidate.is_file()
                and static_dir.resolve() in candidate.parents
            ):
                return FileResponse(candidate)
            return FileResponse(index_file)

    return app


app = create_app()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local Music Intelligence server.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default 8000).")
    parser.add_argument("--db", type=Path, default=None, help="Optional SQLite DB path.")
    args = parser.parse_args()

    if args.host not in {"127.0.0.1", "localhost"}:
        raise ValueError("For privacy, this local application must bind only to 127.0.0.1 or localhost.")

    configured_app = create_app(db_path=args.db)
    uvicorn.run(configured_app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
