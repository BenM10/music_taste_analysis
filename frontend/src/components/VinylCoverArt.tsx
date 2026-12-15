import React from "react";

interface VinylCoverArtProps {
  artist: string;
  album: string;
  track: string;
  peakYear: number;
  size?: "sm" | "lg";
}

const SLEEVE_PALETTES = [
  { bg: "#1B2432", accent: "#E5A93C", secondary: "#4C82D6" },
  { bg: "#221D29", accent: "#E07A5F", secondary: "#F2CC8F" },
  { bg: "#182724", accent: "#3FB984", secondary: "#E5A93C" },
  { bg: "#261E19", accent: "#D98A3C", secondary: "#8FA8C8" },
  { bg: "#19222B", accent: "#5FA8D3", secondary: "#E5A93C" },
  { bg: "#24211D", accent: "#C9A24D", secondary: "#6E8EA8" },
];

function hashString(input: string): number {
  let h = 2166136261;
  for (let i = 0; i < input.length; i += 1) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function getInitials(artist: string): string {
  const words = artist
    .replace(/[^a-zA-Z0-9\s]/g, " ")
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  if (words.length === 0) return "♪";
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return (words[0][0] + words[1][0]).toUpperCase();
}

export const VinylCoverArt: React.FC<VinylCoverArtProps> = ({
  artist,
  album,
  track,
  peakYear,
  size = "sm",
}) => {
  const seed = hashString(`${artist}::${album}::${track}`);
  const palette = SLEEVE_PALETTES[seed % SLEEVE_PALETTES.length];
  const patternKind = (seed >> 4) % 3;
  const initials = getInitials(artist);
  const dim = size === "lg" ? 96 : 56;
  const clipId = `sleeve-${seed}-${size}`;

  return (
    <svg
      width={dim}
      height={dim}
      viewBox="0 0 64 64"
      className="shrink-0 rounded-md border border-[#2D333E] shadow-inner"
      aria-hidden="true"
    >
      <defs>
        <clipPath id={clipId}>
          <rect x="0" y="0" width="64" height="64" rx="6" />
        </clipPath>
      </defs>
      <g clipPath={`url(#${clipId})`}>
        <rect x="0" y="0" width="64" height="64" fill={palette.bg} />

        {/* Subtle geometric sleeve motif */}
        {patternKind === 0 && (
          <>
            <circle cx="48" cy="48" r="30" fill={palette.secondary} fillOpacity="0.14" />
            <circle cx="48" cy="48" r="20" fill="none" stroke={palette.accent} strokeOpacity="0.35" strokeWidth="1" />
          </>
        )}
        {patternKind === 1 && (
          <>
            <path d="M0 44 L64 20 L64 64 L0 64 Z" fill={palette.secondary} fillOpacity="0.16" />
            <line x1="0" y1="44" x2="64" y2="20" stroke={palette.accent} strokeOpacity="0.45" strokeWidth="1.2" />
          </>
        )}
        {patternKind === 2 && (
          <>
            <rect x="34" y="0" width="30" height="64" fill={palette.secondary} fillOpacity="0.12" />
            <circle cx="32" cy="32" r="21" fill="none" stroke={palette.accent} strokeOpacity="0.28" strokeWidth="1" />
          </>
        )}

        {/* Center vinyl label disc */}
        <circle cx="32" cy="32" r="14" fill="#0D0F12" fillOpacity="0.88" stroke={palette.accent} strokeWidth="1.4" />
        <circle cx="32" cy="32" r="2.2" fill={palette.bg} />

        {/* Monogram */}
        <text
          x="32"
          y="35"
          textAnchor="middle"
          fill="#ECEEF2"
          fontSize="9"
          fontWeight="600"
          fontFamily="Space Grotesk, sans-serif"
          letterSpacing="0.06em"
        >
          {initials}
        </text>

        {/* Peak year stamp */}
        <text
          x="6"
          y="12"
          fill={palette.accent}
          fontSize="7"
          fontFamily="JetBrains Mono, monospace"
          opacity="0.9"
        >
          {String(peakYear).slice(-2)}&apos;
        </text>
      </g>
    </svg>
  );
};
