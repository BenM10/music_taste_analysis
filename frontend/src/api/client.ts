import type {
  DatasetSummary,
  ForgottenListResponse,
  ForgottenQueryParams,
  TrackDetailResponse,
} from "../types/music";

async function fetchJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(url, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal,
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody.detail) detail = errBody.detail;
    } catch {
      // Ignore parse error on non-JSON error body
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

export function fetchSummary(signal?: AbortSignal): Promise<DatasetSummary> {
  return fetchJson<DatasetSummary>("/api/summary", signal);
}

export function fetchForgottenTracks(
  params: ForgottenQueryParams,
  signal?: AbortSignal
): Promise<ForgottenListResponse> {
  const qs = new URLSearchParams({
    min_dormancy_days: String(params.min_dormancy_days),
    min_plays: String(params.min_plays),
    saved_only: String(params.saved_only),
    sort_by: params.sort_by,
    limit: String(params.limit),
    offset: String(params.offset),
  });
  if (params.peak_year !== null) {
    qs.set("peak_year", String(params.peak_year));
  }
  if (params.archetype !== null) {
    qs.set("archetype", params.archetype);
  }
  if (params.search.trim().length > 0) {
    qs.set("search", params.search.trim());
  }

  return fetchJson<ForgottenListResponse>(`/api/forgotten?${qs.toString()}`, signal);
}

export function fetchTrackDetail(
  trackKey: string,
  minDormancyDays: number,
  signal?: AbortSignal
): Promise<TrackDetailResponse> {
  const qs = new URLSearchParams({
    min_dormancy_days: String(minDormancyDays),
  });
  return fetchJson<TrackDetailResponse>(
    `/api/tracks/${encodeURIComponent(trackKey)}?${qs.toString()}`,
    signal
  );
}
