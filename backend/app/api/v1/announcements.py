"""University announcements and read state."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.schemas.announcement import AnnouncementCreate, AnnouncementPublic, AnnouncementUpdate
from app.schemas.common import Page
from app.services import announcement as announcement_service
from app.services import university as university_service

router = APIRouter(prefix="/announcements", tags=["announcements"])


def _public(db, a, user) -> AnnouncementPublic:
    data = AnnouncementPublic.model_validate(a)
    data.is_read = announcement_service.is_read(db, a, user)
    return data


@router.get("", response_model=Page[AnnouncementPublic], summary="List announcements")
def list_announcements(db: DbSession, viewer: OptionalUser,
                       university: Annotated[str, Query(min_length=2)],
                       limit: Annotated[int, Query(ge=1, le=100)] = 20,
                       offset: Annotated[int, Query(ge=0)] = 0) -> Page[AnnouncementPublic]:
    tenant = university_service.get_by_slug(db, university)
    items, total = announcement_service.list_announcements(db, university=tenant, user=viewer, limit=limit, offset=offset)
    return Page(items=[_public(db, a, viewer) for a in items], total=total, limit=limit, offset=offset)


@router.post("", response_model=AnnouncementPublic, status_code=status.HTTP_201_CREATED, summary="Publish an announcement (admin only)")
def create_announcement(payload: AnnouncementCreate, db: DbSession, current_user: CurrentUser,
                          university: Annotated[str, Query(min_length=2)]) -> AnnouncementPublic:
    tenant = university_service.get_by_slug(db, university)
    a = announcement_service.create_announcement(db, university=tenant, author=current_user, payload=payload)
    return _public(db, a, current_user)


@router.get("/{announcement_id}", response_model=AnnouncementPublic, summary="Read an announcement")
def get_announcement(announcement_id: uuid.UUID, db: DbSession, viewer: OptionalUser) -> AnnouncementPublic:
    return _public(db, announcement_service.get_announcement(db, announcement_id, viewer), viewer)


@router.patch("/{announcement_id}", response_model=AnnouncementPublic, summary="Edit an announcement (admin only)")
def update_announcement(announcement_id: uuid.UUID, payload: AnnouncementUpdate, db: DbSession, current_user: CurrentUser) -> AnnouncementPublic:
    a = announcement_service.get_announcement(db, announcement_id, current_user)
    return _public(db, announcement_service.update_announcement(db, announcement=a, actor=current_user, payload=payload), current_user)


@router.delete("/{announcement_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an announcement (admin only)")
def delete_announcement(announcement_id: uuid.UUID, db: DbSession, current_user: CurrentUser) -> None:
    a = announcement_service.get_announcement(db, announcement_id, current_user)
    announcement_service.delete_announcement(db, announcement=a, actor=current_user)


@router.post("/{announcement_id}/read", response_model=AnnouncementPublic, summary="Mark announcement as read")
def mark_read(announcement_id: uuid.UUID, db: DbSession, current_user: CurrentUser) -> AnnouncementPublic:
    a = announcement_service.get_announcement(db, announcement_id, current_user)
    announcement_service.mark_read(db, announcement=a, user=current_user)
    return _public(db, a, current_user)
