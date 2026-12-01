"""Content reports, moderation resolution, suspensions and audit log."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession
from app.models.moderation import ReportStatus
from app.schemas.common import Page
from app.schemas.membership import MembershipPublic
from app.schemas.moderation import AuditLogPublic, ModerationActionPublic, ReportCreate, ReportPublic, ReportResolve, SuspendCreate
from app.services import moderation as moderation_service
from app.services import university as university_service

router = APIRouter(prefix="/reports", tags=["moderation"])
admin_router = APIRouter(prefix="/admin", tags=["moderation"])


@router.post("", response_model=ReportPublic, status_code=status.HTTP_201_CREATED, summary="Report content (active member)")
def create_report(payload: ReportCreate, db: DbSession, current_user: CurrentUser,
                  university: Annotated[str, Query(min_length=2)]) -> ReportPublic:
    tenant = university_service.get_by_slug(db, university)
    return ReportPublic.model_validate(moderation_service.create_report(db, reporter=current_user, university=tenant, payload=payload))


@admin_router.get("/reports", response_model=Page[ReportPublic], summary="List reports (admin only)")
def list_reports(db: DbSession, current_user: CurrentUser,
                 university: Annotated[str, Query(min_length=2)],
                 limit: Annotated[int, Query(ge=1, le=100)] = 20,
                 offset: Annotated[int, Query(ge=0)] = 0,
                 status_filter: Annotated[ReportStatus | None, Query(alias="status")] = None) -> Page[ReportPublic]:
    tenant = university_service.get_by_slug(db, university)
    items, total = moderation_service.list_reports(db, admin=current_user, university=tenant, limit=limit, offset=offset, status_filter=status_filter)
    return Page(items=[ReportPublic.model_validate(r) for r in items], total=total, limit=limit, offset=offset)


@admin_router.post("/reports/{report_id}/resolve", response_model=ModerationActionPublic, summary="Resolve a report (admin only)")
def resolve_report(report_id: uuid.UUID, payload: ReportResolve, db: DbSession, current_user: CurrentUser) -> ModerationActionPublic:
    report = moderation_service.get_report(db, report_id)
    return ModerationActionPublic.model_validate(moderation_service.resolve_report(db, report=report, moderator=current_user, payload=payload))


@admin_router.post("/universities/{university_id}/users/{user_id}/suspend", response_model=MembershipPublic, summary="Suspend a member (admin only)")
def suspend_user(university_id: uuid.UUID, user_id: uuid.UUID, payload: SuspendCreate, db: DbSession, current_user: CurrentUser) -> MembershipPublic:
    from app.core.exceptions import NotFound
    from app.models.university import University

    university = db.get(University, university_id)
    if university is None:
        raise NotFound("University not found.")
    membership = moderation_service.suspend_user(db, admin=current_user, university=university, user_id=user_id, reason=payload.reason)
    return MembershipPublic.model_validate(membership)


@admin_router.get("/audit-logs", response_model=Page[AuditLogPublic], summary="Audit log (admin only)")
def list_audit_logs(db: DbSession, current_user: CurrentUser,
                    university: Annotated[str, Query(min_length=2)],
                    limit: Annotated[int, Query(ge=1, le=100)] = 20,
                    offset: Annotated[int, Query(ge=0)] = 0) -> Page[AuditLogPublic]:
    tenant = university_service.get_by_slug(db, university)
    items, total = moderation_service.list_audit_logs(db, admin=current_user, university=tenant, limit=limit, offset=offset)
    return Page(items=[AuditLogPublic.model_validate(a) for a in items], total=total, limit=limit, offset=offset)
