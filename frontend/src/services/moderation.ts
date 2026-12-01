/** Typed wrappers around moderation endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type { Membership } from "@/types/membership";
import type { AuditLog, ModerationAction, ModerationActionType, Report, ReportStatus, ReportTargetType } from "@/types/moderation";

export function createReport(accessToken: string, university: string, payload: { target_type: ReportTargetType; target_id: string; reason: string }): Promise<Report> {
  return apiFetch<Report>(`/api/v1/reports?university=${university}`, { method: "POST", token: accessToken, body: payload });
}

export function listReports(accessToken: string, university: string, status?: ReportStatus, limit?: number, offset?: number): Promise<Paginated<Report>> {
  const params = new URLSearchParams({ university });
  if (status) params.set("status", status);
  if (limit !== undefined) params.set("limit", String(limit));
  if (offset !== undefined) params.set("offset", String(offset));
  return apiFetch<Paginated<Report>>(`/api/v1/admin/reports?${params.toString()}`, { token: accessToken });
}

export function resolveReport(accessToken: string, reportId: string, action: ModerationActionType, note?: string): Promise<ModerationAction> {
  return apiFetch<ModerationAction>(`/api/v1/admin/reports/${reportId}/resolve`, {
    method: "POST", token: accessToken, body: { action, note },
  });
}

export function suspendUser(accessToken: string, universityId: string, userId: string, reason?: string): Promise<Membership> {
  return apiFetch<Membership>(`/api/v1/admin/universities/${universityId}/users/${userId}/suspend`, {
    method: "POST", token: accessToken, body: { reason },
  });
}

export function listAuditLogs(accessToken: string, university: string): Promise<Paginated<AuditLog>> {
  return apiFetch<Paginated<AuditLog>>(`/api/v1/admin/audit-logs?university=${university}`, { token: accessToken });
}
