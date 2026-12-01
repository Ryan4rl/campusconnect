/** Types mirroring the slice 6 (Lost & Found) contract. */

import type { UserPublic } from "@/types/auth";

export type LostItemKind = "lost" | "found";
export type LostItemStatus = "open" | "resolved" | "closed";
export type ClaimStatus = "pending" | "accepted" | "rejected";

export interface LostItemImage {
  id: string;
  url: string;
  caption: string | null;
  position: number;
  created_at: string;
}

export interface LostItem {
  id: string;
  university_id: string;
  reporter: UserPublic;
  kind: LostItemKind;
  status: LostItemStatus;
  title: string;
  description: string | null;
  category: string;
  location: string;
  /** ISO 8601 timestamp with a timezone offset. */
  occurred_at: string;
  resolved_at: string | null;
  claim_count: number;
  images: LostItemImage[];
  created_at: string;
  updated_at: string;
}

export interface LostItemCreatePayload {
  kind: LostItemKind;
  title: string;
  description?: string;
  category: string;
  location: string;
  occurred_at: string;
}

export interface LostItemUpdatePayload {
  title?: string;
  description?: string;
  category?: string;
  location?: string;
  occurred_at?: string;
  /** Use the claim decision to resolve; `resolved` is rejected here. */
  status?: "open" | "closed";
}

export interface LostItemFilters {
  kind?: LostItemKind;
  status?: LostItemStatus;
  category?: string;
  q?: string;
  limit?: number;
  offset?: number;
}

export interface LostItemImageCreatePayload {
  /** External http(s) link; uploads arrive with the media slice. */
  url: string;
  caption?: string;
}

export interface LostItemClaim {
  id: string;
  item_id: string;
  claimant: UserPublic;
  message: string | null;
  status: ClaimStatus;
  created_at: string;
  reviewed_at: string | null;
}

export interface DecisionPayload {
  accept: boolean;
}
