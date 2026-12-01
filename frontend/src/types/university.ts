/** Types mirroring the slice 2 (universities & membership) contract. */

export interface University {
  id: string;
  name: string;
  slug: string;
  short_name: string | null;
  email_domain: string | null;
  created_at: string;
}

export interface UniversityPayload {
  name: string;
  slug?: string;
  short_name?: string;
  email_domain?: string;
}

export interface Campus {
  id: string;
  university_id: string;
  name: string;
  city: string | null;
  created_at: string;
}

export interface CampusPayload {
  name: string;
  city?: string;
}
