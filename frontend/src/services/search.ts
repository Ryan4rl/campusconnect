/** Typed wrapper around the search endpoint. */

import { apiFetch } from "@/lib/api";
import type { SearchResponse, SearchResultType } from "@/types/search";

export function searchAll(
  university: string, q: string, type?: SearchResultType, accessToken?: string,
): Promise<SearchResponse> {
  const params = new URLSearchParams({ university, q });
  if (type) params.set("type", type);
  return apiFetch<SearchResponse>(`/api/v1/search?${params.toString()}`, { token: accessToken });
}
