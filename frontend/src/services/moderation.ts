/** Typed wrappers around moderation endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type { AuditLog, ModerationAction, ModerationActionType, Report, ReportTargetType } from "@/types/moderation";

export function createReport(accessToken: string, university: string, payload: { target_type: ReportTargetType; target_id: string; reason: string }): Promise<Report> {
  return apiFetch<Report>(`/api/v1/reports?university=${university}`, { method: "POST", token: accessToken, body: payload });
}

export function listReports(accessToken: string, university: string): Promise<Paginated<Report>> {
  return apiFetch<Paginated<Report>>(`/api/v1/admin/reports?university=${university}`, { token: accessToken });
}

export function resolveReport(accessToken: string, reportId: string, action: ModerationActionType, note?: string): Promise<ModerationAction> {
  return apiFetch<ModerationAction>(`/api/v1/admin/reports/${reportId}/resolve`, {
    method: "POST", token: accessToken, body: { action, note },
  });
}

export function suspendUser(accessToken: string, universityId: string, userId: string, reason?: string): Promise<unknown> {
  return apiFetch(`/api/v1/admin/universities/${universityId}/users/${userId}/suspend`, {
    method: "POST", token: accessToken, body: { reason },
  });
}

export function listAuditLogs(accessToken: string, university: string): Promise<Paginated<AuditLog>> {
  return apiFetch<Paginated<AuditLog>>(`/api/v1/admin/audit-logs?university=${university}`, { token: accessToken });
}
