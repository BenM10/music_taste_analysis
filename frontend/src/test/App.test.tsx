import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

const MOCK_SUMMARY = {
  dataset_min_ts: "2018-01-01T00:00:00Z",
  dataset_max_ts: "2026-10-01T00:00:00Z",
  reference_date: "2026-10-01T00:00:00Z",
  min_year: 2018,
  max_year: 2026,
  music_events_ingested: 1200,
  excluded_non_music: 10,
  excluded_incognito: 2,
  unique_raw_uris: 120,
  canonical_tracks_count: 100,
  total_qualified_plays: 1100,
  total_hours_played: 64.5,
  saved_tracks_count: 40,
  saved_tracks_matched: 35,
  unique_artists: 30,
  yearly_plays: [{ year: 2019, plays: 400 }],
};

const MOCK_FORGOTTEN = {
  reference_date: "2026-10-01T00:00:00Z",
  min_year: 2018,
  max_year: 2026,
  total_matches: 1,
  era_cadence: [
    { year: 2018, count: 0 },
    { year: 2019, count: 1 },
    { year: 2020, count: 0 },
    { year: 2021, count: 0 },
    { year: 2022, count: 0 },
    { year: 2023, count: 0 },
    { year: 2024, count: 0 },
    { year: 2025, count: 0 },
    { year: 2026, count: 0 },
  ],
  archetype_counts: {
    former_obsession: 1,
    saved_neglected: 0,
    slow_fade: 0,
    deep_cut: 0,
  },
  items: [
    {
      track_key: "trk_synth_001",
      track_name: "Synthetic Horizon",
      artist_name: "The Fixture Band",
      album_name: "Test Tape",
      primary_track_uri: "spotify:track:1111111111111111111111",
      primary_track_id: "1111111111111111111111",
      spotify_url: "https://open.spotify.com/track/1111111111111111111111",
      variant_count: 2,
      match_type: "canonical_merged",
      is_saved: true,
      added_at: "2019-03-01T12:00:00Z",
      release_year: 2019,
      duration_ms: 215000,
      explicit: false,
      total_events: 40,
      qualified_plays: 38,
      skip_count: 2,
      total_ms_played: 8170000,
      total_minutes_played: 136.2,
      completion_rate: 0.95,
      first_played_at: "2019-02-01T10:00:00Z",
      last_played_at: "2021-05-01T10:00:00Z",
      dormancy_days: 1979,
      dormancy_label: "5y 5mo ago",
      peak_year: 2019,
      peak_month: "2019-04",
      peak_90d_plays: 22,
      active_years: 3,
      sparkline_years: [0, 28, 8, 2, 0, 0, 0, 0, 0],
      archetype: "former_obsession",
      archetype_label: "Former Obsession",
      score: 91.4,
      affinity_score: 49.4,
      dormancy_score: 42.0,
      reason_summary:
        "38 plays (2h 16m) · Peaked 2019 · Last heard 5y 5mo ago · 95% completion",
    },
  ],
};

describe("Sonic Archive Forgotten Favourites UI", () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    localStorage.clear();
    fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/api/summary")) {
        return new Response(JSON.stringify(MOCK_SUMMARY), { status: 200 });
      }
      if (url.includes("/api/forgotten")) {
        return new Response(JSON.stringify(MOCK_FORGOTTEN), { status: 200 });
      }
      if (url.includes("/api/tracks/")) {
        return new Response(
          JSON.stringify({
            ...MOCK_FORGOTTEN.items[0],
            canonical_title: "Synthetic Horizon",
            canonical_artist: "The Fixture Band",
            release_date: "2019-01-15",
            duration_label: "2h 16m",
            merged_variants: [
              {
                uri: "spotify:track:1111111111111111111111",
                track_id: "1111111111111111111111",
                track_name: "Synthetic Horizon",
                album_name: "Test Tape",
                events: 30,
                qualified_plays: 28,
                is_saved: true,
              },
            ],
            platforms: { macOS: 25, iOS: 13 },
            monthly_history: [
              {
                year_month: "2019-04",
                qualified_plays: 14,
                total_events: 15,
                skip_count: 1,
                total_ms_played: 3010000,
              },
            ],
            artist_siblings: [],
          }),
          { status: 200 }
        );
      }
      return new Response("Not found", { status: 404 });
    });
    vi.stubGlobal("fetch", fetchMock);
  });

  it("renders summary, forgotten track card, and supports crate & inspector interactions", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Synthetic Horizon")).toBeInTheDocument();
    });

    expect(screen.getByText("The Fixture Band")).toBeInTheDocument();
    expect(screen.getByText("2 releases")).toBeInTheDocument();
    expect(screen.getByText("91.4")).toBeInTheDocument();

    // User-initiated Open in Spotify link uses track URI
    const spotifyLink = screen.getByRole("link", {
      name: /Open Synthetic Horizon in Spotify/i,
    });
    expect(spotifyLink).toHaveAttribute(
      "href",
      "https://open.spotify.com/track/1111111111111111111111"
    );

    // Add to crate and open Crate Drawer
    fireEvent.click(
      screen.getByRole("button", {
        name: /Add Synthetic Horizon to Rediscovery Crate/i,
      })
    );
    expect(screen.getByText("In Crate")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Crate\s*1/i }));
    expect(screen.getByRole("dialog", { name: "Rediscovery Crate" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Close Rediscovery Crate" }));

    // Open inspector drawer
    fireEvent.click(screen.getByRole("button", { name: "Inspect" }));
    await waitFor(() => {
      expect(screen.getByText(/Canonical Release Matching/i)).toBeInTheDocument();
    });
    expect(screen.getByText("macOS")).toBeInTheDocument();
  });

  it("updates API query parameters when era year and presets are clicked", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Synthetic Horizon")).toBeInTheDocument();
    });

    const yearBtn = screen.getByRole("button", { name: /2019/ });
    fireEvent.click(yearBtn);

    await waitFor(() => {
      const urls = fetchMock.mock.calls.map((c) => String(c[0]));
      expect(urls.some((u) => u.includes("peak_year=2019"))).toBe(true);
    });

    fireEvent.click(screen.getByRole("button", { name: "2+ Year Deep Vault" }));
    await waitFor(() => {
      const urls = fetchMock.mock.calls.map((c) => String(c[0]));
      expect(urls.some((u) => u.includes("min_dormancy_days=730"))).toBe(true);
    });
  });
});
