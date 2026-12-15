import React from "react";
import { Calendar, X } from "lucide-react";
import type { EraCount } from "../types/music";

interface EraCadenceStripProps {
  eraCadence: EraCount[];
  selectedYear: number | null;
  onSelectYear: (year: number | null) => void;
  totalBeforeYearFilter: number;
}

export const EraCadenceStrip: React.FC<EraCadenceStripProps> = ({
  eraCadence,
  selectedYear,
  onSelectYear,
}) => {
  const maxCount = Math.max(1, ...eraCadence.map((e) => e.count));
  const totalAcrossEras = eraCadence.reduce((acc, item) => acc + item.count, 0);

  return (
    <section
      aria-label="Era Cadence Filter"
      className="rounded-xl border border-[#252A33] bg-[#14171C] p-4 sm:p-5"
    >
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Calendar className="h-4 w-4 text-[#E5A93C]" />
          <h2 className="text-sm font-medium tracking-wide text-[#ECEEF2]">
            Peak Era Distribution
          </h2>
          <span className="font-mono-tabular text-xs text-[#68707D]">
            ({totalAcrossEras.toLocaleString()} matching tracks)
          </span>
        </div>

        {selectedYear !== null ? (
          <button
            type="button"
            onClick={() => onSelectYear(null)}
            className="inline-flex items-center gap-1 rounded-full border border-[#E5A93C]/40 bg-[#E5A93C]/10 px-2.5 py-0.5 text-xs font-medium text-[#F5C76B] transition hover:bg-[#E5A93C]/20"
          >
            <span>Filtered: {selectedYear}</span>
            <X className="h-3 w-3" />
          </button>
        ) : (
          <span className="text-xs text-[#68707D]">
            Click a peak year to isolate an era
          </span>
        )}
      </div>

      <div
        style={{
          gridTemplateColumns: `repeat(${Math.max(1, eraCadence.length)}, minmax(0, 1fr))`,
        }}
        className="grid items-end gap-1.5 sm:gap-2.5 pt-2"
      >
        {eraCadence.map((item) => {
          const isSelected = selectedYear === item.year;
          const isDimmed = selectedYear !== null && !isSelected;
          const heightPct = item.count > 0 ? Math.max(12, Math.round((item.count / maxCount) * 100)) : 4;

          return (
            <button
              key={item.year}
              type="button"
              onClick={() => onSelectYear(isSelected ? null : item.year)}
              aria-pressed={isSelected}
              title={`${item.year}: ${item.count.toLocaleString()} tracks peaked`}
              className={`group flex flex-col items-center gap-1.5 rounded-lg p-1.5 transition focus:outline-none focus-visible:ring-1 focus-visible:ring-[#E5A93C] ${
                isSelected
                  ? "bg-[#1E242D] ring-1 ring-[#E5A93C]/60"
                  : "hover:bg-[#1A1E24]"
              }`}
            >
              <span
                className={`font-mono-tabular text-[10px] transition ${
                  isSelected
                    ? "text-[#F5C76B]"
                    : item.count > 0
                      ? "text-[#9BA3B0] group-hover:text-[#ECEEF2]"
                      : "text-[#4A515C]"
                }`}
              >
                {item.count > 0 ? item.count : "–"}
              </span>

              <div className="flex h-16 w-full items-end justify-center">
                <div
                  style={{ height: `${heightPct}%` }}
                  className={`w-full max-w-[26px] rounded-t-sm transition-all duration-200 ${
                    isSelected
                      ? "bg-[#E5A93C]"
                      : isDimmed
                        ? "bg-[#2C3440] opacity-55 group-hover:opacity-90"
                        : item.count > 0
                          ? "bg-[#4C82D6] group-hover:bg-[#6698E6]"
                          : "bg-[#222730]"
                  }`}
                />
              </div>

              <span
                className={`font-mono-tabular text-[11px] ${
                  isSelected
                    ? "font-semibold text-[#F5C76B]"
                    : "text-[#68707D] group-hover:text-[#9BA3B0]"
                }`}
              >
                {String(item.year)}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
};
