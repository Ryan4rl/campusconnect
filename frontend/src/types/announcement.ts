/** Types mirroring the slice 9 (Announcements) contract. */

import type { UserPublic } from "@/types/auth";

export type AnnouncementAudience = "all" | "students" | "admins";

export interface Announcement {
  id: string;
  university_id: string;
  author: UserPublic;
  title: string;
  body: string;
  audience: AnnouncementAudience;
  pinned: boolean;
  expires_at: string | null;
  is_read: boolean;
  created_at: string;
  updated_at: string;
}

export interface AnnouncementCreatePayload {
  title: string;
  body: string;
  audience?: AnnouncementAudience;
  pinned?: boolean;
  expires_at?: string;
}

export interface AnnouncementUpdatePayload {
  title?: string;
  body?: string;
  audience?: AnnouncementAudience;
  pinned?: boolean;
  expires_at?: string;
}
