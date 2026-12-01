"""Moderation rules: reports, resolution actions, suspensions, audit log."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, NotFound
from app.core.time import utcnow
from app.models.lost_found import LostItem, LostItemStatus
from app.models.membership import Membership, MembershipStatus
from app.models.moderation import (
    AuditLog, ModerationAction, ModerationActionType, Report, ReportStatus, ReportTargetType,
)
from app.models.announcement import Announcement
from app.models.membership import MembershipRole
from app.models.messaging import Message
from app.models.resource import Resource
from app.models.service import ServiceListing, ServiceListingStatus
from app.models.university import University
from app.models.user import User
from app.schemas.moderation import ReportCreate, ReportResolve
from app.services.membership import require_active_member, require_university_admin

# Maps report target types to (model, tenant attribute) for existence checks.
_TARGET_MODELS = {
    ReportTargetType.RESOURCE: Resource,
    ReportTargetType.LOST_ITEM: LostItem,
    ReportTargetType.SERVICE_LISTING: ServiceListing,
}


def _audit(db: Session, *, actor: User, university_id, action: str,
           target_type: str | None = None, target_id=None, detail: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor.id, university_id=university_id, action=action,
                    target_type=target_type, target_id=target_id, detail=detail, occurred_at=utcnow()))


def _target_tenant_id(db: Session, target_type: ReportTargetType, target_id: uuid.UUID):
    """Return the tenant id of a report target, or None when it does not exist."""
    if target_type == ReportTargetType.MESSAGE:
        message = db.get(Message, target_id)
        return message.conversation.university_id if message is not None else None
    model = _TARGET_MODELS.get(target_type) or {
        ReportTargetType.ANNOUNCEMENT: Announcement,
    }.get(target_type)
    if model is None:
        return None
    target = db.get(model, target_id)
    return target.university_id if target is not None else None


def _target_author_id(db: Session, report: Report):
    if report.target_type == ReportTargetType.RESOURCE:
        row = db.get(Resource, report.target_id)
        return row.author_id if row else None
    if report.target_type == ReportTargetType.LOST_ITEM:
        row = db.get(LostItem, report.target_id)
        return row.reporter_id if row else None
    if report.target_type == ReportTargetType.SERVICE_LISTING:
        row = db.get(ServiceListing, report.target_id)
        return row.provider_id if row else None
    if report.target_type == ReportTargetType.MESSAGE:
        row = db.get(Message, report.target_id)
        return row.sender_id if row else None
    row = db.get(Announcement, report.target_id)
    return row.author_id if row else None


def create_report(db: Session, *, reporter: User, university: University, payload: ReportCreate) -> Report:
    require_active_member(db, reporter, university.id)
    if _target_tenant_id(db, payload.target_type, payload.target_id) != university.id:
        raise NotFound("Reported content was not found in this university.")
    report = Report(university_id=university.id, reporter_id=reporter.id,
                    target_type=payload.target_type, target_id=payload.target_id, reason=payload.reason)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def list_reports(db: Session, *, admin: User, university: University, limit: int, offset: int,
                 status_filter=None) -> tuple[list[Report], int]:
    require_university_admin(db, admin, university.id)
    query = select(Report).where(Report.university_id == university.id)
    if status_filter is not None:
        query = query.where(Report.status == status_filter)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(db.scalars(query.order_by(Report.created_at.desc()).limit(limit).offset(offset)).unique())
    return items, int(total)


def get_report(db: Session, report_id: uuid.UUID) -> Report:
    report = db.get(Report, report_id)
    if report is None:
        raise NotFound("Report not found.")
    return report


def resolve_report(db: Session, *, report: Report, moderator: User, payload: ReportResolve) -> ModerationAction:
    require_university_admin(db, moderator, report.university_id)
    if report.status != ReportStatus.OPEN:
        raise Conflict("This report has already been resolved.")

    if payload.action == ModerationActionType.REMOVE_CONTENT:
        _remove_content(db, report)
    if payload.action == ModerationActionType.SUSPEND_USER:
        author_id = _target_author_id(db, report)
        if author_id is None:
            raise NotFound("Reported content was not found.")
        university = db.get(University, report.university_id)
        _suspend_membership(db, admin=moderator, university=university, user_id=author_id)

    report.status = (ReportStatus.DISMISSED if payload.action == ModerationActionType.DISMISS
                     else ReportStatus.RESOLVED)
    action = ModerationAction(report_id=report.id, university_id=report.university_id,
                              moderator_id=moderator.id, action=payload.action, note=payload.note)
    db.add(action)
    _audit(db, actor=moderator, university_id=report.university_id,
           action=f"report.{payload.action.value}", target_type=report.target_type.value,
           target_id=report.target_id, detail=payload.note)
    db.commit()
    db.refresh(action)
    return action


def _remove_content(db: Session, report: Report) -> None:
    if report.target_type == ReportTargetType.RESOURCE:
        resource = db.get(Resource, report.target_id)
        if resource is not None and resource.deleted_at is None:
            resource.deleted_at = utcnow()
    elif report.target_type == ReportTargetType.LOST_ITEM:
        item = db.get(LostItem, report.target_id)
        if item is not None:
            item.status = LostItemStatus.CLOSED
    elif report.target_type == ReportTargetType.SERVICE_LISTING:
        listing = db.get(ServiceListing, report.target_id)
        if listing is not None:
            listing.status = ServiceListingStatus.CLOSED
    elif report.target_type == ReportTargetType.MESSAGE:
        message = db.get(Message, report.target_id)
        if message is not None:
            db.delete(message)
    elif report.target_type == ReportTargetType.ANNOUNCEMENT:
        announcement = db.get(Announcement, report.target_id)
        if announcement is not None:
            db.delete(announcement)


def _suspend_membership(db: Session, *, admin: User, university: University, user_id: uuid.UUID) -> Membership:
    from app.core.exceptions import Forbidden

    if user_id == admin.id:
        raise Forbidden("You cannot suspend yourself.")
    membership = db.scalar(select(Membership).where(
        Membership.user_id == user_id, Membership.university_id == university.id))
    if membership is None:
        raise NotFound("Membership not found.")
    if membership.role == MembershipRole.UNIVERSITY_ADMIN:
        raise Forbidden("University admins cannot be suspended this way.")
    if membership.status == MembershipStatus.SUSPENDED:
        raise Conflict("This user is already suspended in this university.")
    membership.status = MembershipStatus.SUSPENDED
    return membership


def suspend_user(db: Session, *, admin: User, university: University, user_id: uuid.UUID,
                 reason: str | None) -> Membership:
    require_university_admin(db, admin, university.id)
    membership = _suspend_membership(db, admin=admin, university=university, user_id=user_id)
    db.add(ModerationAction(report_id=None, university_id=university.id,
                            moderator_id=admin.id, action=ModerationActionType.SUSPEND_USER, note=reason))
    _audit(db, actor=admin, university_id=university.id, action="user.suspend",
           target_type="user", target_id=user_id, detail=reason)
    db.commit()
    db.refresh(membership)
    return membership


def list_audit_logs(db: Session, *, admin: User, university: University, limit: int, offset: int) -> tuple[list[AuditLog], int]:
    require_university_admin(db, admin, university.id)
    query = select(AuditLog).where(AuditLog.university_id == university.id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(db.scalars(query.order_by(AuditLog.occurred_at.desc()).limit(limit).offset(offset)))
    return items, int(total)
