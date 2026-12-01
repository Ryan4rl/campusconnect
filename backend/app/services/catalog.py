"""Academic catalog operations (faculties, courses, subjects, tags)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, NotFound
from app.core.slug import slugify, validate_slug
from app.models.catalog import Course, Faculty, Subject, Tag
from app.models.university import University
from app.models.user import User
from app.schemas.catalog import CourseCreate, FacultyCreate, SubjectCreate, TagCreate
from app.services.membership import require_university_admin


# --- Faculties -------------------------------------------------------------


def list_faculties(db: Session, university: University) -> list[Faculty]:
    return list(
        db.scalars(
            select(Faculty)
            .where(Faculty.university_id == university.id)
            .order_by(Faculty.name)
        )
    )


def create_faculty(
    db: Session, *, university: University, admin: User, payload: FacultyCreate
) -> Faculty:
    require_university_admin(db, admin, university.id)

    duplicate = db.scalar(
        select(Faculty).where(
            Faculty.university_id == university.id,
            (func.lower(Faculty.name) == payload.name.lower())
            | (Faculty.code == payload.code),
        )
    )
    if duplicate is not None:
        raise Conflict("A faculty with this name or code already exists.")

    faculty = Faculty(
        university_id=university.id,
        name=payload.name,
        code=payload.code,
        description=payload.description,
    )
    db.add(faculty)
    db.commit()
    db.refresh(faculty)
    return faculty


# --- Courses ---------------------------------------------------------------


def list_courses(
    db: Session, *, university: University, limit: int, offset: int
) -> tuple[list[Course], int]:
    query = select(Course).where(
        Course.university_id == university.id, Course.is_active.is_(True)
    )
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = list(
        db.scalars(query.order_by(Course.code).limit(limit).offset(offset))
    )
    return items, int(total or 0)


def get_course(db: Session, course_id: uuid.UUID) -> Course:
    course = db.get(Course, course_id)
    if course is None or not course.is_active:
        raise NotFound("Course not found.")
    return course


def create_course(
    db: Session, *, university: University, admin: User, payload: CourseCreate
) -> Course:
    require_university_admin(db, admin, university.id)

    faculty = db.get(Faculty, payload.faculty_id)
    if faculty is None or faculty.university_id != university.id:
        raise NotFound("Faculty not found in this university.")

    duplicate = db.scalar(
        select(Course).where(
            Course.university_id == university.id, Course.code == payload.code
        )
    )
    if duplicate is not None:
        raise Conflict("A course with this code already exists.")

    course = Course(
        university_id=university.id,
        faculty_id=faculty.id,
        code=payload.code,
        title=payload.title,
        description=payload.description,
        credits=payload.credits,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


# --- Subjects --------------------------------------------------------------


def list_subjects(db: Session, course: Course) -> list[Subject]:
    return list(
        db.scalars(
            select(Subject)
            .where(Subject.course_id == course.id)
            .order_by(Subject.name)
        )
    )


def get_subject(db: Session, subject_id: uuid.UUID) -> Subject:
    subject = db.get(Subject, subject_id)
    if subject is None:
        raise NotFound("Subject not found.")
    return subject


def create_subject(
    db: Session, *, course: Course, admin: User, payload: SubjectCreate
) -> Subject:
    require_university_admin(db, admin, course.university_id)

    duplicate = db.scalar(
        select(Subject).where(
            Subject.course_id == course.id,
            func.lower(Subject.name) == payload.name.lower(),
        )
    )
    if duplicate is not None:
        raise Conflict("A subject with this name already exists in the course.")

    subject = Subject(
        course_id=course.id,
        name=payload.name,
        code=payload.code,
        description=payload.description,
    )
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


# --- Tags ------------------------------------------------------------------


def list_tags(db: Session, university: University) -> list[Tag]:
    return list(
        db.scalars(
            select(Tag)
            .where(Tag.university_id == university.id)
            .order_by(Tag.name)
        )
    )


def create_tag(
    db: Session, *, university: University, admin: User, payload: TagCreate
) -> Tag:
    require_university_admin(db, admin, university.id)

    slug = validate_slug(payload.slug or slugify(payload.name))
    duplicate = db.scalar(
        select(Tag).where(Tag.university_id == university.id, Tag.slug == slug)
    )
    if duplicate is not None:
        raise Conflict("A tag with this slug already exists.")

    tag = Tag(university_id=university.id, name=payload.name, slug=slug)
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return tag
