"""Membership rules: applications, roles and university-scoped authorisation."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, Forbidden, InvalidStudentEmail, NotFound
from app.core.time import utcnow
from app.models.membership import (
    JoinRequest,
    JoinRequestStatus,
    Membership,
    MembershipRole,
    MembershipStatus,
)
from app.models.university import University
from app.models.user import User


def get_active_membership(
    db: Session, user_id: uuid.UUID, university_id: uuid.UUID
) -> Membership | None:
    return db.scalar(
        select(Membership).where(
            Membership.user_id == user_id,
            Membership.university_id == university_id,
            Membership.status == MembershipStatus.ACTIVE,
        )
    )


def require_active_member(
    db: Session, user: User, university_id: uuid.UUID
) -> Membership:
    """Authorise any active member of *this* university (tenant-scoped)."""
    membership = get_active_membership(db, user.id, university_id)
    if membership is None:
        raise Forbidden("You must be an active member of this university.")
    return membership


def require_university_admin(
    db: Session, user: User, university_id: uuid.UUID
) -> Membership:
    """Authorise an admin of *this* university (tenant-scoped)."""
    membership = get_active_membership(db, user.id, university_id)
    if membership is None or membership.role != MembershipRole.UNIVERSITY_ADMIN:
        raise Forbidden("University administrator role is required.")
    return membership


def list_for_user(db: Session, user_id: uuid.UUID) -> list[Membership]:
    return list(
        db.scalars(
            select(Membership)
            .where(Membership.user_id == user_id)
            .order_by(Membership.joined_at.desc())
        )
    )


def apply(
    db: Session,
    *,
    user: User,
    university: University,
    student_email: str | None,
    message: str | None,
) -> JoinRequest:
    """Submit an application to join a university."""
    active = get_active_membership(db, user.id, university.id)
    if active is not None:
        raise Conflict("You are already a member of this university.")

    pending = db.scalar(
        select(JoinRequest).where(
            JoinRequest.user_id == user.id,
            JoinRequest.university_id == university.id,
            JoinRequest.status == JoinRequestStatus.PENDING,
        )
    )
    if pending is not None:
        raise Conflict("A join request is already pending review.")

    verified_email = _verified_student_email(university, student_email)

    request = JoinRequest(
        user_id=user.id,
        university_id=university.id,
        student_email=verified_email,
        message=message,
        status=JoinRequestStatus.PENDING,
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


def decide(
    db: Session,
    *,
    admin: User,
    university_id: uuid.UUID,
    request_id: uuid.UUID,
    approve: bool,
) -> JoinRequest:
    """Approve or reject a join request. Requires admin rights on that tenant."""
    require_university_admin(db, admin, university_id)

    request = db.get(JoinRequest, request_id)
    if request is None or request.university_id != university_id:
        raise NotFound("Join request not found.")

    if request.status != JoinRequestStatus.PENDING:
        raise Conflict("This join request has already been reviewed.")

    if approve:
        university = db.get(University, university_id)
        if university is None:
            raise NotFound("University not found.")

        membership = db.scalar(
            select(Membership).where(
                Membership.user_id == request.user_id,
                Membership.university_id == university_id,
            )
        )
        if membership is None:
            membership = Membership(
                user_id=request.user_id,
                university_id=university_id,
                role=MembershipRole.STUDENT,
                status=MembershipStatus.ACTIVE,
            )
            db.add(membership)
        else:
            membership.status = MembershipStatus.ACTIVE

        membership.student_verified = (
            _verified_student_email(university, request.student_email) is not None
        )
        request.status = JoinRequestStatus.APPROVED
    else:
        request.status = JoinRequestStatus.REJECTED

    request.reviewed_by = admin.id
    request.reviewed_at = utcnow()
    db.commit()
    db.refresh(request)
    return request


def get_request(db: Session, request_id: uuid.UUID) -> JoinRequest:
    request = db.get(JoinRequest, request_id)
    if request is None:
        raise NotFound("Join request not found.")
    return request


def _verified_student_email(
    university: University, student_email: str | None
) -> str | None:
    """Return the normalised email when it satisfies the university domain."""
    domain = university.email_domain
    if not domain:
        return student_email

    if not student_email or not student_email.lower().endswith(f"@{domain}"):
        raise InvalidStudentEmail(
            f"A student email ending with @{domain} is required."
        )
    return student_email.lower()
