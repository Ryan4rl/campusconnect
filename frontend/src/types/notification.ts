/** Types mirroring the slice 10 (Notifications) contract. */

export type NotificationType = "message" | "announcement" | "service_request" | "system";

export interface Notification {
  id: string;
  type: NotificationType;
  title: string;
  body: string | null;
  reference_id: string | null;
  read_at: string | null;
  created_at: string;
}

export interface NotificationPreferences {
  messages_enabled: boolean;
  announcements_enabled: boolean;
  service_requests_enabled: boolean;
}
