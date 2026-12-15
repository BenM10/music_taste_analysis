"""Conservative track normalization, canonical song matching, and play-quality helpers."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass

# Meaningful musical variants that MUST NOT be collapsed into studio originals.
PRESERVED_VARIANT_PATTERN = re.compile(
    r"\b("
    r"live|unplugged|acoustic|stripped|remix|rework|dub|vip|bootleg|mashup|"
    r"club\s+mix|radio\s+edit|extended(\s+mix|\s+version)?|instrumental|"
    r"a\s*cappella|acapella|karaoke|demo|rough\s+mix|outtake|alternate|"
    r"bbc\s+session|peel\s+session|session|cover|tribute|reprise|"
    r"orchestral|symphonic|piano\s+version|solo\s+version"
    r")\b",
    re.IGNORECASE,
)

# Parenthetical/bracketed edition or remaster noise safe to strip when it does NOT
# contain any preserved variant keyword.
_BRACKET_NOISE_RE = re.compile(
    r"\s*[\(\[]("
    r"(?:\d{4}\s+)?remaster(?:ed)?(?:\s+\d{4})?|"
    r"digital\s+remaster(?:\s+\d{4})?|"
    r"(?:super\s+)?deluxe(?:\s+(?:edition|version))?|"
    r"(?:expanded|special|collector'?s?|anniversary|\d+th\s+anniversary|"
    r"legacy|complete|bonus\s+track)\s+(?:edition|version)|"
    r"album\s+version|single\s+version|explicit|clean"
    r")[\)\]]",
    re.IGNORECASE,
)

# Trailing dash suffixes like " - 2011 Remaster", " - Remastered 2009", " - Deluxe Edition".
_DASH_NOISE_RE = re.compile(
    r"\s+-\s+("
    r"(?:\d{4}\s+)?remaster(?:ed)?(?:\s+\d{4})?|"
    r"digital\s+remaster(?:\s+\d{4})?|"
    r"(?:\d{4}\s+)?(?:stereo|mono)\s+remaster(?:ed)?|"
    r"(?:super\s+)?deluxe(?:\s+(?:edition|version))?|"
    r"(?:expanded|special|anniversary|\d+th\s+anniversary)\s+(?:edition|version)|"
    r"album\s+version|single\s+version"
    r")\s*$",
    re.IGNORECASE,
)

_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class CanonicalIdentity:
    """Normalized identity for a song and transparency metadata on how it was derived."""

    track_key: str
    canonical_title: str
    canonical_artist: str
    stripped_edition_tag: bool


def _normalize_text(value: str) -> str:
    text = unicodedata.normalize("NFKC", value or "")
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = _WHITESPACE_RE.sub(" ", text).strip()
    return text


def clean_track_title(raw_title: str) -> tuple[str, bool]:
    """
    Conservatively strip remaster/edition packaging noise from a track title
    while preserving live, remix, acoustic, demo, instrumental, and cover variants.

    Returns (cleaned_title, was_modified).
    """
    normalized = _normalize_text(raw_title)
    if not normalized:
        return "", False

    working = normalized

    # Iteratively strip trailing dash noise if it doesn't carry a preserved variant keyword.
    while True:
        match = _DASH_NOISE_RE.search(working)
        if not match:
            break
        if PRESERVED_VARIANT_PATTERN.search(match.group(0)):
            break
        candidate = working[: match.start()].strip()
        if not candidate:
            break
        working = candidate

    # Strip safe bracketed/parenthetical noise (e.g. "(2011 Remaster)", "[Deluxe Edition]").
    def _replace_bracket(m: re.Match[str]) -> str:
        if PRESERVED_VARIANT_PATTERN.search(m.group(0)):
            return m.group(0)
        return ""

    working = _BRACKET_NOISE_RE.sub(_replace_bracket, working)
    working = _WHITESPACE_RE.sub(" ", working).strip(" -")

    if not working:
        working = normalized

    return working, (working != normalized)


def clean_artist_name(raw_artist: str) -> str:
    """Normalize primary artist display string for canonical matching."""
    return _normalize_text(raw_artist)


def build_canonical_identity(track_name: str, artist_name: str) -> CanonicalIdentity:
    """
    Produce a stable canonical track_key from (track_name, artist_name).
    Case-folds and strips remaster/edition noise while keeping musical variants distinct.
    """
    cleaned_title, modified = clean_track_title(track_name)
    cleaned_artist = clean_artist_name(artist_name)

    key_material = f"{cleaned_artist.casefold()}::{cleaned_title.casefold()}"
    digest = hashlib.sha1(key_material.encode("utf-8")).hexdigest()[:16]

    return CanonicalIdentity(
        track_key=f"trk_{digest}",
        canonical_title=cleaned_title,
        canonical_artist=cleaned_artist,
        stripped_edition_tag=modified,
    )


def extract_track_id(spotify_track_uri: str | None) -> str | None:
    """Extract the base-62 Spotify track ID from a spotify:track:<id> URI."""
    if not spotify_track_uri or not isinstance(spotify_track_uri, str):
        return None
    if not spotify_track_uri.startswith("spotify:track:"):
        return None
    track_id = spotify_track_uri.split(":")[-1].strip()
    return track_id or None


def is_qualified_play(ms_played: int | None, duration_ms: int | None = None) -> bool:
    """
    Determine whether a stream event represents an intentional listen.

    Standard rule: >= 30,000 ms (30 seconds).
    Exception: if known track duration < 60,000 ms, >= 50% of track duration counts.
    """
    played = max(0, int(ms_played or 0))
    if played >= 30_000:
        return True
    if duration_ms and duration_ms > 0 and duration_ms < 60_000:
        return played >= 0.5 * duration_ms
    return False


def is_skip_event(ms_played: int | None, skipped: bool | None, reason_end: str | None) -> bool:
    """Identify short skip events."""
    played = max(0, int(ms_played or 0))
    if played >= 30_000:
        return False
    return bool(skipped) or reason_end == "fwdbtn"


def categorize_platform(raw_platform: str | None) -> str:
    """Map raw Spotify platform strings into broad OS families (privacy-safe aggregation)."""
    if not raw_platform:
        return "Other"
    p = raw_platform.lower()
    if "ios" in p or "iphone" in p or "ipad" in p:
        return "iOS"
    if "os x" in p or "osx" in p or "macos" in p or "mac" in p:
        return "macOS"
    if "android" in p:
        return "Android"
    if "windows" in p or "win32" in p:
        return "Windows"
    if "web" in p or "browser" in p:
        return "Web"
    if "linux" in p:
        return "Linux"
    return "Other"
