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


def create_report(db: Session, *, reporter: User, university: University, payload: ReportCreate) -> Report:
    require_active_member(db, reporter, university.id)
    model = _TARGET_MODELS.get(payload.target_type)
    if model is not None:
        target = db.get(model, payload.target_id)
        if target is None or target.university_id != university.id:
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
        raise Conflict("Suspend the content author via the suspend endpoint instead.")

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


def suspend_user(db: Session, *, admin: User, university: University, user_id: uuid.UUID,
                 reason: str | None) -> Membership:
    require_university_admin(db, admin, university.id)
    membership = db.scalar(select(Membership).where(
        Membership.user_id == user_id, Membership.university_id == university.id))
    if membership is None:
        raise NotFound("Membership not found.")
    if membership.status == MembershipStatus.SUSPENDED:
        raise Conflict("This user is already suspended in this university.")
    membership.status = MembershipStatus.SUSPENDED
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
