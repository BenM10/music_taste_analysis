# 🎧 Sonic Archive — Music Intelligence Web App

A local-first, privacy-preserving music intelligence application built on personal Spotify listening history and library metadata.

Initially started as an exploratory data science project, the repository now powers **Sonic Archive**—a dark-mode archival listening room UI backed by a Python analytical pipeline and FastAPI service.

---

## 🎯 Current Milestone: Forgotten Favourites (M1)

**Forgotten Favourites** surfaces songs you used to play heavily—measured by qualified listens, completion rate, and 90-day obsession bursts—that have gone unheard for months or years.

### Key Capabilities
- **Explainable Rediscovery Scoring (`0–100`)**: Balances historical affinity (qualified play count, listening minutes, 90-day peak intensity, saved status, and completion rate) against a smooth dormancy curve.
- **Conservative Canonical Song Matching**: Merges equivalent album, single, and remastered releases (e.g., `- 2011 Remaster`, `[Deluxe Edition]`) so recent plays of a reissue don't create false positives, while preserving meaningful distinctions for **Live**, **Remix**, **Acoustic**, **Demo**, and **Instrumental** versions. Merged URIs remain inspectable in the track drawer.
- **Interactive Discovery Console**: Filter by minimum dormancy gap, minimum qualified plays, saved-library status, discovery archetype (*Former Obsession*, *Saved & Neglected*, *Slow Fade*, *Vault Deep Cut*), search query, and peak listening year.
- **Track Deep-Dive Inspector**: View a track's full monthly listening cadence from first play through the dormant tail, platform breakdown, release-merge transparency, and other forgotten tracks by the same artist.
- **Rediscovery Crate & Local Export**: Curate tracks into a session crate (`localStorage`) and export locally to **CSV**, **JSON**, or **M3U**, or jump straight to a track via user-initiated **Open in Spotify** links.

---

## 🧱 Architecture & Project Structure

```text
music_taste/
├── data/
│   ├── saved_tracks.csv                     # Saved library snapshot (gitignored)
│   ├── Spotify Extended Streaming History/  # Raw Spotify JSON exports (gitignored)
│   └── processed/                           # Local SQLite store music_intelligence.db (gitignored)
├── notebooks/
│   └── exploration.ipynb                    # Initial exploratory analysis (preserved)
├── src/
│   ├── data_collection.py                   # Spotify OAuth saved-tracks collector (preserved)
│   ├── pipeline/
│   │   ├── normalize.py                     # Conservative song matching & play-quality rules
│   │   └── ingest.py                        # Explicit allowlist ETL -> SQLite
│   ├── analytics/
│   │   ├── forgotten.py                     # Scoring, archetypes, filtering, era cadence
│   │   └── track_detail.py                  # Monthly cadence & artist siblings
│   └── api/
│       ├── db.py                            # Read-only SQLite access
│       ├── schemas.py                       # Pydantic contracts
│       ├── routes_forgotten.py              # REST endpoints (/api/health, /summary, /forgotten, /tracks/{key})
│       └── main.py                          # Local FastAPI server & static SPA serving
├── frontend/                                # React + TypeScript + Vite + Tailwind + local fonts
├── tests/                                   # Pytest unit, API, and privacy tests (synthetic data)
├── gemini.md                                # AI engineering instructions & conventions
└── requirements.txt                         # Python dependencies
```

---

## 🔒 Privacy, Assumptions & Limitations

### Privacy Guarantees
- **100% Local Execution**: The FastAPI backend binds strictly to `127.0.0.1`. No listening history is transmitted externally.
- **Explicit Field Allowlist**: During ingestion, `src/pipeline/ingest.py` reads only analytical music fields (`ts`, `ms_played`, track/artist/album names, `spotify_track_uri`, `reason_end`, `skipped`, `incognito_mode`, broad OS `platform`). Sensitive identifiers (`ip_addr`, `conn_country`, `offline_timestamp`), podcasts, audiobooks, and `incognito_mode` sessions are excluded.
- **Offline UI**: Milestone 1 bundles fonts locally (`@fontsource`) and renders deterministic SVG vinyl-sleeve artwork—making zero third-party CDN, font, telemetry, or Spotify API requests at runtime.

### Assumptions & Known Limitations
- **Qualified Listen Definition**: Streams with `ms_played >= 30,000` ms (or `>= 50%` of known duration for tracks under 60s) count as qualified plays; shorter skips do not reset a track's dormancy date.
- **Reference Date**: Dormancy is calculated relative to the latest timestamp in the ingested dataset (`reference_date`) rather than wall-clock time, keeping historical exports consistent until new exports are ingested.
- **Spotify Audio Features / Popularity**: As noted in `notebooks/exploration.ipynb`, Spotify API changes restrict `popularity` and audio-feature endpoints; Milestone 1 relies purely on behavioral listening history and library metadata.
- **Crate Persistence**: The Rediscovery Crate is stored in browser `localStorage` and exported locally; direct Spotify playlist creation is deferred to a future opt-in milestone.

---

## ⚙️ Setup, Ingestion & Running Locally

### 1. Python Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Ingest Local Spotify Data
Place your `Spotify Extended Streaming History` JSON folder and `saved_tracks.csv` under `data/` (gitignored), then build the local SQLite database:
```bash
python -m src.pipeline.ingest
```

*(Optional: to refresh `data/saved_tracks.csv` via the Spotify Web API, configure `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET` in `.env` and run `python src/data_collection.py`.)*

### 3. Build & Launch the Web App
```bash
npm --prefix frontend install
npm --prefix frontend run build
python -m src.api.main
```
Open **http://127.0.0.1:8000** in your browser.

For frontend hot-reload during development, run the backend in one terminal (`python -m src.api.main`) and Vite in another (`npm --prefix frontend run dev`, then open **http://127.0.0.1:5173**).

---

## 🧪 Running Tests

- **Backend, pipeline, scoring & privacy tests (synthetic fixtures):**
  ```bash
  pytest -v
  ```
- **Frontend component & interaction tests:**
  ```bash
  npm --prefix frontend test
  ```

---

## 🗺️ Roadmap (Future Milestones)
- **M2 — Taste Evolution**: Interactive multi-year listening shifts, artist discovery timelines, and seasonal patterns.
- **M3 — Sonic Clustering & Micro-Genres**: Track embeddings and listening co-occurrence graphs.
- **M4 — Opt-In Spotify Integration**: Optional local OAuth playlist creation from Rediscovery Crates.
