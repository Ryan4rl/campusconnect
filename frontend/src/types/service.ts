/** Types mirroring the slice 7 (Student Services) contract. */

import type { UserPublic } from "@/types/auth";

export type ServiceListingStatus = "active" | "paused" | "closed";
export type ServiceRequestStatus = "pending" | "accepted" | "rejected";

export interface ServiceCategory {
  id: string;
  university_id: string;
  name: string;
  slug: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ServiceCategoryCreatePayload {
  name: string;
  slug?: string;
  description?: string;
}

export interface ServiceListing {
  id: string;
  university_id: string;
  provider: UserPublic;
  category: ServiceCategory;
  title: string;
  description: string;
  /** Free-form price, e.g. "500 per hour"; no payments in this slice. */
  price_text: string | null;
  location: string | null;
  status: ServiceListingStatus;
  request_count: number;
  created_at: string;
  updated_at: string;
}

export interface ServiceListingCreatePayload {
  category_id: string;
  title: string;
  description: string;
  price_text?: string;
  location?: string;
}

export interface ServiceListingUpdatePayload {
  category_id?: string;
  title?: string;
  description?: string;
  price_text?: string;
  location?: string;
  status?: ServiceListingStatus;
}

export interface ServiceListingFilters {
  category_id?: string;
  status?: ServiceListingStatus;
  q?: string;
  limit?: number;
  offset?: number;
}

export interface ServiceRequest {
  id: string;
  listing_id: string;
  requester: UserPublic;
  message: string | null;
  status: ServiceRequestStatus;
  created_at: string;
  reviewed_at: string | null;
}

export interface DecisionPayload {
  accept: boolean;
}
