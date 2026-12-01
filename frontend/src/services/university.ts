/** Typed wrappers around university and campus endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type { Campus, CampusPayload, University, UniversityPayload } from "@/types/university";

const BASE = "/api/v1/universities";

export function listUniversities(
  limit = 20,
  offset = 0,
): Promise<Paginated<University>> {
  return apiFetch<Paginated<University>>(`${BASE}?limit=${limit}&offset=${offset}`);
}

export function getUniversity(slug: string): Promise<University> {
  return apiFetch<University>(`${BASE}/${slug}`);
}

export function listCampuses(slug: string): Promise<Campus[]> {
  return apiFetch<Campus[]>(`${BASE}/${slug}/campuses`);
}

export function createUniversity(
  accessToken: string,
  payload: UniversityPayload,
): Promise<University> {
  return apiFetch<University>(BASE, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function createCampus(
  accessToken: string,
  slug: string,
  payload: CampusPayload,
): Promise<Campus> {
  return apiFetch<Campus>(`${BASE}/${slug}/campuses`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}
