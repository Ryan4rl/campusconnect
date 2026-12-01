/** Types mirroring the slice 2 (universities & membership) contract. */

import type { University } from "@/types/university";

export type MembershipRole = "student" | "university_admin";
export type MembershipStatus = "active" | "suspended";
export type JoinRequestStatus = "pending" | "approved" | "rejected";

export interface JoinRequest {
  id: string;
  university_id: string;
  status: JoinRequestStatus;
  student_email: string | null;
  message: string | null;
  created_at: string;
  reviewed_at: string | null;
}

export interface Membership {
  id: string;
  university: University;
  role: MembershipRole;
  status: MembershipStatus;
  student_verified: boolean;
  joined_at: string;
}

export interface JoinRequestPayload {
  student_email?: string;
  message?: string;
}
