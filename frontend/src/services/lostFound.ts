/** Typed wrappers around lost-and-found endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type {
  DecisionPayload,
  LostItem,
  LostItemClaim,
  LostItemCreatePayload,
  LostItemFilters,
  LostItemImage,
  LostItemImageCreatePayload,
  LostItemUpdatePayload,
} from "@/types/lostFound";

const BASE = "/api/v1/lost-items";

function queryString(university: string, filters: LostItemFilters = {}): string {
  const params = new URLSearchParams({ university });
  const { kind, status, category, q, limit, offset } = filters;
  if (kind) params.set("kind", kind);
  if (status) params.set("status", status);
  if (category) params.set("category", category);
  if (q) params.set("q", q);
  if (limit !== undefined) params.set("limit", String(limit));
  if (offset !== undefined) params.set("offset", String(offset));
  return params.toString();
}

export function listLostItems(
  university: string,
  filters: LostItemFilters = {},
): Promise<Paginated<LostItem>> {
  return apiFetch<Paginated<LostItem>>(
    `${BASE}?${queryString(university, filters)}`,
  );
}

export function createLostItem(
  accessToken: string,
  university: string,
  payload: LostItemCreatePayload,
): Promise<LostItem> {
  return apiFetch<LostItem>(`${BASE}?${queryString(university)}`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function getLostItem(itemId: string): Promise<LostItem> {
  return apiFetch<LostItem>(`${BASE}/${itemId}`);
}

export function updateLostItem(
  accessToken: string,
  itemId: string,
  payload: LostItemUpdatePayload,
): Promise<LostItem> {
  return apiFetch<LostItem>(`${BASE}/${itemId}`, {
    method: "PATCH",
    token: accessToken,
    body: payload,
  });
}

export function addLostItemImage(
  accessToken: string,
  itemId: string,
  payload: LostItemImageCreatePayload,
): Promise<LostItemImage> {
  return apiFetch<LostItemImage>(`${BASE}/${itemId}/images`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function deleteLostItemImage(
  accessToken: string,
  itemId: string,
  imageId: string,
): Promise<void> {
  return apiFetch<void>(`${BASE}/${itemId}/images/${imageId}`, {
    method: "DELETE",
    token: accessToken,
  });
}

export function listClaims(
  accessToken: string,
  itemId: string,
): Promise<LostItemClaim[]> {
  return apiFetch<LostItemClaim[]>(`${BASE}/${itemId}/claims`, {
    token: accessToken,
  });
}

export function createClaim(
  accessToken: string,
  itemId: string,
  message?: string,
): Promise<LostItemClaim> {
  return apiFetch<LostItemClaim>(`${BASE}/${itemId}/claims`, {
    method: "POST",
    token: accessToken,
    body: { message },
  });
}

export function decideClaim(
  accessToken: string,
  itemId: string,
  claimId: string,
  payload: DecisionPayload,
): Promise<LostItemClaim> {
  return apiFetch<LostItemClaim>(`${BASE}/${itemId}/claims/${claimId}`, {
    method: "PUT",
    token: accessToken,
    body: payload,
  });
}

export function resolveLostItem(
  accessToken: string,
  itemId: string,
): Promise<LostItem> {
  return apiFetch<LostItem>(`${BASE}/${itemId}/resolve`, {
    method: "POST",
    token: accessToken,
  });
}
