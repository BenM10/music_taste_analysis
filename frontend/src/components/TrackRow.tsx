import React from "react";
import { Bookmark, Check, ExternalLink, Layers, Plus } from "lucide-react";
import type { ForgottenTrackItem } from "../types/music";
import { VinylCoverArt } from "./VinylCoverArt";

interface TrackRowProps {
  track: ForgottenTrackItem;
  rank: number;
  minYear: number;
  inCrate: boolean;
  onInspect: (trackKey: string) => void;
  onToggleCrate: (track: ForgottenTrackItem) => void;
}

const ARCHETYPE_BADGE_CLASS: Record<string, string> = {
  former_obsession: "border-[#4C82D6]/40 bg-[#4C82D6]/12 text-[#8BB6F7]",
  saved_neglected: "border-[#3FB984]/40 bg-[#3FB984]/12 text-[#73E2B0]",
  slow_fade: "border-[#E5A93C]/40 bg-[#E5A93C]/12 text-[#F5C76B]",
  deep_cut: "border-[#383E4A] bg-[#1E222A] text-[#9BA3B0]",
};

export const TrackRow: React.FC<TrackRowProps> = ({
  track,
  rank,
  minYear,
  inCrate,
  onInspect,
  onToggleCrate,
}) => {
  const maxSpark = Math.max(1, ...track.sparkline_years);

  return (
    <article className="group flex flex-col gap-3 rounded-xl border border-[#232832] bg-[#14171C] p-3.5 transition hover:border-[#353D4B] hover:bg-[#171B21] lg:flex-row lg:items-center lg:justify-between">
      {/* Left: Rank + Vinyl Art + Track Info */}
      <div className="flex min-w-0 flex-1 items-start gap-3.5">
        <div className="hidden w-7 shrink-0 pt-1 text-right font-mono-tabular text-xs text-[#68707D] sm:block">
          {String(rank).padStart(2, "0")}
        </div>

        <button
          type="button"
          onClick={() => onInspect(track.track_key)}
          className="shrink-0 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#E5A93C] rounded-md"
          title="Inspect full listening history"
        >
          <VinylCoverArt
            artist={track.artist_name}
            album={track.album_name}
            track={track.track_name}
            peakYear={track.peak_year}
          />
        </button>

        <div className="min-w-0 flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => onInspect(track.track_key)}
              className="truncate text-left text-base font-semibold text-[#ECEEF2] transition hover:text-[#E5A93C] focus:outline-none"
            >
              {track.track_name}
            </button>
            {track.is_saved && (
              <span
                title="Saved in Spotify library"
                className="inline-flex items-center gap-1 rounded bg-[#3FB984]/15 px-1.5 py-0.5 text-[10px] font-medium text-[#73E2B0]"
              >
                <Bookmark className="h-2.5 w-2.5" />
                Saved
              </span>
            )}
            {track.variant_count > 1 && (
              <span
                title={`Merged ${track.variant_count} equivalent releases`}
                className="inline-flex items-center gap-1 rounded bg-[#222730] px-1.5 py-0.5 font-mono-tabular text-[10px] text-[#9BA3B0]"
              >
                <Layers className="h-2.5 w-2.5" />
                {track.variant_count} releases
              </span>
            )}
          </div>

          <p className="truncate text-sm text-[#9BA3B0]">
            <span className="font-medium text-[#CFD5DF]">{track.artist_name}</span>
            <span className="mx-1.5 text-[#4A515C]">·</span>
            <span>{track.album_name}</span>
            {track.release_year && (
              <span className="ml-1.5 font-mono-tabular text-xs text-[#68707D]">
                ({track.release_year})
              </span>
            )}
          </p>

          <p className="font-mono-tabular text-[11px] text-[#7D8593] truncate" title={track.reason_summary}>
            {track.reason_summary}
          </p>
        </div>
      </div>

      {/* Right: Sparkline + Archetype + Score + Actions */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#1F242C] pt-2.5 lg:border-t-0 lg:pt-0 lg:justify-end">
        {/* Mini 10-year activity cadence sparkline */}
        <div
          className="flex flex-col items-start lg:items-end gap-1"
          title={`Yearly plays from ${minYear} to ${minYear + track.sparkline_years.length - 1}`}
        >
          <div className="flex h-7 items-end gap-[3px]">
            {track.sparkline_years.map((val, idx) => {
              const yr = minYear + idx;
              const isPeak = yr === track.peak_year && val > 0;
              const barH = val > 0 ? Math.max(4, Math.round((val / maxSpark) * 26)) : 2;
              return (
                <div
                  key={yr}
                  style={{ height: `${barH}px` }}
                  className={`w-1.5 rounded-t-[1px] ${
                    isPeak
                      ? "bg-[#E5A93C]"
                      : val > 0
                        ? "bg-[#4C82D6]/80"
                        : "bg-[#252A33]"
                  }`}
                />
              );
            })}
          </div>
          <span className="font-mono-tabular text-[10px] text-[#68707D]">
            {minYear}–{minYear + track.sparkline_years.length - 1}
          </span>
        </div>

        {/* Archetype & Score */}
        <div className="flex items-center gap-2.5">
          <span
            className={`rounded-md border px-2 py-0.5 text-[11px] font-medium ${
              ARCHETYPE_BADGE_CLASS[track.archetype] ?? ARCHETYPE_BADGE_CLASS.deep_cut
            }`}
          >
            {track.archetype_label}
          </span>

          <div
            title={`Affinity ${track.affinity_score} + Dormancy ${track.dormancy_score}`}
            className="flex flex-col items-end"
          >
            <span className="font-mono-tabular text-sm font-semibold text-[#E5A93C]">
              {track.score.toFixed(1)}
            </span>
            <span className="text-[10px] uppercase tracking-wider text-[#68707D]">
              score
            </span>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => onToggleCrate(track)}
            aria-label={
              inCrate
                ? `Remove ${track.track_name} from Rediscovery Crate`
                : `Add ${track.track_name} to Rediscovery Crate`
            }
            className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
              inCrate
                ? "border-[#E5A93C]/50 bg-[#E5A93C]/15 text-[#F5C76B]"
                : "border-[#2A303B] bg-[#1A1E24] text-[#CFD5DF] hover:border-[#E5A93C]/50 hover:text-[#F5C76B]"
            }`}
          >
            {inCrate ? <Check className="h-3.5 w-3.5" /> : <Plus className="h-3.5 w-3.5" />}
            <span>{inCrate ? "In Crate" : "Crate"}</span>
          </button>

          <button
            type="button"
            onClick={() => onInspect(track.track_key)}
            className="rounded-lg border border-[#2A303B] bg-[#1A1E24] px-2.5 py-1.5 text-xs font-medium text-[#CFD5DF] transition hover:border-[#4C82D6]/60 hover:text-[#ECEEF2]"
          >
            Inspect
          </button>

          <a
            href={track.spotify_url}
            target="_blank"
            rel="noopener noreferrer"
            title="Open in Spotify"
            aria-label={`Open ${track.track_name} in Spotify`}
            className="inline-flex items-center justify-center rounded-lg border border-[#2A303B] bg-[#1A1E24] p-1.5 text-[#9BA3B0] transition hover:border-[#1DB954]/60 hover:text-[#1DB954]"
          >
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>
    </article>
  );
};
