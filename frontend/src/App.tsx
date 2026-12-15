import { useCallback, useEffect, useState } from "react";
import { Disc3, Lock, Radio, ShoppingBag } from "lucide-react";
import {
  fetchForgottenTracks,
  fetchSummary,
  fetchTrackDetail,
} from "./api/client";
import { CrateDrawer } from "./components/CrateDrawer";
import { EraCadenceStrip } from "./components/EraCadenceStrip";
import { FilterConsole } from "./components/FilterConsole";
import { TrackDetailDrawer } from "./components/TrackDetailDrawer";
import { TrackRow } from "./components/TrackRow";
import type {
  DatasetSummary,
  ForgottenListResponse,
  ForgottenQueryParams,
  ForgottenTrackItem,
  TrackDetailResponse,
} from "./types/music";

const CRATE_STORAGE_KEY = "sonic_archive_crate_v1";

const DEFAULT_PARAMS: ForgottenQueryParams = {
  min_dormancy_days: 180,
  min_plays: 5,
  saved_only: false,
  peak_year: null,
  archetype: null,
  search: "",
  sort_by: "score",
  limit: 40,
  offset: 0,
};

function loadInitialCrate(): ForgottenTrackItem[] {
  try {
    const raw = localStorage.getItem(CRATE_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function App() {
  const [summary, setSummary] = useState<DatasetSummary | null>(null);
  const [params, setParams] = useState<ForgottenQueryParams>(DEFAULT_PARAMS);
  const [results, setResults] = useState<ForgottenListResponse | null>(null);
  const [loadingList, setLoadingList] = useState<boolean>(true);
  const [listError, setListError] = useState<string | null>(null);

  const [selectedTrackKey, setSelectedTrackKey] = useState<string | null>(null);
  const [trackDetail, setTrackDetail] = useState<TrackDetailResponse | null>(null);
  const [loadingDetail, setLoadingDetail] = useState<boolean>(false);
  const [detailError, setDetailError] = useState<string | null>(null);

  const [crate, setCrate] = useState<ForgottenTrackItem[]>(loadInitialCrate);
  const [crateOpen, setCrateOpen] = useState<boolean>(false);

  useEffect(() => {
    try {
      localStorage.setItem(CRATE_STORAGE_KEY, JSON.stringify(crate));
    } catch {
      // Ignore storage quota issues
    }
  }, [crate]);

  useEffect(() => {
    const controller = new AbortController();
    fetchSummary(controller.signal)
      .then(setSummary)
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setListError(err instanceof Error ? err.message : "Failed to load summary");
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setLoadingList(true);
      setListError(null);
      fetchForgottenTracks(params, controller.signal)
        .then((res) => {
          setResults(res);
          setLoadingList(false);
        })
        .catch((err) => {
          if (err instanceof DOMException && err.name === "AbortError") return;
          setListError(
            err instanceof Error ? err.message : "Failed to load forgotten tracks"
          );
          setLoadingList(false);
        });
    }, 90);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [params]);

  useEffect(() => {
    if (!selectedTrackKey) {
      setTrackDetail(null);
      setDetailError(null);
      return;
    }
    const controller = new AbortController();
    setLoadingDetail(true);
    setDetailError(null);
    fetchTrackDetail(selectedTrackKey, params.min_dormancy_days, controller.signal)
      .then((res) => {
        setTrackDetail(res);
        setLoadingDetail(false);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setDetailError(
          err instanceof Error ? err.message : "Failed to load track history"
        );
        setLoadingDetail(false);
      });

    return () => controller.abort();
  }, [selectedTrackKey, params.min_dormancy_days]);

  const handleParamsChange = useCallback(
    (patch: Partial<ForgottenQueryParams>) => {
      setParams((prev) => ({ ...prev, ...patch }));
    },
    []
  );

  const handleApplyPreset = useCallback(
    (preset: Partial<ForgottenQueryParams>) => {
      setParams((prev) => ({
        ...prev,
        ...preset,
        search: "",
        offset: 0,
      }));
    },
    []
  );

  const handleToggleCrate = useCallback((track: ForgottenTrackItem) => {
    setCrate((prev) => {
      const exists = prev.some((item) => item.track_key === track.track_key);
      if (exists) {
        return prev.filter((item) => item.track_key !== track.track_key);
      }
      return [...prev, track];
    });
  }, []);

  const crateKeys = new Set(crate.map((i) => i.track_key));
  const minYear = results?.min_year ?? summary?.min_year ?? 2016;

  return (
    <div className="min-h-screen bg-[#0D0F12] text-[#ECEEF2]">
      {/* Studio Top Navigation */}
      <header className="sticky top-0 z-30 border-b border-[#20252E] bg-[#0D0F12]/92 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#E5A93C]/40 bg-[#E5A93C]/10 text-[#E5A93C]">
              <Disc3 className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-bold tracking-tight text-[#ECEEF2] sm:text-lg">
                  Sonic Archive
                </h1>
                <span className="rounded border border-[#E5A93C]/30 bg-[#E5A93C]/10 px-1.5 py-0.5 font-mono-tabular text-[10px] font-medium uppercase tracking-wider text-[#F5C76B]">
                  M1 · Forgotten Favourites
                </span>
              </div>
              {summary && (
                <p className="font-mono-tabular text-[11px] text-[#7D8593]">
                  {summary.min_year}–{summary.max_year} ·{" "}
                  {summary.canonical_tracks_count.toLocaleString()} tracks ·{" "}
                  {summary.total_hours_played.toLocaleString()} hrs listened
                </p>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <span
              title="All listening history stays local on 127.0.0.1 with zero external telemetry"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-full border border-[#252B35] bg-[#14171C] px-3 py-1 font-mono-tabular text-[11px] text-[#9BA3B0]"
            >
              <Lock className="h-3 w-3 text-[#3FB984]" />
              LOCAL-ONLY
            </span>

            <button
              type="button"
              onClick={() => setCrateOpen(true)}
              className="inline-flex items-center gap-2 rounded-lg border border-[#2D333E] bg-[#16191F] px-3.5 py-1.5 text-xs font-medium text-[#ECEEF2] transition hover:border-[#E5A93C]/60"
            >
              <ShoppingBag className="h-3.5 w-3.5 text-[#E5A93C]" />
              <span>Crate</span>
              <span className="rounded bg-[#E5A93C] px-1.5 py-0.2 font-mono-tabular text-[11px] font-semibold text-[#0D0F12]">
                {crate.length}
              </span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        {/* Intro Context Banner */}
        <div className="flex flex-col justify-between gap-3 rounded-xl border border-[#222730] bg-gradient-to-r from-[#14171C] to-[#171B22] p-4 sm:flex-row sm:items-center sm:px-5">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-[#E5A93C]">
              <Radio className="h-3.5 w-3.5" />
              Rediscovery Engine
            </div>
            <p className="text-sm text-[#CFD5DF]">
              Surfacing tracks you once played heavily—weighted by completion rate,
              90-day obsession peaks, and elapsed silence.
            </p>
          </div>
          {results?.reference_date && (
            <div className="shrink-0 text-left sm:text-right">
              <div className="text-[11px] uppercase tracking-wider text-[#68707D]">
                Snapshot Reference
              </div>
              <div className="font-mono-tabular text-xs font-medium text-[#9BA3B0]">
                {results.reference_date.slice(0, 10)}
              </div>
            </div>
          )}
        </div>

        {/* Interactive Era Cadence Filter */}
        <EraCadenceStrip
          eraCadence={results?.era_cadence ?? []}
          selectedYear={params.peak_year}
          onSelectYear={(yr) => handleParamsChange({ peak_year: yr, offset: 0 })}
          totalBeforeYearFilter={results?.total_matches ?? 0}
        />

        {/* Tuning Console */}
        <FilterConsole
          params={params}
          archetypeCounts={results?.archetype_counts ?? {}}
          onChange={handleParamsChange}
          onApplyPreset={handleApplyPreset}
        />

        {/* Results Status Bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 px-1">
          <div className="font-mono-tabular text-xs text-[#9BA3B0]">
            {loadingList ? (
              <span>Scanning archive...</span>
            ) : (
              <span>
                Showing{" "}
                <strong className="text-[#ECEEF2]">
                  {results?.items.length ?? 0}
                </strong>{" "}
                of{" "}
                <strong className="text-[#ECEEF2]">
                  {(results?.total_matches ?? 0).toLocaleString()}
                </strong>{" "}
                forgotten favourites
              </span>
            )}
          </div>

          {results && results.total_matches > params.limit && (
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={params.offset === 0}
                onClick={() =>
                  handleParamsChange({
                    offset: Math.max(0, params.offset - params.limit),
                  })
                }
                className="rounded-lg border border-[#272C35] bg-[#14171C] px-3 py-1 text-xs text-[#CFD5DF] transition hover:border-[#E5A93C]/50 disabled:opacity-40"
              >
                Previous
              </button>
              <span className="font-mono-tabular text-xs text-[#68707D]">
                Page {Math.floor(params.offset / params.limit) + 1} /{" "}
                {Math.ceil(results.total_matches / params.limit)}
              </span>
              <button
                type="button"
                disabled={params.offset + params.limit >= results.total_matches}
                onClick={() =>
                  handleParamsChange({ offset: params.offset + params.limit })
                }
                className="rounded-lg border border-[#272C35] bg-[#14171C] px-3 py-1 text-xs text-[#CFD5DF] transition hover:border-[#E5A93C]/50 disabled:opacity-40"
              >
                Next
              </button>
            </div>
          )}
        </div>

        {/* Error State */}
        {listError && (
          <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-200">
            {listError}
          </div>
        )}

        {/* Track Feed */}
        {!listError && results && results.items.length === 0 && !loadingList ? (
          <div className="rounded-xl border border-dashed border-[#272C35] bg-[#14171C] p-10 text-center space-y-2">
            <p className="text-sm font-medium text-[#CFD5DF]">
              No tracks match the current dormancy and play thresholds.
            </p>
            <p className="text-xs text-[#68707D]">
              Try lowering the minimum play count, shortening the dormancy gap, or
              clearing the peak year filter.
            </p>
          </div>
        ) : (
          <div className="space-y-2.5">
            {results?.items.map((track, idx) => (
              <TrackRow
                key={track.track_key}
                track={track}
                rank={params.offset + idx + 1}
                minYear={minYear}
                inCrate={crateKeys.has(track.track_key)}
                onInspect={(key) => setSelectedTrackKey(key)}
                onToggleCrate={handleToggleCrate}
              />
            ))}
          </div>
        )}
      </main>

      {/* Slide-Over Drawers */}
      <TrackDetailDrawer
        detail={trackDetail}
        loading={loadingDetail}
        error={detailError}
        referenceDate={results?.reference_date ?? summary?.reference_date ?? null}
        inCrate={selectedTrackKey ? crateKeys.has(selectedTrackKey) : false}
        onClose={() => setSelectedTrackKey(null)}
        onSelectTrack={(key) => setSelectedTrackKey(key)}
        onToggleCrate={handleToggleCrate}
      />

      <CrateDrawer
        open={crateOpen}
        items={crate}
        onClose={() => setCrateOpen(false)}
        onRemove={(key) =>
          setCrate((prev) => prev.filter((item) => item.track_key !== key))
        }
        onClear={() => setCrate([])}
        onInspect={(key) => setSelectedTrackKey(key)}
      />
    </div>
  );
}

export default App;
