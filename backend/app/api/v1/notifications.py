"""In-app notifications and preferences."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession
from app.schemas.common import Page
from app.schemas.notification import NotificationPreferencePublic, NotificationPreferenceUpdate, NotificationPublic
from app.services import notification as notification_service

router = APIRouter(prefix="/notifications", tags=["notifications"])
prefs_router = APIRouter(prefix="/users/me", tags=["notifications"])


@router.get("", response_model=Page[NotificationPublic], summary="My notifications")
def list_notifications(db: DbSession, current_user: CurrentUser,
                       limit: Annotated[int, Query(ge=1, le=100)] = 20,
                       offset: Annotated[int, Query(ge=0)] = 0,
                       unread_only: bool = False) -> Page[NotificationPublic]:
    items, total, _unread = notification_service.list_notifications(
        db, user=current_user, limit=limit, offset=offset, unread_only=unread_only)
    return Page(items=[NotificationPublic.model_validate(n) for n in items], total=total, limit=limit, offset=offset)


@router.post("/read-all", summary="Mark all notifications as read")
def mark_all_read(db: DbSession, current_user: CurrentUser) -> dict[str, int]:
    return {"updated": notification_service.mark_all_read(db, user=current_user)}


@router.post("/{notification_id}/read", response_model=NotificationPublic, summary="Mark a notification as read")
def mark_read(notification_id: uuid.UUID, db: DbSession, current_user: CurrentUser) -> NotificationPublic:
    return NotificationPublic.model_validate(
        notification_service.mark_read(db, user=current_user, notification_id=notification_id))


@prefs_router.get("/notification-preferences", response_model=NotificationPreferencePublic, summary="My notification preferences")
def get_preferences(db: DbSession, current_user: CurrentUser) -> NotificationPreferencePublic:
    return NotificationPreferencePublic.model_validate(
        notification_service.get_or_create_preferences(db, current_user.id))


@prefs_router.patch("/notification-preferences", response_model=NotificationPreferencePublic, summary="Update notification preferences")
def update_preferences(payload: NotificationPreferenceUpdate, db: DbSession, current_user: CurrentUser) -> NotificationPreferencePublic:
    pref = notification_service.update_preferences(db, user=current_user, changes=payload.model_dump(exclude_unset=True))
    return NotificationPreferencePublic.model_validate(pref)
