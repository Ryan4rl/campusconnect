/** Types mirroring the slice 11 (Media & Files) contract. */

import type { UserPublic } from "@/types/auth";

export interface MediaAsset {
  id: string;
  owner: UserPublic;
  university_id: string | null;
  filename: string;
  url: string;
  content_type: string;
  size_bytes: number | null;
  alt_text: string | null;
  created_at: string;
}

export interface MediaUploadPayload {
  filename: string;
  /** External http(s) URL; signed-upload flow arrives with a storage provider. */
  url: string;
  content_type: string;
  size_bytes?: number;
  alt_text?: string;
  university_id?: string;
}
