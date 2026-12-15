# Gemini Project Instructions — Music Intelligence Application

This project is transitioning from an exploratory Spotify data analysis repository into a polished, local-first interactive **Music Intelligence** web application.

Our first product milestone is **Forgotten Favourites**: identifying and rediscovering songs previously played heavily but left unheard for months or years.

## Project goals

- Maintain a clean, privacy-preserving local analytical dataset from Spotify exports (`data/Spotify Extended Streaming History/` and `data/saved_tracks.csv`)
- Build an interactive, distinctive music-oriented local web application (`Sonic Archive`)
- Deliver Milestone 1 (**Forgotten Favourites**) cleanly while keeping the architecture modular for future milestones (taste evolution, sonic clustering, recommendations, optional opt-in playlist export)

## Project style & expectations

- Prioritise clear, readable, well-structured code over clever or overly abstract solutions
- Break large tasks into small, testable steps and verify changes with automated tests and browser checks
- Keep data collection, ingestion/cleaning, analytics scoring, web API, and UI cleanly separated
- Avoid unnecessary external dependencies or network calls

## Folder structure conventions

- `data/` → raw and processed datasets (SQLite DB in `data/processed/`), **never committed to Git**
- `notebooks/` → exploratory data analysis and visualisations (preserved)
- `src/data_collection.py` → Spotify API saved-track collection script (preserved)
- `src/pipeline/` → privacy-first data ingestion, field allowlisting, and conservative track normalization
- `src/analytics/` → domain scoring, filtering, and per-track cadence analytics
- `src/api/` → read-only FastAPI backend (`127.0.0.1`) serving API routes and built static UI
- `frontend/` → React + TypeScript + Vite + Tailwind CSS interactive web interface
- `tests/` → automated unit, integration, privacy, and browser tests using synthetic fixtures
- `README.md` → human-readable project overview, architecture notes, and run instructions

## Privacy & security rules

- Ingestion must enforce an **explicit allowlist** of analytical fields; never store `ip_addr`, `conn_country`, `offline_timestamp`, or incognito streams in processed databases
- Never commit or expose raw listening history, `.env`, `.spotipyoauthcache`, or personal identifiers in Git, logs, or tests
- Bind local web servers exclusively to `127.0.0.1` / `localhost`
- Keep Milestone 1 web operation strictly offline (no external CDN, font, telemetry, or automatic Spotify API calls)

## Setup, build, and test commands

1. **Python environment & dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Build local analytical SQLite database:**
   ```bash
   python -m src.pipeline.ingest
   ```

3. **Build frontend & run local web app (`http://127.0.0.1:8000`):**
   ```bash
   npm --prefix frontend install
   npm --prefix frontend run build
   python -m src.api.main
   ```

4. **Run automated tests:**
   ```bash
   pytest -v
   npm --prefix frontend test
   ```
