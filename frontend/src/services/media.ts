/** Typed wrappers around media endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type { MediaAsset, MediaUploadPayload } from "@/types/media";

export function registerUpload(accessToken: string, payload: MediaUploadPayload): Promise<MediaAsset> {
  return apiFetch<MediaAsset>("/api/v1/uploads", { method: "POST", token: accessToken, body: payload });
}

export function getMediaAsset(id: string): Promise<MediaAsset> {
  return apiFetch<MediaAsset>(`/api/v1/media/${id}`);
}

export function deleteMediaAsset(accessToken: string, id: string): Promise<void> {
  return apiFetch<void>(`/api/v1/media/${id}`, { method: "DELETE", token: accessToken });
}

export function listMyMedia(accessToken: string): Promise<Paginated<MediaAsset>> {
  return apiFetch<Paginated<MediaAsset>>("/api/v1/users/me/media", { token: accessToken });
}
