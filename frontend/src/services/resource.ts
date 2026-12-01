/** Typed wrappers around learning resource endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type {
  Resource,
  ResourceCreatePayload,
  ResourceDownload,
  ResourceFilters,
  ResourceUpdatePayload,
} from "@/types/resource";

const BASE = "/api/v1";

function queryString(university: string, filters: ResourceFilters = {}): string {
  const params = new URLSearchParams({ university });
  const { course_id, subject_id, tag_id, q, limit, offset } = filters;
  if (course_id) params.set("course_id", course_id);
  if (subject_id) params.set("subject_id", subject_id);
  if (tag_id) params.set("tag_id", tag_id);
  if (q) params.set("q", q);
  if (limit !== undefined) params.set("limit", String(limit));
  if (offset !== undefined) params.set("offset", String(offset));
  return params.toString();
}

export function listResources(
  university: string,
  filters: ResourceFilters = {},
  accessToken?: string,
): Promise<Paginated<Resource>> {
  return apiFetch<Paginated<Resource>>(
    `${BASE}/resources?${queryString(university, filters)}`,
    accessToken ? { token: accessToken } : undefined,
  );
}

export function createResource(
  accessToken: string,
  university: string,
  payload: ResourceCreatePayload,
): Promise<Resource> {
  return apiFetch<Resource>(`${BASE}/resources?${queryString(university)}`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function getResource(resourceId: string, accessToken?: string): Promise<Resource> {
  return apiFetch<Resource>(`${BASE}/resources/${resourceId}`,
    accessToken ? { token: accessToken } : undefined);
}

export function updateResource(
  accessToken: string,
  resourceId: string,
  payload: ResourceUpdatePayload,
): Promise<Resource> {
  return apiFetch<Resource>(`${BASE}/resources/${resourceId}`, {
    method: "PATCH",
    token: accessToken,
    body: payload,
  });
}

export function deleteResource(accessToken: string, resourceId: string): Promise<void> {
  return apiFetch<void>(`${BASE}/resources/${resourceId}`, {
    method: "DELETE",
    token: accessToken,
  });
}

export function downloadResource(
  accessToken: string,
  resourceId: string,
): Promise<ResourceDownload> {
  return apiFetch<ResourceDownload>(`${BASE}/resources/${resourceId}/download`, {
    token: accessToken,
  });
}

export function bookmarkResource(accessToken: string, resourceId: string): Promise<void> {
  return apiFetch<void>(`${BASE}/resources/${resourceId}/bookmark`, {
    method: "PUT",
    token: accessToken,
  });
}

export function unbookmarkResource(accessToken: string, resourceId: string): Promise<void> {
  return apiFetch<void>(`${BASE}/resources/${resourceId}/bookmark`, {
    method: "DELETE",
    token: accessToken,
  });
}

export function rateResource(
  accessToken: string,
  resourceId: string,
  score: number,
): Promise<void> {
  return apiFetch<void>(`${BASE}/resources/${resourceId}/rating`, {
    method: "PUT",
    token: accessToken,
    body: { score },
  });
}

export function unrateResource(accessToken: string, resourceId: string): Promise<void> {
  return apiFetch<void>(`${BASE}/resources/${resourceId}/rating`, {
    method: "DELETE",
    token: accessToken,
  });
}

export function listMyBookmarks(
  accessToken: string,
  limit = 20,
  offset = 0,
): Promise<Paginated<Resource>> {
  return apiFetch<Paginated<Resource>>(
    `${BASE}/users/me/bookmarks?limit=${limit}&offset=${offset}`,
    { token: accessToken },
  );
}
