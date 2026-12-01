/** Typed wrappers around announcement endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type { Announcement, AnnouncementCreatePayload, AnnouncementUpdatePayload } from "@/types/announcement";

const BASE = "/api/v1/announcements";

export function listAnnouncements(university: string, accessToken?: string): Promise<Paginated<Announcement>> {
  return apiFetch<Paginated<Announcement>>(`${BASE}?university=${university}`, { token: accessToken });
}

export function createAnnouncement(accessToken: string, university: string, payload: AnnouncementCreatePayload): Promise<Announcement> {
  return apiFetch<Announcement>(`${BASE}?university=${university}`, { method: "POST", token: accessToken, body: payload });
}

export function getAnnouncement(id: string, accessToken?: string): Promise<Announcement> {
  return apiFetch<Announcement>(`${BASE}/${id}`, { token: accessToken });
}

export function updateAnnouncement(accessToken: string, id: string, payload: AnnouncementUpdatePayload): Promise<Announcement> {
  return apiFetch<Announcement>(`${BASE}/${id}`, { method: "PATCH", token: accessToken, body: payload });
}

export function deleteAnnouncement(accessToken: string, id: string): Promise<void> {
  return apiFetch<void>(`${BASE}/${id}`, { method: "DELETE", token: accessToken });
}

export function markAnnouncementRead(accessToken: string, id: string): Promise<Announcement> {
  return apiFetch<Announcement>(`${BASE}/${id}/read`, { method: "POST", token: accessToken });
}
