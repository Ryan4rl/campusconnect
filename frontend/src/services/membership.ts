/** Typed wrappers around membership endpoints. */

import { apiFetch } from "@/lib/api";
import type {
  JoinRequest,
  JoinRequestPayload,
  Membership,
} from "@/types/membership";

export function applyToJoin(
  accessToken: string,
  slug: string,
  payload: JoinRequestPayload,
): Promise<JoinRequest> {
  return apiFetch<JoinRequest>(`/api/v1/universities/${slug}/join-requests`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function listMyMemberships(accessToken: string): Promise<Membership[]> {
  return apiFetch<Membership[]>("/api/v1/users/me/memberships", { token: accessToken });
}

function reviewRequest(
  accessToken: string,
  universityId: string,
  requestId: string,
  decision: "approve" | "reject",
): Promise<JoinRequest> {
  return apiFetch<JoinRequest>(
    `/api/v1/admin/universities/${universityId}/join-requests/${requestId}/${decision}`,
    { method: "POST", token: accessToken },
  );
}

export function approveJoinRequest(
  accessToken: string,
  universityId: string,
  requestId: string,
): Promise<JoinRequest> {
  return reviewRequest(accessToken, universityId, requestId, "approve");
}

export function rejectJoinRequest(
  accessToken: string,
  universityId: string,
  requestId: string,
): Promise<JoinRequest> {
  return reviewRequest(accessToken, universityId, requestId, "reject");
}
