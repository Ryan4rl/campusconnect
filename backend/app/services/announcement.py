"""Announcement rules: admin publishing, audience targeting, read state."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import Forbidden, NotFound
from app.core.time import utcnow
from app.models.announcement import Announcement, AnnouncementAudience, AnnouncementRead
from app.models.membership import MembershipRole
from app.models.university import University
from app.models.user import User
from app.schemas.announcement import AnnouncementCreate, AnnouncementUpdate
from app.models.membership import Membership, MembershipStatus
from app.models.notification import NotificationType
from app.services import notification as notification_service
from app.services.membership import get_active_membership, require_university_admin


def _visible(db: Session, announcement: Announcement, user: User | None) -> bool:
    if user is None:
        return announcement.audience == AnnouncementAudience.ALL
    membership = get_active_membership(db, user.id, announcement.university_id)
    if membership is None:
        return announcement.audience == AnnouncementAudience.ALL
    if announcement.audience == AnnouncementAudience.ALL:
        return True
    if announcement.audience == AnnouncementAudience.ADMINS:
        return membership.role == MembershipRole.UNIVERSITY_ADMIN
    return membership.role == MembershipRole.STUDENT


def list_announcements(db: Session, *, university: University, user: User | None,
                       limit: int, offset: int) -> tuple[list[Announcement], int]:
    query = select(Announcement).where(Announcement.university_id == university.id)
    now = utcnow()
    query = query.where((Announcement.expires_at.is_(None)) | (Announcement.expires_at > now))
    items_all = list(db.scalars(query.order_by(Announcement.pinned.desc(), Announcement.created_at.desc())).unique())
    visible = [a for a in items_all if _visible(db, a, user)]
    return visible[offset:offset + limit], len(visible)


def create_announcement(db: Session, *, university: University, author: User,
                        payload: AnnouncementCreate) -> Announcement:
    require_university_admin(db, author, university.id)
    announcement = Announcement(university_id=university.id, author_id=author.id, **payload.model_dump())
    db.add(announcement)
    db.commit()
    db.refresh(announcement)
    members = db.scalars(select(Membership).where(
        Membership.university_id == university.id, Membership.status == MembershipStatus.ACTIVE)).all()
    for member in members:
        if member.user_id == author.id:
            continue
        if announcement.audience == AnnouncementAudience.STUDENTS and member.role != MembershipRole.STUDENT:
            continue
        if announcement.audience == AnnouncementAudience.ADMINS and member.role != MembershipRole.UNIVERSITY_ADMIN:
            continue
        notification_service.notify(db, user_id=member.user_id, type=NotificationType.ANNOUNCEMENT,
                                    title=payload.title, body=payload.body[:200], reference_id=announcement.id)
    db.commit()
    return announcement


def get_announcement(db: Session, announcement_id: uuid.UUID, user: User | None = None) -> Announcement:
    announcement = db.get(Announcement, announcement_id)
    if announcement is None:
        raise NotFound("Announcement not found.")
    if announcement.expires_at is not None and announcement.expires_at <= utcnow():
        raise NotFound("Announcement not found.")
    if not _visible(db, announcement, user):
        raise Forbidden("This announcement is not visible to you.")
    return announcement


def update_announcement(db: Session, *, announcement: Announcement, actor: User,
                        payload: AnnouncementUpdate) -> Announcement:
    require_university_admin(db, actor, announcement.university_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(announcement, field, value)
    db.commit()
    db.refresh(announcement)
    return announcement


def delete_announcement(db: Session, *, announcement: Announcement, actor: User) -> None:
    require_university_admin(db, actor, announcement.university_id)
    from app.services.moderation import _audit

    _audit(db, actor=actor, university_id=announcement.university_id,
           action="announcement.delete", target_type="announcement", target_id=announcement.id)
    db.delete(announcement)
    db.commit()


def is_read(db: Session, announcement: Announcement, user: User | None) -> bool:
    if user is None:
        return False
    return db.scalar(select(AnnouncementRead).where(
        AnnouncementRead.announcement_id == announcement.id, AnnouncementRead.user_id == user.id)) is not None


def mark_read(db: Session, *, announcement: Announcement, user: User) -> Announcement:
    membership = get_active_membership(db, user.id, announcement.university_id)
    if membership is None:
        raise Forbidden("You must be an active member of this university.")
    if not is_read(db, announcement, user):
        db.add(AnnouncementRead(announcement_id=announcement.id, user_id=user.id, read_at=utcnow()))
        db.commit()
    return announcement
