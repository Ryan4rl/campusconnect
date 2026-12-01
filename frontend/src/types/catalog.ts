/** Types mirroring the slice 3 (Academic Catalog) contract. */

export interface Faculty {
  id: string;
  university_id: string;
  name: string;
  code: string;
  description: string | null;
  created_at: string;
}

export interface FacultyPayload {
  name: string;
  code: string;
  description?: string;
}

export interface Course {
  id: string;
  university_id: string;
  faculty_id: string;
  code: string;
  title: string;
  description: string | null;
  credits: number | null;
  is_active: boolean;
  created_at: string;
}

export interface CoursePayload {
  faculty_id: string;
  code: string;
  title: string;
  description?: string;
  credits?: number;
}

export interface Subject {
  id: string;
  course_id: string;
  name: string;
  code: string | null;
  description: string | null;
  created_at: string;
}

export interface SubjectPayload {
  name: string;
  code?: string;
  description?: string;
}

export interface Tag {
  id: string;
  university_id: string;
  name: string;
  slug: string;
  created_at: string;
}

export interface TagPayload {
  name: string;
  slug?: string;
}
