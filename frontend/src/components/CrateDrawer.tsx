import React, { useEffect } from "react";
import { Download, ExternalLink, Trash2, X } from "lucide-react";
import type { ForgottenTrackItem } from "../types/music";

interface CrateDrawerProps {
  open: boolean;
  items: ForgottenTrackItem[];
  onClose: () => void;
  onRemove: (trackKey: string) => void;
  onClear: () => void;
  onInspect: (trackKey: string) => void;
}

function triggerDownload(filename: string, content: string, mimeType: string) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function escapeCsv(val: string | number | null | undefined): string {
  const s = String(val ?? "");
  if (s.includes(",") || s.includes('"') || s.includes("\n")) {
    return `"${s.replace(/"/g, '""')}"`;
  }
  return s;
}

export const CrateDrawer: React.FC<CrateDrawerProps> = ({
  open,
  items,
  onClose,
  onRemove,
  onClear,
  onInspect,
}) => {
  useEffect(() => {
    if (!open) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, onClose]);

  if (!open) return null;

  const totalDurationMs = items.reduce(
    (acc, item) => acc + (item.duration_ms ?? 210_000),
    0
  );
  const totalMinutes = Math.round(totalDurationMs / 60_000);
  const peakYears = items.map((i) => i.peak_year);
  const yearRange =
    peakYears.length > 0
      ? `${Math.min(...peakYears)}–${Math.max(...peakYears)}`
      : "—";

  const exportCsv = () => {
    const header = [
      "track_name",
      "artist_name",
      "album_name",
      "spotify_uri",
      "spotify_url",
      "qualified_plays",
      "peak_year",
      "last_played_at",
      "score",
    ].join(",");
    const rows = items.map((t) =>
      [
        escapeCsv(t.track_name),
        escapeCsv(t.artist_name),
        escapeCsv(t.album_name),
        escapeCsv(t.primary_track_uri),
        escapeCsv(t.spotify_url),
        t.qualified_plays,
        t.peak_year,
        escapeCsv(t.last_played_at),
        t.score,
      ].join(",")
    );
    triggerDownload("forgotten_favourites_crate.csv", [header, ...rows].join("\n"), "text/csv");
  };

  const exportJson = () => {
    const payload = items.map((t) => ({
      track_name: t.track_name,
      artist_name: t.artist_name,
      album_name: t.album_name,
      spotify_uri: t.primary_track_uri,
      spotify_url: t.spotify_url,
      qualified_plays: t.qualified_plays,
      peak_year: t.peak_year,
      last_played_at: t.last_played_at,
      score: t.score,
    }));
    triggerDownload(
      "forgotten_favourites_crate.json",
      JSON.stringify(payload, null, 2),
      "application/json"
    );
  };

  const exportM3u = () => {
    const lines = ["#EXTM3U", "#PLAYLIST:Forgotten Favourites Rediscovery Crate"];
    for (const t of items) {
      const secs = Math.round((t.duration_ms ?? 210_000) / 1000);
      lines.push(`#EXTINF:${secs},${t.artist_name} - ${t.track_name}`);
      lines.push(t.primary_track_uri);
    }
    triggerDownload("forgotten_favourites_crate.m3u", lines.join("\n"), "audio/x-mpegurl");
  };

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label="Rediscovery Crate"
      onClick={onClose}
    >
      <div
        className="flex h-full w-full max-w-lg flex-col border-l border-[#272C35] bg-[#111418] p-5 sm:p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between border-b border-[#222730] pb-4">
          <div>
            <h2 className="text-lg font-bold text-[#ECEEF2]">Rediscovery Crate</h2>
            <p className="font-mono-tabular text-xs text-[#7D8593]">
              {items.length} tracks · ~{totalMinutes} min · Peak eras {yearRange}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Rediscovery Crate"
            className="rounded-lg border border-[#272C35] bg-[#181C22] p-2 text-[#9BA3B0] hover:text-[#ECEEF2]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto py-4 space-y-2.5">
          {items.length === 0 ? (
            <div className="rounded-xl border border-dashed border-[#2A303B] p-8 text-center text-sm text-[#7D8593]">
              Your crate is empty. Click <span className="text-[#E5A93C]">+ Crate</span> on
              any forgotten favourite to collect tracks for a listening session or local export.
            </div>
          ) : (
            items.map((item) => (
              <div
                key={item.track_key}
                className="flex items-center justify-between gap-3 rounded-lg border border-[#232832] bg-[#16191F] p-3"
              >
                <div className="min-w-0 flex-1">
                  <button
                    type="button"
                    onClick={() => {
                      onClose();
                      onInspect(item.track_key);
                    }}
                    className="truncate text-left text-sm font-medium text-[#ECEEF2] hover:text-[#E5A93C]"
                  >
                    {item.track_name}
                  </button>
                  <p className="truncate text-xs text-[#9BA3B0]">
                    {item.artist_name} · <span className="font-mono-tabular">Peaked {item.peak_year}</span>
                  </p>
                </div>

                <div className="flex items-center gap-1.5">
                  <a
                    href={item.spotify_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    title="Open in Spotify"
                    className="rounded border border-[#2A303B] p-1.5 text-[#9BA3B0] hover:text-[#1DB954]"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                  <button
                    type="button"
                    onClick={() => onRemove(item.track_key)}
                    aria-label={`Remove ${item.track_name}`}
                    className="rounded border border-[#2A303B] p-1.5 text-[#9BA3B0] hover:text-red-300"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        <div className="border-t border-[#222730] pt-4 space-y-3">
          <div className="grid grid-cols-3 gap-2">
            <button
              type="button"
              disabled={items.length === 0}
              onClick={exportCsv}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-[#2D333E] bg-[#181C22] py-2 text-xs font-medium text-[#ECEEF2] transition hover:border-[#E5A93C]/50 disabled:opacity-40"
            >
              <Download className="h-3.5 w-3.5 text-[#E5A93C]" />
              CSV
            </button>
            <button
              type="button"
              disabled={items.length === 0}
              onClick={exportJson}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-[#2D333E] bg-[#181C22] py-2 text-xs font-medium text-[#ECEEF2] transition hover:border-[#E5A93C]/50 disabled:opacity-40"
            >
              <Download className="h-3.5 w-3.5 text-[#4C82D6]" />
              JSON
            </button>
            <button
              type="button"
              disabled={items.length === 0}
              onClick={exportM3u}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-[#2D333E] bg-[#181C22] py-2 text-xs font-medium text-[#ECEEF2] transition hover:border-[#E5A93C]/50 disabled:opacity-40"
            >
              <Download className="h-3.5 w-3.5 text-[#3FB984]" />
              M3U
            </button>
          </div>

          {items.length > 0 && (
            <button
              type="button"
              onClick={onClear}
              className="w-full rounded-lg border border-red-500/20 py-1.5 text-xs text-red-300/80 transition hover:bg-red-500/10"
            >
              Clear Crate
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
