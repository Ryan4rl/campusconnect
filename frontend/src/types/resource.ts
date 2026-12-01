/** Types mirroring the slice 4 (Learning Resources) contract. */

import type { UserPublic } from "@/types/auth";
import type { Tag } from "@/types/catalog";

export type ResourceKind = "link" | "text";

export interface Resource {
  id: string;
  university_id: string;
  author: UserPublic;
  course_id: string;
  subject_id: string | null;
  title: string;
  description: string | null;
  kind: ResourceKind;
  url: string | null;
  content: string | null;
  download_count: number;
  /** Computed server-side from all ratings in this university. */
  rating_avg: number | null;
  rating_count: number;
  /** Computed relative to the authenticated viewer; false when anonymous. */
  is_bookmarked: boolean;
  my_rating: number | null;
  tags: Tag[];
  created_at: string;
  updated_at: string;
}

export interface ResourceCreatePayload {
  course_id: string;
  subject_id?: string;
  title: string;
  description?: string;
  kind: ResourceKind;
  /** Required for `link`; must be an http(s) address. */
  url?: string;
  /** Required for `text`. */
  content?: string;
  /** Tag ids must belong to the same university; at most 10. */
  tag_ids?: string[];
}

export interface ResourceUpdatePayload {
  course_id?: string;
  subject_id?: string | null;
  title?: string;
  description?: string;
  kind?: ResourceKind;
  url?: string;
  content?: string;
  tag_ids?: string[];
}

export interface ResourceDownload {
  id: string;
  kind: ResourceKind;
  url: string | null;
  content: string | null;
  download_count: number;
}

export interface ResourceFilters {
  course_id?: string;
  subject_id?: string;
  tag_id?: string;
  q?: string;
  limit?: number;
  offset?: number;
}
