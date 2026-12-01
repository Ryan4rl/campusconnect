/** Types mirroring the slice 5 (Study Partners & Groups) contract. */

import type { UserPublic } from "@/types/auth";

export type PartnerMode = "online" | "in_person" | "either";
export type PartnerAdStatus = "open" | "closed";
export type ResponseStatus = "pending" | "accepted" | "declined";
export type GroupRole = "owner" | "member";
export type GroupJoinStatus = "pending" | "approved" | "rejected";

export interface PartnerAd {
  id: string;
  university_id: string;
  author: UserPublic;
  course_id: string | null;
  topic: string;
  message: string | null;
  mode: PartnerMode;
  status: PartnerAdStatus;
  closed_at: string | null;
  response_count: number;
  created_at: string;
  updated_at: string;
}

export interface PartnerAdCreatePayload {
  course_id?: string;
  topic: string;
  message?: string;
  mode: PartnerMode;
}

export interface PartnerAdUpdatePayload {
  course_id?: string | null;
  topic?: string;
  message?: string;
  mode?: PartnerMode;
  status?: PartnerAdStatus;
}

export interface PartnerAdFilters {
  status?: PartnerAdStatus;
  mode?: PartnerMode;
  course_id?: string;
  q?: string;
  limit?: number;
  offset?: number;
}

export interface PartnerResponse {
  id: string;
  ad_id: string;
  responder: UserPublic;
  message: string | null;
  status: ResponseStatus;
  created_at: string;
}

export interface StudyGroup {
  id: string;
  university_id: string;
  course_id: string | null;
  name: string;
  description: string | null;
  capacity: number | null;
  member_count: number;
  is_active: boolean;
  created_at: string;
}

export interface StudyGroupCreatePayload {
  course_id?: string;
  name: string;
  description?: string;
  capacity?: number;
}

export interface StudyGroupUpdatePayload {
  course_id?: string | null;
  name?: string;
  description?: string;
  capacity?: number;
  is_active?: boolean;
}

export interface StudyGroupFilters {
  course_id?: string;
  q?: string;
  include_inactive?: boolean;
  limit?: number;
  offset?: number;
}

export interface GroupMember {
  user: UserPublic;
  role: GroupRole;
  joined_at: string;
}

export interface GroupJoinRequest {
  id: string;
  group_id: string;
  user: UserPublic;
  message: string | null;
  status: GroupJoinStatus;
  created_at: string;
  reviewed_at: string | null;
}

export interface DecisionPayload {
  accept: boolean;
}

export interface StudySession {
  id: string;
  group_id: string;
  title: string;
  description: string | null;
  /** ISO 8601 timestamp with a timezone offset. */
  starts_at: string;
  ends_at: string;
  location: string | null;
  created_at: string;
}

export interface StudySessionCreatePayload {
  title: string;
  description?: string;
  starts_at: string;
  ends_at: string;
  location?: string;
}

export interface StudySessionUpdatePayload {
  title?: string;
  description?: string;
  starts_at?: string;
  ends_at?: string;
  location?: string;
}
