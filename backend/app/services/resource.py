"""Learning resource rules: sharing, discovery, bookmarks and ratings.

Every write is checked against the caller's active membership in the resource's
university. The tenant is never taken from a request body.
"""

import uuid

from sqlalchemy import func, select, update as sql_update
from sqlalchemy.orm import Session

from app.core.exceptions import Forbidden, InvalidInput, NotFound
from app.core.time import utcnow
from app.models.catalog import Course, Subject, Tag
from app.models.resource import Bookmark, Rating, Resource, ResourceKind
from app.models.university import University
from app.models.user import User
from app.schemas.resource import ResourceCreate, ResourcePublic, ResourceUpdate
from app.services import membership


# --- Tenant-scoped references ----------------------------------------------


def _resolve_tags(db: Session, university_id: uuid.UUID, tag_ids: list[uuid.UUID]) -> list[Tag]:
    tags: list[Tag] = []
    seen: set[uuid.UUID] = set()
    for tag_id in tag_ids:
        if tag_id in seen:
            continue
        seen.add(tag_id)
        tag = db.get(Tag, tag_id)
        if tag is None or tag.university_id != university_id:
            raise InvalidInput("Every tag must belong to this university.")
        tags.append(tag)
    return tags


def _resolve_course(
    db: Session, university_id: uuid.UUID, course_id: uuid.UUID
) -> Course:
    course = db.get(Course, course_id)
    if course is None or not course.is_active or course.university_id != university_id:
        raise InvalidInput("Course must be an active course of this university.")
    return course


def _resolve_subject(
    db: Session, course: Course, subject_id: uuid.UUID | None
) -> Subject | None:
    if subject_id is None:
        return None
    subject = db.get(Subject, subject_id)
    if subject is None or subject.course_id != course.id:
        raise InvalidInput("Subject must belong to the selected course.")
    return subject


def _require_owner_or_admin(db: Session, resource: Resource, actor: User) -> None:
    if resource.author_id != actor.id:
        membership.require_university_admin(db, actor, resource.university_id)


# --- Resources --------------------------------------------------------------


def create(
    db: Session, *, author: User, university: University, payload: ResourceCreate
) -> Resource:
    membership.require_active_member(db, author, university.id)

    course = _resolve_course(db, university.id, payload.course_id)
    subject = _resolve_subject(db, course, payload.subject_id)
    tags = _resolve_tags(db, university.id, payload.tag_ids)

    resource = Resource(
        university_id=university.id,
        author_id=author.id,
        course_id=course.id,
        subject_id=subject.id if subject else None,
        title=payload.title,
        description=payload.description,
        kind=payload.kind,
        url=payload.url if payload.kind == ResourceKind.LINK else None,
        content=payload.content if payload.kind == ResourceKind.TEXT else None,
        tags=tags,
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)
    return resource


def get(db: Session, resource_id: uuid.UUID) -> Resource:
    resource = db.get(Resource, resource_id)
    if resource is None or resource.deleted_at is not None:
        raise NotFound("Resource not found.")
    return resource


def list_resources(
    db: Session,
    *,
    university: University,
    limit: int,
    offset: int,
    course_id: uuid.UUID | None = None,
    subject_id: uuid.UUID | None = None,
    tag_id: uuid.UUID | None = None,
    q: str | None = None,
) -> tuple[list[Resource], int]:
    query = select(Resource).where(
        Resource.university_id == university.id,
        Resource.deleted_at.is_(None),
    )
    if course_id is not None:
        query = query.where(Resource.course_id == course_id)
    if subject_id is not None:
        query = query.where(Resource.subject_id == subject_id)
    if tag_id is not None:
        query = query.where(Resource.tags.any(Tag.id == tag_id))
    if q:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.where(Resource.title.ilike(f"%{escaped}%", escape="\\"))

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = list(
        db.scalars(
            query.order_by(Resource.created_at.desc()).limit(limit).offset(offset)
        ).unique()
    )
    return items, int(total or 0)


def update(
    db: Session, *, resource: Resource, actor: User, payload: ResourceUpdate
) -> Resource:
    _require_owner_or_admin(db, resource, actor)
    data = payload.model_dump(exclude_unset=True)
    tag_ids = data.pop("tag_ids", None)

    course = _resolve_course(
        db,
        resource.university_id,
        data.get("course_id", resource.course_id),
    )
    subject = _resolve_subject(
        db, course, data.get("subject_id", resource.subject_id)
    )

    kind = data.get("kind", resource.kind)
    if "kind" in data and kind != resource.kind:
        # Drop the previous kind's payload unless it is explicitly replaced.
        url = data.get("url") if kind == ResourceKind.LINK else None
        content = data.get("content") if kind == ResourceKind.TEXT else None
    else:
        url = data.get("url", resource.url)
        content = data.get("content", resource.content)

    if kind == ResourceKind.LINK:
        if not url:
            raise InvalidInput("url is required for link resources.")
        if content:
            raise InvalidInput("content is only valid for text resources.")
    else:
        if not content:
            raise InvalidInput("content is required for text resources.")
        if url:
            raise InvalidInput("url is only valid for link resources.")

    for field in ("title", "description"):
        if field in data:
            setattr(resource, field, data[field])

    resource.course_id = course.id
    resource.subject_id = subject.id if subject else None
    resource.kind = kind
    resource.url = url if kind == ResourceKind.LINK else None
    resource.content = content if kind == ResourceKind.TEXT else None
    if tag_ids is not None:
        resource.tags = _resolve_tags(db, resource.university_id, tag_ids)

    db.add(resource)
    db.commit()
    db.refresh(resource)
    return resource


def delete(db: Session, *, resource: Resource, actor: User) -> None:
    _require_owner_or_admin(db, resource, actor)
    resource.deleted_at = utcnow()
    db.add(resource)
    db.commit()


def record_download(db: Session, *, resource: Resource, user: User) -> Resource:
    membership.require_active_member(db, user, resource.university_id)
    db.execute(
        sql_update(Resource)
        .where(Resource.id == resource.id)
        .values(download_count=Resource.download_count + 1)
    )
    db.commit()
    db.refresh(resource)
    return resource


# --- Bookmarks --------------------------------------------------------------


def bookmark(db: Session, *, resource: Resource, user: User) -> None:
    membership.require_active_member(db, user, resource.university_id)
    if db.get(Bookmark, (user.id, resource.id)) is None:
        db.add(Bookmark(user_id=user.id, resource_id=resource.id))
        db.commit()


def unbookmark(db: Session, *, resource: Resource, user: User) -> None:
    existing = db.get(Bookmark, (user.id, resource.id))
    if existing is not None:
        db.delete(existing)
        db.commit()


def list_bookmarks(
    db: Session, *, user: User, limit: int, offset: int
) -> tuple[list[Resource], int]:
    query = (
        select(Resource)
        .join(Bookmark, Bookmark.resource_id == Resource.id)
        .where(Bookmark.user_id == user.id, Resource.deleted_at.is_(None))
    )
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = list(
        db.scalars(
            query.order_by(Bookmark.created_at.desc()).limit(limit).offset(offset)
        ).unique()
    )
    return items, int(total or 0)


# --- Ratings ----------------------------------------------------------------


def rate(db: Session, *, resource: Resource, user: User, score: int) -> None:
    membership.require_active_member(db, user, resource.university_id)
    rating = db.get(Rating, (user.id, resource.id))
    if rating is None:
        db.add(Rating(user_id=user.id, resource_id=resource.id, score=score))
    else:
        rating.score = score
    db.commit()


def unrate(db: Session, *, resource: Resource, user: User) -> None:
    rating = db.get(Rating, (user.id, resource.id))
    if rating is not None:
        db.delete(rating)
        db.commit()


# --- Response assembly ------------------------------------------------------


def _stats(db: Session, resources: list[Resource]) -> dict[uuid.UUID, tuple[float | None, int]]:
    ids = [resource.id for resource in resources]
    if not ids:
        return {}
    rows = db.execute(
        select(Rating.resource_id, func.avg(Rating.score), func.count(Rating.score))
        .where(Rating.resource_id.in_(ids))
        .group_by(Rating.resource_id)
    ).all()
    return {
        row[0]: (float(row[1]) if row[1] is not None else None, int(row[2] or 0))
        for row in rows
    }


def _viewer_state(
    db: Session, viewer: User | None, resources: list[Resource]
) -> tuple[set[uuid.UUID], dict[uuid.UUID, int]]:
    if viewer is None:
        return set(), {}
    ids = [resource.id for resource in resources]
    if not ids:
        return set(), {}

    bookmarks = set(
        db.scalars(
            select(Bookmark.resource_id).where(
                Bookmark.user_id == viewer.id, Bookmark.resource_id.in_(ids)
            )
        )
    )
    ratings = dict(
        db.execute(
            select(Rating.resource_id, Rating.score).where(
                Rating.user_id == viewer.id, Rating.resource_id.in_(ids)
            )
        ).all()
    )
    return bookmarks, ratings


def to_public_list(
    db: Session, resources: list[Resource], *, viewer: User | None = None
) -> list[ResourcePublic]:
    stats = _stats(db, resources)
    bookmarks, my_ratings = _viewer_state(db, viewer, resources)

    result: list[ResourcePublic] = []
    for resource in resources:
        rating_avg, rating_count = stats.get(resource.id, (None, 0))
        result.append(
            ResourcePublic.model_validate(resource).model_copy(
                update={
                    "rating_avg": rating_avg,
                    "rating_count": rating_count,
                    "is_bookmarked": resource.id in bookmarks,
                    "my_rating": my_ratings.get(resource.id),
                }
            )
        )
    return result


def to_public(
    db: Session, resource: Resource, *, viewer: User | None = None
) -> ResourcePublic:
    return to_public_list(db, [resource], viewer=viewer)[0]
