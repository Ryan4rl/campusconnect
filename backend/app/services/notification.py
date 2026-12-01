"""Notification fan-out, listing, read state and preferences."""

import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import NotFound
from app.core.time import utcnow
from app.models.notification import Notification, NotificationPreference, NotificationType
from app.models.user import User

_PREF_FIELD = {
    NotificationType.MESSAGE: "messages_enabled",
    NotificationType.ANNOUNCEMENT: "announcements_enabled",
    NotificationType.SERVICE_REQUEST: "service_requests_enabled",
}


def get_or_create_preferences(db: Session, user_id: uuid.UUID) -> NotificationPreference:
    pref = db.scalar(select(NotificationPreference).where(NotificationPreference.user_id == user_id))
    if pref is None:
        pref = NotificationPreference(user_id=user_id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def notify(db: Session, *, user_id: uuid.UUID, type: NotificationType, title: str,
           body: str | None = None, reference_id: uuid.UUID | None = None) -> Notification | None:
    """Create a notification unless the user disabled that type. Caller must not have an open transaction it expects to roll back."""
    pref = get_or_create_preferences(db, user_id)
    field = _PREF_FIELD.get(type)
    if field and not getattr(pref, field):
        return None
    notification = Notification(user_id=user_id, type=type, title=title, body=body, reference_id=reference_id)
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


def list_notifications(db: Session, *, user: User, limit: int, offset: int,
                       unread_only: bool = False) -> tuple[list[Notification], int, int]:
    query = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        query = query.where(Notification.read_at.is_(None))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    unread = db.scalar(select(func.count()).select_from(Notification).where(
        Notification.user_id == user.id, Notification.read_at.is_(None))) or 0
    items = list(db.scalars(query.order_by(Notification.created_at.desc()).limit(limit).offset(offset)))
    return items, int(total), int(unread)


def mark_read(db: Session, *, user: User, notification_id: uuid.UUID) -> Notification:
    notification = db.get(Notification, notification_id)
    if notification is None or notification.user_id != user.id:
        raise NotFound("Notification not found.")
    if notification.read_at is None:
        notification.read_at = utcnow()
        db.commit()
        db.refresh(notification)
    return notification


def mark_all_read(db: Session, *, user: User) -> int:
    result = db.execute(update(Notification).where(
        Notification.user_id == user.id, Notification.read_at.is_(None)
    ).values(read_at=utcnow()))
    db.commit()
    return int(result.rowcount or 0)


def update_preferences(db: Session, *, user: User, changes: dict) -> NotificationPreference:
    pref = get_or_create_preferences(db, user.id)
    for field, value in changes.items():
        if value is not None:
            setattr(pref, field, value)
    db.commit()
    db.refresh(pref)
    return pref
