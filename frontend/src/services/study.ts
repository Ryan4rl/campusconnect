/** Typed wrappers around study partner and group endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type {
  DecisionPayload,
  GroupJoinRequest,
  GroupMember,
  PartnerAd,
  PartnerAdCreatePayload,
  PartnerAdFilters,
  PartnerAdUpdatePayload,
  PartnerResponse,
  StudyGroup,
  StudyGroupCreatePayload,
  StudyGroupFilters,
  StudyGroupUpdatePayload,
  StudySession,
  StudySessionCreatePayload,
  StudySessionUpdatePayload,
} from "@/types/study";

const BASE = "/api/v1/study";

function adsQuery(university: string, filters: PartnerAdFilters = {}): string {
  const params = new URLSearchParams({ university });
  const { status, mode, course_id, q, limit, offset } = filters;
  if (status) params.set("status", status);
  if (mode) params.set("mode", mode);
  if (course_id) params.set("course_id", course_id);
  if (q) params.set("q", q);
  if (limit !== undefined) params.set("limit", String(limit));
  if (offset !== undefined) params.set("offset", String(offset));
  return params.toString();
}

function groupsQuery(university: string, filters: StudyGroupFilters = {}): string {
  const params = new URLSearchParams({ university });
  const { course_id, q, include_inactive, limit, offset } = filters;
  if (course_id) params.set("course_id", course_id);
  if (q) params.set("q", q);
  if (include_inactive) params.set("include_inactive", "true");
  if (limit !== undefined) params.set("limit", String(limit));
  if (offset !== undefined) params.set("offset", String(offset));
  return params.toString();
}

export function listPartnerAds(
  university: string,
  filters: PartnerAdFilters = {},
): Promise<Paginated<PartnerAd>> {
  return apiFetch<Paginated<PartnerAd>>(
    `${BASE}/partners?${adsQuery(university, filters)}`,
  );
}

export function createPartnerAd(
  accessToken: string,
  university: string,
  payload: PartnerAdCreatePayload,
): Promise<PartnerAd> {
  return apiFetch<PartnerAd>(`${BASE}/partners?${adsQuery(university)}`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function getPartnerAd(adId: string): Promise<PartnerAd> {
  return apiFetch<PartnerAd>(`${BASE}/partners/${adId}`);
}

export function updatePartnerAd(
  accessToken: string,
  adId: string,
  payload: PartnerAdUpdatePayload,
): Promise<PartnerAd> {
  return apiFetch<PartnerAd>(`${BASE}/partners/${adId}`, {
    method: "PATCH",
    token: accessToken,
    body: payload,
  });
}

export function listAdResponses(
  accessToken: string,
  adId: string,
): Promise<PartnerResponse[]> {
  return apiFetch<PartnerResponse[]>(`${BASE}/partners/${adId}/responses`, {
    token: accessToken,
  });
}

export function respondToAd(
  accessToken: string,
  adId: string,
  message?: string,
): Promise<PartnerResponse> {
  return apiFetch<PartnerResponse>(`${BASE}/partners/${adId}/responses`, {
    method: "POST",
    token: accessToken,
    body: { message },
  });
}

export function decideAdResponse(
  accessToken: string,
  adId: string,
  responseId: string,
  payload: DecisionPayload,
): Promise<PartnerResponse> {
  return apiFetch<PartnerResponse>(
    `${BASE}/partners/${adId}/responses/${responseId}`,
    { method: "PUT", token: accessToken, body: payload },
  );
}

export function listStudyGroups(
  university: string,
  filters: StudyGroupFilters = {},
): Promise<Paginated<StudyGroup>> {
  return apiFetch<Paginated<StudyGroup>>(
    `${BASE}/groups?${groupsQuery(university, filters)}`,
  );
}

export function createStudyGroup(
  accessToken: string,
  university: string,
  payload: StudyGroupCreatePayload,
): Promise<StudyGroup> {
  return apiFetch<StudyGroup>(`${BASE}/groups?${groupsQuery(university)}`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function getStudyGroup(groupId: string): Promise<StudyGroup> {
  return apiFetch<StudyGroup>(`${BASE}/groups/${groupId}`);
}

export function updateStudyGroup(
  accessToken: string,
  groupId: string,
  payload: StudyGroupUpdatePayload,
): Promise<StudyGroup> {
  return apiFetch<StudyGroup>(`${BASE}/groups/${groupId}`, {
    method: "PATCH",
    token: accessToken,
    body: payload,
  });
}

export function listGroupMembers(groupId: string): Promise<GroupMember[]> {
  return apiFetch<GroupMember[]>(`${BASE}/groups/${groupId}/members`);
}

export function requestGroupJoin(
  accessToken: string,
  groupId: string,
  message?: string,
): Promise<GroupJoinRequest> {
  return apiFetch<GroupJoinRequest>(`${BASE}/groups/${groupId}/join-requests`, {
    method: "POST",
    token: accessToken,
    body: { message },
  });
}

export function listGroupJoinRequests(
  accessToken: string,
  groupId: string,
): Promise<GroupJoinRequest[]> {
  return apiFetch<GroupJoinRequest[]>(`${BASE}/groups/${groupId}/join-requests`, {
    token: accessToken,
  });
}

export function decideGroupJoinRequest(
  accessToken: string,
  groupId: string,
  requestId: string,
  payload: DecisionPayload,
): Promise<GroupJoinRequest> {
  return apiFetch<GroupJoinRequest>(
    `${BASE}/groups/${groupId}/join-requests/${requestId}`,
    { method: "PUT", token: accessToken, body: payload },
  );
}

export function leaveGroup(accessToken: string, groupId: string): Promise<void> {
  return apiFetch<void>(`${BASE}/groups/${groupId}/members/me`, {
    method: "DELETE",
    token: accessToken,
  });
}

export function listStudySessions(
  groupId: string,
  limit = 20,
  offset = 0,
): Promise<Paginated<StudySession>> {
  return apiFetch<Paginated<StudySession>>(
    `${BASE}/groups/${groupId}/sessions?limit=${limit}&offset=${offset}`,
  );
}

export function createStudySession(
  accessToken: string,
  groupId: string,
  payload: StudySessionCreatePayload,
): Promise<StudySession> {
  return apiFetch<StudySession>(`${BASE}/groups/${groupId}/sessions`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function updateStudySession(
  accessToken: string,
  groupId: string,
  sessionId: string,
  payload: StudySessionUpdatePayload,
): Promise<StudySession> {
  return apiFetch<StudySession>(
    `${BASE}/groups/${groupId}/sessions/${sessionId}`,
    { method: "PATCH", token: accessToken, body: payload },
  );
}

export function deleteStudySession(
  accessToken: string,
  groupId: string,
  sessionId: string,
): Promise<void> {
  return apiFetch<void>(`${BASE}/groups/${groupId}/sessions/${sessionId}`, {
    method: "DELETE",
    token: accessToken,
  });
}
