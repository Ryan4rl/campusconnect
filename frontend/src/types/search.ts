/** Types mirroring the slice 12 (Search & Discovery) contract. */

export type SearchResultType = "resources" | "groups" | "lost" | "services";

export interface SearchResult {
  type: SearchResultType;
  id: string;
  university_id: string;
  title: string;
  snippet: string | null;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
  total: number;
  limit: number;
  offset: number;
}
