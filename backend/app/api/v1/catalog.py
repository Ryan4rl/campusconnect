"""Academic catalog endpoints, scoped by university slug wherever possible."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.catalog import (
    CourseCreate,
    CoursePublic,
    FacultyCreate,
    FacultyPublic,
    SubjectCreate,
    SubjectPublic,
    TagCreate,
    TagPublic,
)
from app.schemas.common import Page
from app.services import catalog
from app.services import university as university_service

router = APIRouter(tags=["catalog"])


@router.get(
    "/universities/{slug}/faculties",
    response_model=list[FacultyPublic],
    summary="List faculties of a university",
)
def list_faculties(slug: str, db: DbSession) -> list[FacultyPublic]:
    university = university_service.get_by_slug(db, slug)
    return [
        FacultyPublic.model_validate(item) for item in catalog.list_faculties(db, university)
    ]


@router.post(
    "/universities/{slug}/faculties",
    response_model=FacultyPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Add a faculty (university admin only)",
)
def create_faculty(
    slug: str, payload: FacultyCreate, db: DbSession, current_user: CurrentUser
) -> FacultyPublic:
    university = university_service.get_by_slug(db, slug)
    faculty = catalog.create_faculty(
        db, university=university, admin=current_user, payload=payload
    )
    return FacultyPublic.model_validate(faculty)


@router.get(
    "/universities/{slug}/courses",
    response_model=Page[CoursePublic],
    summary="List courses of a university",
)
def list_courses(
    slug: str,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[CoursePublic]:
    university = university_service.get_by_slug(db, slug)
    items, total = catalog.list_courses(db, university=university, limit=limit, offset=offset)
    return Page(
        items=[CoursePublic.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/universities/{slug}/courses",
    response_model=CoursePublic,
    status_code=status.HTTP_201_CREATED,
    summary="Add a course (university admin only)",
)
def create_course(
    slug: str, payload: CourseCreate, db: DbSession, current_user: CurrentUser
) -> CoursePublic:
    university = university_service.get_by_slug(db, slug)
    course = catalog.create_course(
        db, university=university, admin=current_user, payload=payload
    )
    return CoursePublic.model_validate(course)


@router.get("/courses/{course_id}", response_model=CoursePublic, summary="Read a course")
def get_course(course_id: uuid.UUID, db: DbSession) -> CoursePublic:
    return CoursePublic.model_validate(catalog.get_course(db, course_id))


@router.get(
    "/courses/{course_id}/subjects",
    response_model=list[SubjectPublic],
    summary="List subjects of a course",
)
def list_subjects(course_id: uuid.UUID, db: DbSession) -> list[SubjectPublic]:
    course = catalog.get_course(db, course_id)
    return [
        SubjectPublic.model_validate(item) for item in catalog.list_subjects(db, course)
    ]


@router.post(
    "/courses/{course_id}/subjects",
    response_model=SubjectPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Add a subject to a course (admin only)",
)
def create_subject(
    course_id: uuid.UUID, payload: SubjectCreate, db: DbSession, current_user: CurrentUser
) -> SubjectPublic:
    course = catalog.get_course(db, course_id)
    subject = catalog.create_subject(
        db, course=course, admin=current_user, payload=payload
    )
    return SubjectPublic.model_validate(subject)


@router.get(
    "/subjects/{subject_id}", response_model=SubjectPublic, summary="Read a subject"
)
def get_subject(subject_id: uuid.UUID, db: DbSession) -> SubjectPublic:
    return SubjectPublic.model_validate(catalog.get_subject(db, subject_id))


@router.get(
    "/universities/{slug}/tags",
    response_model=list[TagPublic],
    summary="List university tags",
)
def list_tags(slug: str, db: DbSession) -> list[TagPublic]:
    university = university_service.get_by_slug(db, slug)
    return [TagPublic.model_validate(item) for item in catalog.list_tags(db, university)]


@router.post(
    "/universities/{slug}/tags",
    response_model=TagPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Add a tag (university admin only)",
)
def create_tag(
    slug: str, payload: TagCreate, db: DbSession, current_user: CurrentUser
) -> TagPublic:
    university = university_service.get_by_slug(db, slug)
    tag = catalog.create_tag(db, university=university, admin=current_user, payload=payload)
    return TagPublic.model_validate(tag)
