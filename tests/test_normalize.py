"""Unit tests for conservative canonical track matching and play-quality rules."""

from src.pipeline.normalize import (
    build_canonical_identity,
    categorize_platform,
    clean_track_title,
    extract_track_id,
    is_qualified_play,
    is_skip_event,
)


def test_merges_equivalent_remaster_and_edition_releases() -> None:
    base = build_canonical_identity("Midnight Signal", "Aurora Synth")
    remaster_dash = build_canonical_identity("Midnight Signal - 2011 Remaster", "Aurora Synth")
    remaster_paren = build_canonical_identity("Midnight Signal (Remastered 2018)", "Aurora Synth")
    deluxe = build_canonical_identity("Midnight Signal [Deluxe Edition]", "Aurora Synth")
    single_ver = build_canonical_identity("Midnight Signal - Single Version", "Aurora Synth")

    assert base.track_key == remaster_dash.track_key
    assert base.track_key == remaster_paren.track_key
    assert base.track_key == deluxe.track_key
    assert base.track_key == single_ver.track_key
    assert remaster_dash.stripped_edition_tag is True
    assert base.stripped_edition_tag is False


def test_preserves_live_remix_acoustic_demo_and_instrumental_variants() -> None:
    studio = build_canonical_identity("Midnight Signal", "Aurora Synth")
    live = build_canonical_identity("Midnight Signal - Live at Royal Hall", "Aurora Synth")
    acoustic = build_canonical_identity("Midnight Signal (Acoustic)", "Aurora Synth")
    remix = build_canonical_identity("Midnight Signal - Starlight Remix", "Aurora Synth")
    demo = build_canonical_identity("Midnight Signal (Demo)", "Aurora Synth")
    instrumental = build_canonical_identity("Midnight Signal (Instrumental)", "Aurora Synth")

    keys = {
        studio.track_key,
        live.track_key,
        acoustic.track_key,
        remix.track_key,
        demo.track_key,
        instrumental.track_key,
    }
    assert len(keys) == 6


def test_preserves_live_even_when_remastered() -> None:
    live_plain = build_canonical_identity("Midnight Signal - Live", "Aurora Synth")
    live_remastered = build_canonical_identity(
        "Midnight Signal - Live - 2019 Remaster", "Aurora Synth"
    )
    studio = build_canonical_identity("Midnight Signal", "Aurora Synth")

    cleaned, modified = clean_track_title("Midnight Signal - Live - 2019 Remaster")
    assert "Live" in cleaned
    assert modified is True
    assert live_remastered.track_key == live_plain.track_key
    assert live_remastered.track_key != studio.track_key


def test_qualified_play_and_skip_logic() -> None:
    assert is_qualified_play(30_000) is True
    assert is_qualified_play(29_999) is False
    # Short interlude track (40s duration, 25s played >= 50%)
    assert is_qualified_play(25_000, duration_ms=40_000) is True
    assert is_qualified_play(10_000, duration_ms=40_000) is False

    assert is_skip_event(2_000, True, "fwdbtn") is True
    assert is_skip_event(45_000, True, "fwdbtn") is False


def test_extract_track_id_and_platform_categories() -> None:
    assert extract_track_id("spotify:track:abc123XYZ") == "abc123XYZ"
    assert extract_track_id("spotify:episode:abc123") is None
    assert extract_track_id(None) is None

    assert categorize_platform("iOS 17.4 (iPhone15,2)") == "iOS"
    assert categorize_platform("OS X 14.5 [arm64]") == "macOS"
    assert categorize_platform("web_player osx") == "macOS"
    assert categorize_platform("Android OS 14") == "Android"
