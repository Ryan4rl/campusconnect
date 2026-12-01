/** Types mirroring the slice 13 (Moderation & Admin) contract. */

import type { UserPublic } from "@/types/auth";

export type ReportTargetType = "resource" | "lost_item" | "service_listing" | "message" | "announcement";
export type ReportStatus = "open" | "resolved" | "dismissed";
export type ModerationActionType = "dismiss" | "remove_content" | "suspend_user";

export interface Report {
  id: string;
  university_id: string;
  reporter: UserPublic;
  target_type: ReportTargetType;
  target_id: string;
  reason: string;
  status: ReportStatus;
  created_at: string;
}

export interface ModerationAction {
  id: string;
  report_id: string | null;
  university_id: string;
  moderator_id: string;
  action: ModerationActionType;
  note: string | null;
  created_at: string;
}

export interface AuditLog {
  id: string;
  university_id: string | null;
  actor_id: string;
  action: string;
  target_type: string | null;
  target_id: string | null;
  detail: string | null;
  occurred_at: string;
  created_at: string;
}
