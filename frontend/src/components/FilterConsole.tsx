import React from "react";
import { BookmarkCheck, Search, SlidersHorizontal, Sparkles } from "lucide-react";
import type { ArchetypeKey, ForgottenQueryParams, SortOption } from "../types/music";

interface FilterConsoleProps {
  params: ForgottenQueryParams;
  archetypeCounts: Record<string, number>;
  onChange: (patch: Partial<ForgottenQueryParams>) => void;
  onApplyPreset: (preset: Partial<ForgottenQueryParams>) => void;
}

const ARCHETYPE_OPTIONS: { key: ArchetypeKey; label: string }[] = [
  { key: "former_obsession", label: "Former Obsession" },
  { key: "saved_neglected", label: "Saved & Neglected" },
  { key: "slow_fade", label: "Slow Fade" },
  { key: "deep_cut", label: "Vault Deep Cut" },
];

const SORT_OPTIONS: { value: SortOption; label: string }[] = [
  { value: "score", label: "Rediscovery Score" },
  { value: "plays", label: "Most Played" },
  { value: "dormancy", label: "Longest Dormant" },
  { value: "peak_90d", label: "90-Day Obsession Peak" },
  { value: "minutes", label: "Listening Time" },
];

function formatDormancyControl(days: number): string {
  if (days < 365) {
    const months = Math.round(days / 30);
    return `${months} months`;
  }
  const years = (days / 365).toFixed(1).replace(/\.0$/, "");
  return `${years} years`;
}

export const FilterConsole: React.FC<FilterConsoleProps> = ({
  params,
  archetypeCounts,
  onChange,
  onApplyPreset,
}) => {
  return (
    <section
      aria-label="Discovery Tuning Console"
      className="rounded-xl border border-[#252A33] bg-[#14171C] p-4 sm:p-5 space-y-4"
    >
      {/* Top row: Presets & Search */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 text-xs font-medium uppercase tracking-wider text-[#68707D] mr-1">
            <Sparkles className="h-3.5 w-3.5 text-[#E5A93C]" />
            Presets
          </span>
          <button
            type="button"
            onClick={() =>
              onApplyPreset({
                min_dormancy_days: 180,
                min_plays: 5,
                saved_only: false,
                archetype: null,
                peak_year: null,
                sort_by: "score",
              })
            }
            className="rounded-full border border-[#2D333E] bg-[#1A1E24] px-3 py-1 text-xs font-medium text-[#CFD5DF] transition hover:border-[#E5A93C]/50 hover:text-[#F5C76B]"
          >
            Balanced Vault
          </button>
          <button
            type="button"
            onClick={() =>
              onApplyPreset({
                min_dormancy_days: 730,
                min_plays: 8,
                saved_only: false,
                archetype: null,
                sort_by: "score",
              })
            }
            className="rounded-full border border-[#2D333E] bg-[#1A1E24] px-3 py-1 text-xs font-medium text-[#CFD5DF] transition hover:border-[#E5A93C]/50 hover:text-[#F5C76B]"
          >
            2+ Year Deep Vault
          </button>
          <button
            type="button"
            onClick={() =>
              onApplyPreset({
                min_dormancy_days: 365,
                min_plays: 5,
                saved_only: true,
                archetype: "saved_neglected",
                sort_by: "score",
              })
            }
            className="rounded-full border border-[#2D333E] bg-[#1A1E24] px-3 py-1 text-xs font-medium text-[#CFD5DF] transition hover:border-[#3FB984]/50 hover:text-[#6EE7B7]"
          >
            Saved &amp; Neglected
          </button>
          <button
            type="button"
            onClick={() =>
              onApplyPreset({
                min_dormancy_days: 180,
                min_plays: 10,
                saved_only: false,
                archetype: "former_obsession",
                sort_by: "peak_90d",
              })
            }
            className="rounded-full border border-[#2D333E] bg-[#1A1E24] px-3 py-1 text-xs font-medium text-[#CFD5DF] transition hover:border-[#4C82D6]/50 hover:text-[#8BB6F7]"
          >
            Heavy Rotation Ghosts
          </button>
        </div>

        <div className="relative w-full lg:w-72">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#68707D]" />
          <input
            type="search"
            value={params.search}
            onChange={(e) => onChange({ search: e.target.value, offset: 0 })}
            placeholder="Filter track, artist, album..."
            aria-label="Filter track, artist, or album"
            className="w-full rounded-lg border border-[#272C35] bg-[#0D0F12] py-1.5 pl-9 pr-3 text-sm text-[#ECEEF2] placeholder-[#68707D] focus:border-[#E5A93C] focus:outline-none"
          />
        </div>
      </div>

      {/* Sliders & Toggles */}
      <div className="grid grid-cols-1 gap-4 border-t border-[#222730] pt-4 md:grid-cols-12 md:items-center">
        <div className="md:col-span-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs">
            <label htmlFor="dormancy-slider" className="text-[#9BA3B0]">
              Unheard for at least
            </label>
            <span className="font-mono-tabular font-medium text-[#E5A93C]">
              {formatDormancyControl(params.min_dormancy_days)}
            </span>
          </div>
          <input
            id="dormancy-slider"
            type="range"
            min={90}
            max={2555}
            step={30}
            value={params.min_dormancy_days}
            onChange={(e) =>
              onChange({ min_dormancy_days: Number(e.target.value), offset: 0 })
            }
            className="studio-slider w-full"
          />
        </div>

        <div className="md:col-span-3 space-y-1.5">
          <div className="flex items-center justify-between text-xs">
            <label htmlFor="min-plays-slider" className="text-[#9BA3B0]">
              Minimum plays
            </label>
            <span className="font-mono-tabular font-medium text-[#ECEEF2]">
              {params.min_plays}+ plays
            </span>
          </div>
          <input
            id="min-plays-slider"
            type="range"
            min={3}
            max={50}
            step={1}
            value={params.min_plays}
            onChange={(e) =>
              onChange({ min_plays: Number(e.target.value), offset: 0 })
            }
            className="studio-slider w-full"
          />
        </div>

        <div className="md:col-span-2 flex items-center">
          <button
            type="button"
            role="switch"
            aria-checked={params.saved_only}
            onClick={() => onChange({ saved_only: !params.saved_only, offset: 0 })}
            className={`inline-flex w-full items-center justify-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
              params.saved_only
                ? "border-[#3FB984]/60 bg-[#3FB984]/15 text-[#6EE7B7]"
                : "border-[#272C35] bg-[#1A1E24] text-[#9BA3B0] hover:text-[#ECEEF2]"
            }`}
          >
            <BookmarkCheck className="h-3.5 w-3.5" />
            <span>Saved Library Only</span>
          </button>
        </div>

        <div className="md:col-span-3 flex items-center gap-2">
          <SlidersHorizontal className="h-3.5 w-3.5 shrink-0 text-[#68707D]" />
          <select
            aria-label="Sort tracks by"
            value={params.sort_by}
            onChange={(e) =>
              onChange({ sort_by: e.target.value as SortOption, offset: 0 })
            }
            className="w-full rounded-lg border border-[#272C35] bg-[#0D0F12] px-2.5 py-1.5 text-xs text-[#ECEEF2] focus:border-[#E5A93C] focus:outline-none"
          >
            {SORT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                Sort: {opt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Archetype Filter Chips */}
      <div className="flex flex-wrap items-center gap-2 border-t border-[#222730] pt-3">
        <span className="text-[11px] uppercase tracking-wider text-[#68707D] mr-1">
          Archetype
        </span>
        <button
          type="button"
          onClick={() => onChange({ archetype: null, offset: 0 })}
          className={`rounded-md px-2.5 py-1 text-xs font-medium transition ${
            params.archetype === null
              ? "bg-[#E5A93C] text-[#0D0F12]"
              : "bg-[#1A1E24] text-[#9BA3B0] hover:text-[#ECEEF2]"
          }`}
        >
          All
        </button>
        {ARCHETYPE_OPTIONS.map((arch) => {
          const active = params.archetype === arch.key;
          const count = archetypeCounts[arch.key] ?? 0;
          return (
            <button
              key={arch.key}
              type="button"
              onClick={() =>
                onChange({ archetype: active ? null : arch.key, offset: 0 })
              }
              className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition ${
                active
                  ? "bg-[#E5A93C] text-[#0D0F12]"
                  : "bg-[#1A1E24] text-[#9BA3B0] hover:text-[#ECEEF2]"
              }`}
            >
              <span>{arch.label}</span>
              <span
                className={`font-mono-tabular text-[11px] ${
                  active ? "text-[#0D0F12]/80" : "text-[#68707D]"
                }`}
              >
                {count}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
};
