/** Typed wrappers around student-service endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type {
  DecisionPayload,
  ServiceCategory,
  ServiceCategoryCreatePayload,
  ServiceListing,
  ServiceListingCreatePayload,
  ServiceListingFilters,
  ServiceListingUpdatePayload,
  ServiceRequest,
} from "@/types/service";

const CATEGORIES = "/api/v1/service-categories";
const BASE = "/api/v1/services";

function queryString(university: string, filters: ServiceListingFilters = {}): string {
  const params = new URLSearchParams({ university });
  const { category_id, status, q, limit, offset } = filters;
  if (category_id) params.set("category_id", category_id);
  if (status) params.set("status", status);
  if (q) params.set("q", q);
  if (limit !== undefined) params.set("limit", String(limit));
  if (offset !== undefined) params.set("offset", String(offset));
  return params.toString();
}

export function listServiceCategories(university: string): Promise<ServiceCategory[]> {
  return apiFetch<ServiceCategory[]>(`${CATEGORIES}?university=${university}`);
}

export function createServiceCategory(
  accessToken: string,
  university: string,
  payload: ServiceCategoryCreatePayload,
): Promise<ServiceCategory> {
  return apiFetch<ServiceCategory>(`${CATEGORIES}?university=${university}`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function listServices(
  university: string,
  filters: ServiceListingFilters = {},
): Promise<Paginated<ServiceListing>> {
  return apiFetch<Paginated<ServiceListing>>(`${BASE}?${queryString(university, filters)}`);
}

export function createService(
  accessToken: string,
  university: string,
  payload: ServiceListingCreatePayload,
): Promise<ServiceListing> {
  return apiFetch<ServiceListing>(`${BASE}?${queryString(university)}`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function getService(listingId: string): Promise<ServiceListing> {
  return apiFetch<ServiceListing>(`${BASE}/${listingId}`);
}

export function updateService(
  accessToken: string,
  listingId: string,
  payload: ServiceListingUpdatePayload,
): Promise<ServiceListing> {
  return apiFetch<ServiceListing>(`${BASE}/${listingId}`, {
    method: "PATCH",
    token: accessToken,
    body: payload,
  });
}

export function listServiceRequests(
  accessToken: string,
  listingId: string,
): Promise<ServiceRequest[]> {
  return apiFetch<ServiceRequest[]>(`${BASE}/${listingId}/requests`, { token: accessToken });
}

export function createServiceRequest(
  accessToken: string,
  listingId: string,
  message?: string,
): Promise<ServiceRequest> {
  return apiFetch<ServiceRequest>(`${BASE}/${listingId}/requests`, {
    method: "POST",
    token: accessToken,
    body: { message },
  });
}

export function decideServiceRequest(
  accessToken: string,
  listingId: string,
  requestId: string,
  payload: DecisionPayload,
): Promise<ServiceRequest> {
  return apiFetch<ServiceRequest>(`${BASE}/${listingId}/requests/${requestId}`, {
    method: "PUT",
    token: accessToken,
    body: payload,
  });
}

export function listMyServices(accessToken: string): Promise<Paginated<ServiceListing>> {
  return apiFetch<Paginated<ServiceListing>>("/api/v1/users/me/services", {
    token: accessToken,
  });
}

export function listMyServiceRequests(accessToken: string): Promise<Paginated<ServiceRequest>> {
  return apiFetch<Paginated<ServiceRequest>>("/api/v1/users/me/service-requests", {
    token: accessToken,
  });
}
