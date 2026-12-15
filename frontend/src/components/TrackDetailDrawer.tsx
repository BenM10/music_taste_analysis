import React, { useEffect, useMemo } from "react";
import {
  Bookmark,
  Check,
  Disc3,
  ExternalLink,
  Layers,
  Plus,
  Sparkles,
  X,
} from "lucide-react";
import type { ForgottenTrackItem, TrackDetailResponse } from "../types/music";
import { VinylCoverArt } from "./VinylCoverArt";

interface TrackDetailDrawerProps {
  detail: TrackDetailResponse | null;
  loading: boolean;
  error: string | null;
  referenceDate: string | null;
  inCrate: boolean;
  onClose: () => void;
  onSelectTrack: (trackKey: string) => void;
  onToggleCrate: (track: ForgottenTrackItem) => void;
}

function buildFullMonthlyTimeline(
  detail: TrackDetailResponse,
  referenceDate: string | null
): { ym: string; plays: number }[] {
  const map = new Map<string, number>();
  for (const item of detail.monthly_history) {
    map.set(item.year_month, item.qualified_plays);
  }

  const startYm = detail.first_played_at.slice(0, 7);
  const endYm = (referenceDate ?? detail.last_played_at).slice(0, 7);
  const [startY, startM] = startYm.split("-").map(Number);
  const [endY, endM] = endYm.split("-").map(Number);

  const timeline: { ym: string; plays: number }[] = [];
  let y = startY;
  let m = startM;
  let guard = 0;
  while ((y < endY || (y === endY && m <= endM)) && guard < 240) {
    const key = `${y}-${String(m).padStart(2, "0")}`;
    timeline.push({ ym: key, plays: map.get(key) ?? 0 });
    m += 1;
    if (m > 12) {
      m = 1;
      y += 1;
    }
    guard += 1;
  }
  return timeline;
}

export const TrackDetailDrawer: React.FC<TrackDetailDrawerProps> = ({
  detail,
  loading,
  error,
  referenceDate,
  inCrate,
  onClose,
  onSelectTrack,
  onToggleCrate,
}) => {
  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [onClose]);

  const timeline = useMemo(
    () => (detail ? buildFullMonthlyTimeline(detail, referenceDate) : []),
    [detail, referenceDate]
  );

  const maxMonthlyPlays = useMemo(
    () => Math.max(1, ...timeline.map((t) => t.plays)),
    [timeline]
  );

  if (!detail && !loading && !error) return null;

  const asForgottenItem = (d: TrackDetailResponse): ForgottenTrackItem => ({
    track_key: d.track_key,
    track_name: d.track_name,
    artist_name: d.artist_name,
    album_name: d.album_name,
    primary_track_uri: d.primary_track_uri,
    primary_track_id: d.primary_track_id,
    spotify_url: d.spotify_url,
    variant_count: d.variant_count,
    match_type: d.match_type,
    is_saved: d.is_saved,
    added_at: d.added_at,
    release_year: d.release_year,
    duration_ms: d.duration_ms,
    explicit: d.explicit,
    total_events: d.total_events,
    qualified_plays: d.qualified_plays,
    skip_count: d.skip_count,
    total_ms_played: d.total_ms_played,
    total_minutes_played: d.total_minutes_played,
    completion_rate: d.completion_rate,
    first_played_at: d.first_played_at,
    last_played_at: d.last_played_at,
    dormancy_days: d.dormancy_days,
    dormancy_label: d.dormancy_label,
    peak_year: d.peak_year,
    peak_month: d.peak_month,
    peak_90d_plays: d.peak_90d_plays,
    active_years: d.active_years,
    sparkline_years: d.sparkline_years,
    archetype: d.archetype,
    archetype_label: d.archetype_label,
    score: d.score,
    affinity_score: d.affinity_score,
    dormancy_score: d.dormancy_score,
    reason_summary: "",
  });

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label="Track listening history"
      onClick={onClose}
    >
      <div
        className="relative h-full w-full max-w-2xl overflow-y-auto border-l border-[#272C35] bg-[#111418] p-5 sm:p-7 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          type="button"
          onClick={onClose}
          aria-label="Close track inspector"
          className="absolute right-5 top-5 rounded-lg border border-[#272C35] bg-[#181C22] p-2 text-[#9BA3B0] transition hover:text-[#ECEEF2]"
        >
          <X className="h-4 w-4" />
        </button>

        {loading && (
          <div className="flex h-64 items-center justify-center text-sm text-[#9BA3B0]">
            Loading track history...
          </div>
        )}

        {error && !loading && (
          <div className="mt-12 rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-200">
            {error}
          </div>
        )}

        {detail && !loading && (
          <div className="space-y-6">
            {/* Header */}
            <div className="flex flex-col gap-4 pr-10 sm:flex-row sm:items-start">
              <VinylCoverArt
                artist={detail.artist_name}
                album={detail.album_name}
                track={detail.track_name}
                peakYear={detail.peak_year}
                size="lg"
              />
              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded border border-[#E5A93C]/40 bg-[#E5A93C]/12 px-2 py-0.5 text-[11px] font-medium text-[#F5C76B]">
                    {detail.archetype_label}
                  </span>
                  {detail.is_saved && (
                    <span className="inline-flex items-center gap-1 rounded bg-[#3FB984]/15 px-2 py-0.5 text-[11px] font-medium text-[#73E2B0]">
                      <Bookmark className="h-3 w-3" />
                      Saved {detail.added_at ? detail.added_at.slice(0, 10) : ""}
                    </span>
                  )}
                </div>
                <h2 className="text-2xl font-bold tracking-tight text-[#ECEEF2]">
                  {detail.track_name}
                </h2>
                <p className="text-sm text-[#9BA3B0]">
                  <span className="font-medium text-[#ECEEF2]">{detail.artist_name}</span>
                  <span className="mx-1.5 text-[#4A515C]">·</span>
                  <span>{detail.album_name}</span>
                  {detail.release_year && (
                    <span className="ml-1.5 font-mono-tabular text-xs text-[#68707D]">
                      ({detail.release_year})
                    </span>
                  )}
                </p>

                <div className="flex flex-wrap items-center gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => onToggleCrate(asForgottenItem(detail))}
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                      inCrate
                        ? "border-[#E5A93C]/50 bg-[#E5A93C]/15 text-[#F5C76B]"
                        : "border-[#2D333E] bg-[#181C22] text-[#ECEEF2] hover:border-[#E5A93C]/50"
                    }`}
                  >
                    {inCrate ? <Check className="h-3.5 w-3.5" /> : <Plus className="h-3.5 w-3.5" />}
                    <span>{inCrate ? "In Rediscovery Crate" : "Add to Crate"}</span>
                  </button>

                  <a
                    href={detail.spotify_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-lg border border-[#1DB954]/40 bg-[#1DB954]/12 px-3 py-1.5 text-xs font-medium text-[#6EE7B7] transition hover:bg-[#1DB954]/20"
                  >
                    <span>Open in Spotify</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            </div>

            {/* Key Metrics Grid */}
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-xl border border-[#232832] bg-[#16191F] p-3">
                <div className="text-[11px] uppercase tracking-wider text-[#68707D]">
                  Qualified Plays
                </div>
                <div className="mt-1 font-mono-tabular text-xl font-semibold text-[#ECEEF2]">
                  {detail.qualified_plays}
                </div>
                <div className="font-mono-tabular text-[11px] text-[#7D8593]">
                  {detail.duration_label} total
                </div>
              </div>

              <div className="rounded-xl border border-[#232832] bg-[#16191F] p-3">
                <div className="text-[11px] uppercase tracking-wider text-[#68707D]">
                  Last Heard
                </div>
                <div className="mt-1 font-mono-tabular text-xl font-semibold text-[#E5A93C]">
                  {detail.dormancy_label}
                </div>
                <div className="font-mono-tabular text-[11px] text-[#7D8593]">
                  {detail.last_played_at.slice(0, 10)}
                </div>
              </div>

              <div className="rounded-xl border border-[#232832] bg-[#16191F] p-3">
                <div className="text-[11px] uppercase tracking-wider text-[#68707D]">
                  90-Day Peak
                </div>
                <div className="mt-1 font-mono-tabular text-xl font-semibold text-[#4C82D6]">
                  {detail.peak_90d_plays} plays
                </div>
                <div className="font-mono-tabular text-[11px] text-[#7D8593]">
                  Peak mo: {detail.peak_month}
                </div>
              </div>

              <div className="rounded-xl border border-[#232832] bg-[#16191F] p-3">
                <div className="text-[11px] uppercase tracking-wider text-[#68707D]">
                  Completion
                </div>
                <div className="mt-1 font-mono-tabular text-xl font-semibold text-[#3FB984]">
                  {Math.round(detail.completion_rate * 100)}%
                </div>
                <div className="font-mono-tabular text-[11px] text-[#7D8593]">
                  {detail.skip_count} skips / {detail.total_events} events
                </div>
              </div>
            </div>

            {/* Monthly Listening Cadence Timeline */}
            <div className="rounded-xl border border-[#232832] bg-[#16191F] p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="flex items-center gap-2 text-sm font-medium text-[#ECEEF2]">
                  <Sparkles className="h-4 w-4 text-[#E5A93C]" />
                  Monthly Listening Cadence ({timeline[0]?.ym} → {timeline[timeline.length - 1]?.ym})
                </h3>
                <span className="font-mono-tabular text-xs text-[#68707D]">
                  Score {detail.score.toFixed(1)} = {detail.affinity_score} aff + {detail.dormancy_score} dorm
                </span>
              </div>

              <div className="flex h-28 items-end gap-[2px] overflow-hidden rounded-lg bg-[#0D0F12] p-2.5 border border-[#222730]">
                {timeline.map((bucket) => {
                  const isPeak = bucket.ym === detail.peak_month && bucket.plays > 0;
                  const hPct =
                    bucket.plays > 0
                      ? Math.max(10, Math.round((bucket.plays / maxMonthlyPlays) * 100))
                      : 3;
                  return (
                    <div
                      key={bucket.ym}
                      title={`${bucket.ym}: ${bucket.plays} qualified plays`}
                      style={{ height: `${hPct}%` }}
                      className={`min-w-[2px] flex-1 rounded-t-[1px] ${
                        isPeak
                          ? "bg-[#E5A93C]"
                          : bucket.plays > 0
                            ? "bg-[#4C82D6]"
                            : "bg-[#20252E]"
                      }`}
                    />
                  );
                })}
              </div>

              <div className="flex items-center justify-between font-mono-tabular text-[11px] text-[#68707D]">
                <span>First listen: {detail.first_played_at.slice(0, 10)}</span>
                <span>Peak month: {detail.peak_month}</span>
                <span>Silence since: {detail.last_played_at.slice(0, 10)}</span>
              </div>
            </div>

            {/* Platforms & Canonical Release Transparency */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-[#232832] bg-[#16191F] p-4 space-y-2.5">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#9BA3B0]">
                  Listening Platforms
                </h3>
                <div className="space-y-1.5">
                  {Object.entries(detail.platforms).map(([plat, count]) => (
                    <div key={plat} className="flex items-center justify-between text-xs">
                      <span className="text-[#CFD5DF]">{plat}</span>
                      <span className="font-mono-tabular text-[#9BA3B0]">
                        {count} plays
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-[#232832] bg-[#16191F] p-4 space-y-2.5">
                <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#9BA3B0]">
                  <Layers className="h-3.5 w-3.5 text-[#4C82D6]" />
                  Canonical Release Matching ({detail.variant_count})
                </h3>
                <p className="text-[11px] text-[#68707D]">
                  Mode: <span className="font-mono-tabular text-[#9BA3B0]">{detail.match_type}</span>
                </p>
                <div className="max-h-28 space-y-1.5 overflow-y-auto pr-1">
                  {detail.merged_variants.map((v) => (
                    <div
                      key={v.uri}
                      className="flex items-center justify-between gap-2 rounded bg-[#0D0F12] px-2 py-1 text-[11px]"
                    >
                      <span className="truncate text-[#CFD5DF]" title={`${v.track_name} — ${v.album_name}`}>
                        {v.album_name}
                      </span>
                      <span className="shrink-0 font-mono-tabular text-[#9BA3B0]">
                        {v.qualified_plays}p
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Artist Siblings */}
            {detail.artist_siblings.length > 0 && (
              <div className="rounded-xl border border-[#232832] bg-[#16191F] p-4 space-y-3">
                <h3 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#9BA3B0]">
                  <Disc3 className="h-3.5 w-3.5 text-[#E5A93C]" />
                  Other Forgotten Tracks by {detail.artist_name}
                </h3>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {detail.artist_siblings.map((sib) => (
                    <button
                      key={sib.track_key}
                      type="button"
                      onClick={() => onSelectTrack(sib.track_key)}
                      className="flex items-center justify-between rounded-lg border border-[#252A33] bg-[#111418] p-2.5 text-left transition hover:border-[#E5A93C]/50"
                    >
                      <div className="min-w-0 pr-2">
                        <div className="truncate text-xs font-medium text-[#ECEEF2]">
                          {sib.track_name}
                        </div>
                        <div className="truncate text-[11px] text-[#68707D]">
                          {sib.album_name}
                        </div>
                      </div>
                      <div className="shrink-0 text-right font-mono-tabular text-[11px]">
                        <div className="text-[#E5A93C]">{sib.qualified_plays}p</div>
                        <div className="text-[#68707D]">{sib.dormancy_label}</div>
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
