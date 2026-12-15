export interface YearPlayCount {
  year: number;
  plays: number;
}

export interface DatasetSummary {
  dataset_min_ts: string | null;
  dataset_max_ts: string | null;
  reference_date: string | null;
  min_year: number;
  max_year: number;
  music_events_ingested: number;
  excluded_non_music: number;
  excluded_incognito: number;
  unique_raw_uris: number;
  canonical_tracks_count: number;
  total_qualified_plays: number;
  total_hours_played: number;
  saved_tracks_count: number;
  saved_tracks_matched: number;
  unique_artists: number;
  yearly_plays: YearPlayCount[];
}

export interface EraCount {
  year: number;
  count: number;
}

export type ArchetypeKey =
  | "former_obsession"
  | "saved_neglected"
  | "slow_fade"
  | "deep_cut";

export type SortOption = "score" | "plays" | "dormancy" | "peak_90d" | "minutes";

export interface ForgottenTrackItem {
  track_key: string;
  track_name: string;
  artist_name: string;
  album_name: string;
  primary_track_uri: string;
  primary_track_id: string;
  spotify_url: string;
  variant_count: number;
  match_type: string;
  is_saved: boolean;
  added_at: string | null;
  release_year: number | null;
  duration_ms: number | null;
  explicit: boolean;
  total_events: number;
  qualified_plays: number;
  skip_count: number;
  total_ms_played: number;
  total_minutes_played: number;
  completion_rate: number;
  first_played_at: string;
  last_played_at: string;
  dormancy_days: number;
  dormancy_label: string;
  peak_year: number;
  peak_month: string;
  peak_90d_plays: number;
  active_years: number;
  sparkline_years: number[];
  archetype: ArchetypeKey;
  archetype_label: string;
  score: number;
  affinity_score: number;
  dormancy_score: number;
  reason_summary: string;
}

export interface ForgottenListResponse {
  reference_date: string | null;
  min_year: number;
  max_year: number;
  total_matches: number;
  era_cadence: EraCount[];
  archetype_counts: Record<string, number>;
  items: ForgottenTrackItem[];
}

export interface MergedVariant {
  uri: string;
  track_id: string;
  track_name: string;
  album_name: string;
  events: number;
  qualified_plays: number;
  is_saved: boolean;
}

export interface MonthlyStat {
  year_month: string;
  qualified_plays: number;
  total_events: number;
  skip_count: number;
  total_ms_played: number;
}

export interface ArtistSibling {
  track_key: string;
  track_name: string;
  album_name: string;
  primary_track_id: string;
  spotify_url: string;
  qualified_plays: number;
  last_played_at: string;
  dormancy_days: number;
  dormancy_label: string;
  peak_year: number;
}

export interface TrackDetailResponse {
  track_key: string;
  canonical_title: string;
  canonical_artist: string;
  track_name: string;
  artist_name: string;
  album_name: string;
  primary_track_uri: string;
  primary_track_id: string;
  spotify_url: string;
  merged_variants: MergedVariant[];
  variant_count: number;
  match_type: string;
  is_saved: boolean;
  added_at: string | null;
  release_date: string | null;
  release_year: number | null;
  duration_ms: number | null;
  explicit: boolean;
  total_events: number;
  qualified_plays: number;
  skip_count: number;
  total_ms_played: number;
  total_minutes_played: number;
  duration_label: string;
  completion_rate: number;
  first_played_at: string;
  last_played_at: string;
  dormancy_days: number;
  dormancy_label: string;
  peak_year: number;
  peak_month: string;
  peak_90d_plays: number;
  active_years: number;
  sparkline_years: number[];
  platforms: Record<string, number>;
  archetype: ArchetypeKey;
  archetype_label: string;
  score: number;
  affinity_score: number;
  dormancy_score: number;
  monthly_history: MonthlyStat[];
  artist_siblings: ArtistSibling[];
}

export interface ForgottenQueryParams {
  min_dormancy_days: number;
  min_plays: number;
  saved_only: boolean;
  peak_year: number | null;
  archetype: ArchetypeKey | null;
  search: string;
  sort_by: SortOption;
  limit: number;
  offset: number;
}
