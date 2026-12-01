/** Typed wrappers around notification endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type { Notification, NotificationPreferences } from "@/types/notification";

const BASE = "/api/v1/notifications";

export function listNotifications(accessToken: string, unreadOnly = false): Promise<Paginated<Notification>> {
  const q = unreadOnly ? "?unread_only=true" : "";
  return apiFetch<Paginated<Notification>>(`${BASE}${q}`, { token: accessToken });
}

export function markNotificationRead(accessToken: string, id: string): Promise<Notification> {
  return apiFetch<Notification>(`${BASE}/${id}/read`, { method: "POST", token: accessToken });
}

export function markAllNotificationsRead(accessToken: string): Promise<{ updated: number }> {
  return apiFetch<{ updated: number }>(`${BASE}/read-all`, { method: "POST", token: accessToken });
}

export function getNotificationPreferences(accessToken: string): Promise<NotificationPreferences> {
  return apiFetch<NotificationPreferences>("/api/v1/users/me/notification-preferences", { token: accessToken });
}

export function updateNotificationPreferences(accessToken: string, payload: Partial<NotificationPreferences>): Promise<NotificationPreferences> {
  return apiFetch<NotificationPreferences>("/api/v1/users/me/notification-preferences", {
    method: "PATCH", token: accessToken, body: payload,
  });
}
