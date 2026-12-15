"""End-to-end browser verification tests using Playwright + local Chrome."""

from __future__ import annotations

import csv
import json
import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from src.api.main import create_app
from src.pipeline.ingest import build_database

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _seed_e2e_database(tmp_path: Path) -> Path:
    hist = tmp_path / "history"
    hist.mkdir(parents=True, exist_ok=True)
    saved = tmp_path / "saved_tracks.csv"
    db = tmp_path / "e2e_test.db"

    tracks = [
        ("Glass Skyline", "Velvet Static", "Night Signals", 4, 22, 2018, True, True),
        ("Amber Tape Loop", "Tape & Wire", "Analog Rooms", 9, 34, 2019, True, False),
        ("Copper Rain", "The Harbor Trio", "Saltwater Echoes", 6, 18, 2020, False, False),
        ("Midnight Transistor", "Nocturne Circuit", "FM Static", 11, 27, 2021, True, True),
        ("Sunlit Concrete", "Mono Drift", "Parkway", 3, 15, 2022, False, False),
        ("Silver Needle", "Kestrel", "Open Reel", 8, 29, 2017, True, False),
        ("Active Rotation Track", "Current Wave", "Now Playing", 10, 14, 2026, True, False),
    ]

    events = []
    saved_rows = []
    for idx, (title, artist, album, month, count, yr, is_saved, has_remaster) in enumerate(
        tracks, start=1
    ):
        uri = f"spotify:track:{idx:022d}"
        tid = f"{idx:022d}"
        if is_saved:
            saved_rows.append(
                [tid, title, artist, album, f"{yr}-01-01", "", "215000", "False", f"{yr}-02-01T10:00:00Z"]
            )
        for p in range(count):
            day = 1 + (p % 25)
            is_remaster = has_remaster and p % 3 == 0
            events.append(
                {
                    "ts": f"{yr}-{month:02d}-{day:02d}T19:00:00Z",
                    "ms_played": 210_000,
                    "master_metadata_track_name": (
                        f"{title} - 2020 Remaster" if is_remaster else title
                    ),
                    "master_metadata_album_artist_name": artist,
                    "master_metadata_album_album_name": (
                        f"{album} (Deluxe Edition)" if is_remaster else album
                    ),
                    "spotify_track_uri": f"spotify:track:9{idx:021d}" if is_remaster else uri,
                    "reason_end": "trackdone",
                    "skipped": False,
                    "incognito_mode": False,
                    "platform": "OS X 14.5" if p % 2 == 0 else "iOS 17.4",
                }
            )

    with (hist / "Streaming_History_Audio_2017_2026.json").open("w", encoding="utf-8") as f:
        json.dump(events, f)

    with saved.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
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
        w.writerows(saved_rows)

    build_database(hist, saved, db)
    return db


def test_forgotten_favourites_browser_journeys(tmp_path: Path) -> None:
    playwright = pytest.importorskip("playwright.sync_api")

    static_dir = Path("frontend/dist")
    if not (static_dir / "index.html").exists():
        pytest.skip("frontend/dist not built; run `npm --prefix frontend run build` first.")

    db_path = _seed_e2e_database(tmp_path)
    port = _find_free_port()
    app = create_app(db_path=db_path, static_dir=static_dir)

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{port}"
    # Wait for server readiness
    for _ in range(40):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                break
        except OSError:
            time.sleep(0.1)

    screenshot_dir = os.getenv("SONIC_SCREENSHOT_DIR")
    if screenshot_dir:
        Path(screenshot_dir).mkdir(parents=True, exist_ok=True)

    try:
        with playwright.sync_playwright() as p:
            launch_kwargs = {"headless": True}
            if Path(CHROME_PATH).exists():
                launch_kwargs["executable_path"] = CHROME_PATH
            browser = p.chromium.launch(**launch_kwargs)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            console_errors: list[str] = []
            page_errors: list[str] = []
            external_requests: list[str] = []
            failed_requests: list[str] = []

            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "request",
                lambda req: external_requests.append(req.url)
                if not req.url.startswith(base_url) and not req.url.startswith("blob:")
                else None,
            )
            page.on("requestfailed", lambda req: failed_requests.append(req.url))

            # 1. Initial Load
            page.goto(base_url, wait_until="networkidle")
            page.get_by_text("Glass Skyline").wait_for(state="visible", timeout=5000)

            assert page.get_by_text("Sonic Archive").is_visible()
            assert page.get_by_text("LOCAL-ONLY").is_visible()
            assert page.get_by_text("Showing 6 of 6 forgotten favourites").is_visible()
            assert page.get_by_text("Active Rotation Track").count() == 0

            if screenshot_dir:
                page.screenshot(path=str(Path(screenshot_dir) / "01_desktop_overview.png"))

            # 2. Era Cadence Year Filter
            page.get_by_role("button", name="2019", exact=False).click()
            page.get_by_text("Filtered: 2019").wait_for(state="visible")
            page.get_by_text("Showing 1 of 1 forgotten favourites").wait_for(state="visible")
            assert page.get_by_text("Amber Tape Loop").is_visible()
            page.get_by_role("button", name="Filtered: 2019").click()
            page.get_by_text("Showing 6 of 6 forgotten favourites").wait_for(state="visible")

            # 3. Saved Library Only toggle & Search
            page.get_by_role("switch", name="Saved Library Only").click()
            page.get_by_text("Showing 4 of 4 forgotten favourites").wait_for(state="visible")
            page.get_by_role("switch", name="Saved Library Only").click()
            page.get_by_text("Showing 6 of 6 forgotten favourites").wait_for(state="visible")

            search_box = page.get_by_label("Filter track, artist, or album")
            search_box.fill("Glass")
            page.get_by_text("Showing 1 of 1 forgotten favourites").wait_for(state="visible")
            assert page.get_by_text("Glass Skyline").is_visible()
            search_box.fill("")
            page.get_by_text("Showing 6 of 6 forgotten favourites").wait_for(state="visible")

            # 4. Track Deep-Dive Drawer
            glass_card = page.locator("article", has_text="Glass Skyline")
            glass_card.get_by_role("button", name="Inspect", exact=True).click()
            dialog = page.get_by_role("dialog", name="Track listening history")
            dialog.wait_for(state="visible")
            dialog.get_by_text("Monthly Listening Cadence").wait_for(state="visible")
            assert dialog.get_by_text("Canonical Release Matching (2)").is_visible()
            spotify_link = dialog.get_by_role("link", name="Open in Spotify")
            assert "https://open.spotify.com/track/" in (
                spotify_link.get_attribute("href") or ""
            )

            if screenshot_dir:
                page.screenshot(path=str(Path(screenshot_dir) / "02_track_inspector.png"))

            page.keyboard.press("Escape")
            dialog.wait_for(state="hidden")

            # 5. Rediscovery Crate workflow
            page.get_by_role("button", name="Add Glass Skyline to Rediscovery Crate").click()
            page.get_by_role("button", name="Add Amber Tape Loop to Rediscovery Crate").click()
            crate_btn = page.get_by_role("button", name="Crate 2")
            crate_btn.wait_for(state="visible")
            crate_btn.click()

            crate_dialog = page.get_by_role("dialog", name="Rediscovery Crate")
            crate_dialog.wait_for(state="visible")
            assert crate_dialog.get_by_role("button", name="CSV").is_enabled()
            assert crate_dialog.get_by_role("button", name="JSON").is_enabled()
            assert crate_dialog.get_by_role("button", name="M3U").is_enabled()

            if screenshot_dir:
                page.screenshot(path=str(Path(screenshot_dir) / "03_rediscovery_crate.png"))

            crate_dialog.get_by_role("button", name="Close Rediscovery Crate").click()
            crate_dialog.wait_for(state="hidden")

            # 6. Mobile responsive check (390x844)
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(150)
            overflow = page.evaluate(
                "document.documentElement.scrollWidth > window.innerWidth"
            )
            assert overflow is False, "Horizontal overflow detected on mobile viewport"

            if screenshot_dir:
                page.screenshot(path=str(Path(screenshot_dir) / "04_mobile_view.png"))

            assert console_errors == [], f"Console errors: {console_errors}"
            assert page_errors == [], f"Page errors: {page_errors}"
            assert external_requests == [], f"External requests detected: {external_requests}"
            assert failed_requests == [], f"Failed requests detected: {failed_requests}"

            browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=3)
