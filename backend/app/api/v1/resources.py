"""Learning resource endpoints.

The tenant is supplied as a required `university` slug query parameter and is
resolved through the caller's membership for writes; it is never read from a
request body.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.schemas.common import Page
from app.schemas.resource import (
    RatingUpdate,
    ResourceCreate,
    ResourceDownload,
    ResourcePublic,
    ResourceUpdate,
)
from app.services import resource as resource_service
from app.services import university as university_service

router = APIRouter(prefix="/resources", tags=["resources"])
bookmarks_router = APIRouter(prefix="/users/me", tags=["resources"])


@router.get("", response_model=Page[ResourcePublic], summary="List university resources")
def list_resources(
    db: DbSession,
    viewer: OptionalUser,
    university: Annotated[str, Query(min_length=2)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    course_id: uuid.UUID | None = None,
    subject_id: uuid.UUID | None = None,
    tag_id: uuid.UUID | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[ResourcePublic]:
    tenant = university_service.get_by_slug(db, university)
    items, total = resource_service.list_resources(
        db,
        university=tenant,
        limit=limit,
        offset=offset,
        course_id=course_id,
        subject_id=subject_id,
        tag_id=tag_id,
        q=q,
    )
    return Page(
        items=resource_service.to_public_list(db, items, viewer=viewer),
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=ResourcePublic,
    status_code=status.HTTP_201_CREATED,
    summary="Share a resource with your university",
)
def create_resource(
    payload: ResourceCreate,
    db: DbSession,
    current_user: CurrentUser,
    university: Annotated[str, Query(min_length=2)],
) -> ResourcePublic:
    tenant = university_service.get_by_slug(db, university)
    resource = resource_service.create(
        db, author=current_user, university=tenant, payload=payload
    )
    return resource_service.to_public(db, resource, viewer=current_user)


@bookmarks_router.get(
    "/bookmarks",
    response_model=Page[ResourcePublic],
    summary="List my bookmarked resources",
)
def list_my_bookmarks(
    db: DbSession,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[ResourcePublic]:
    items, total = resource_service.list_bookmarks(
        db, user=current_user, limit=limit, offset=offset
    )
    return Page(
        items=resource_service.to_public_list(db, items, viewer=current_user),
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{resource_id}", response_model=ResourcePublic, summary="Read a resource")
def get_resource(
    resource_id: uuid.UUID, db: DbSession, viewer: OptionalUser
) -> ResourcePublic:
    resource = resource_service.get(db, resource_id)
    return resource_service.to_public(db, resource, viewer=viewer)


@router.patch("/{resource_id}", response_model=ResourcePublic, summary="Edit a resource")
def update_resource(
    resource_id: uuid.UUID,
    payload: ResourceUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> ResourcePublic:
    resource = resource_service.get(db, resource_id)
    updated = resource_service.update(
        db, resource=resource, actor=current_user, payload=payload
    )
    return resource_service.to_public(db, updated, viewer=current_user)


@router.delete(
    "/{resource_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a resource (author or university admin)",
)
def delete_resource(
    resource_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> None:
    resource = resource_service.get(db, resource_id)
    resource_service.delete(db, resource=resource, actor=current_user)


@router.get(
    "/{resource_id}/download",
    response_model=ResourceDownload,
    summary="Record a download and return the resource payload",
)
def download_resource(
    resource_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> ResourceDownload:
    resource = resource_service.get(db, resource_id)
    updated = resource_service.record_download(
        db, resource=resource, user=current_user
    )
    return ResourceDownload(
        id=updated.id,
        kind=updated.kind,
        url=updated.url,
        content=updated.content,
        download_count=updated.download_count,
    )


@router.put(
    "/{resource_id}/bookmark",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Bookmark a resource (idempotent)",
)
def bookmark_resource(
    resource_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> None:
    resource = resource_service.get(db, resource_id)
    resource_service.bookmark(db, resource=resource, user=current_user)


@router.delete(
    "/{resource_id}/bookmark",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a bookmark",
)
def unbookmark_resource(
    resource_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> None:
    resource = resource_service.get(db, resource_id)
    resource_service.unbookmark(db, resource=resource, user=current_user)


@router.put(
    "/{resource_id}/rating",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Rate a resource 1-5 (idempotent upsert)",
)
def rate_resource(
    resource_id: uuid.UUID,
    payload: RatingUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> None:
    resource = resource_service.get(db, resource_id)
    resource_service.rate(
        db, resource=resource, user=current_user, score=payload.score
    )


@router.delete(
    "/{resource_id}/rating",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove my rating",
)
def unrate_resource(
    resource_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> None:
    resource = resource_service.get(db, resource_id)
    resource_service.unrate(db, resource=resource, user=current_user)
