/** Typed wrappers around academic catalog endpoints. */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type {
  Course,
  CoursePayload,
  Faculty,
  FacultyPayload,
  Subject,
  SubjectPayload,
  Tag,
  TagPayload,
} from "@/types/catalog";

const BASE = "/api/v1";

export function listFaculties(slug: string): Promise<Faculty[]> {
  return apiFetch<Faculty[]>(`${BASE}/universities/${slug}/faculties`);
}

export function createFaculty(
  accessToken: string,
  slug: string,
  payload: FacultyPayload,
): Promise<Faculty> {
  return apiFetch<Faculty>(`${BASE}/universities/${slug}/faculties`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function listCourses(
  slug: string,
  limit = 20,
  offset = 0,
): Promise<Paginated<Course>> {
  return apiFetch<Paginated<Course>>(
    `${BASE}/universities/${slug}/courses?limit=${limit}&offset=${offset}`,
  );
}

export function createCourse(
  accessToken: string,
  slug: string,
  payload: CoursePayload,
): Promise<Course> {
  return apiFetch<Course>(`${BASE}/universities/${slug}/courses`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function getCourse(courseId: string): Promise<Course> {
  return apiFetch<Course>(`${BASE}/courses/${courseId}`);
}

export function listSubjects(courseId: string): Promise<Subject[]> {
  return apiFetch<Subject[]>(`${BASE}/courses/${courseId}/subjects`);
}

export function createSubject(
  accessToken: string,
  courseId: string,
  payload: SubjectPayload,
): Promise<Subject> {
  return apiFetch<Subject>(`${BASE}/courses/${courseId}/subjects`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}

export function getSubject(subjectId: string): Promise<Subject> {
  return apiFetch<Subject>(`${BASE}/subjects/${subjectId}`);
}

export function listTags(slug: string): Promise<Tag[]> {
  return apiFetch<Tag[]>(`${BASE}/universities/${slug}/tags`);
}

export function createTag(
  accessToken: string,
  slug: string,
  payload: TagPayload,
): Promise<Tag> {
  return apiFetch<Tag>(`${BASE}/universities/${slug}/tags`, {
    method: "POST",
    token: accessToken,
    body: payload,
  });
}
