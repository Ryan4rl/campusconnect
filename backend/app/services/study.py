"""Study partner ads, groups, join requests and sessions business rules."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, Forbidden, InvalidInput, NotFound
from app.core.time import as_utc, utcnow
from app.models.catalog import Course
from app.models.membership import MembershipRole
from app.models.study import (
    GroupJoinRequest,
    GroupJoinStatus,
    GroupMember,
    GroupRole,
    PartnerAdStatus,
    PartnerResponse,
    ResponseStatus,
    StudyGroup,
    StudyPartnerAd,
    StudySession,
)
from app.models.university import University
from app.models.user import User
from app.schemas.study import (
    GroupJoinRequestCreate,
    PartnerAdCreate,
    PartnerAdUpdate,
    PartnerResponseCreate,
    StudyGroupCreate,
    StudyGroupUpdate,
    StudySessionCreate,
    StudySessionUpdate,
)
from app.services.membership import (
    get_active_membership,
    require_active_member,
    require_university_admin,
)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _validate_course(
    db: Session, course_id: uuid.UUID | None, university_id: uuid.UUID
) -> None:
    if course_id is None:
        return
    course = db.get(Course, course_id)
    if course is None or course.university_id != university_id:
        raise InvalidInput("Course does not belong to this university.")


def _is_group_owner_or_admin(db: Session, group: StudyGroup, user: User) -> bool:
    membership = get_active_membership(db, user.id, group.university_id)
    if membership is not None and membership.role == MembershipRole.UNIVERSITY_ADMIN:
        return True
    return _role(db, group, user) == GroupRole.OWNER


def _role(db: Session, group: StudyGroup, user: User) -> GroupRole | None:
    row = db.get(GroupMember, (group.id, user.id))
    return row.role if row is not None else None


def _require_group_owner_or_admin(db: Session, group: StudyGroup, user: User) -> None:
    if not _is_group_owner_or_admin(db, group, user):
        raise Forbidden("Only a group owner or university admin may do that.")


def _require_group_member(db: Session, group: StudyGroup, user: User) -> GroupMember:
    membership = db.get(GroupMember, (group.id, user.id))
    if membership is None:
        raise Forbidden("You must be a member of this group.")
    return membership


# ---------------------------------------------------------------------------
# Study partner ads
# ---------------------------------------------------------------------------


def list_ads(
    db: Session,
    *,
    university: University,
    limit: int,
    offset: int,
    status: str | None = None,
    mode: str | None = None,
    course_id: uuid.UUID | None = None,
    q: str | None = None,
) -> tuple[list[StudyPartnerAd], int]:
    query = select(StudyPartnerAd).where(
        StudyPartnerAd.university_id == university.id
    )
    if status:
        query = query.where(StudyPartnerAd.status == status)
    if mode:
        query = query.where(StudyPartnerAd.mode == mode)
    if course_id is not None:
        query = query.where(StudyPartnerAd.course_id == course_id)
    if q:
        pattern = f"%{q}%"
        query = query.where(
            or_(
                StudyPartnerAd.topic.ilike(pattern),
                StudyPartnerAd.message.ilike(pattern),
            )
        )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(
        db.scalars(
            query.order_by(StudyPartnerAd.created_at.desc()).limit(limit).offset(offset)
        )
    )
    return items, int(total)


def create_ad(
    db: Session, *, author: User, university: University, payload: PartnerAdCreate
) -> StudyPartnerAd:
    require_active_member(db, author, university.id)
    _validate_course(db, payload.course_id, university.id)
    ad = StudyPartnerAd(
        university_id=university.id,
        author_id=author.id,
        course_id=payload.course_id,
        topic=payload.topic,
        message=payload.message,
        mode=payload.mode,
    )
    db.add(ad)
    db.commit()
    db.refresh(ad)
    return ad


def get_ad(db: Session, ad_id: uuid.UUID) -> StudyPartnerAd:
    ad = db.get(StudyPartnerAd, ad_id)
    if ad is None:
        raise NotFound("Study partner ad not found.")
    return ad


def update_ad(
    db: Session, *, ad: StudyPartnerAd, actor: User, payload: PartnerAdUpdate
) -> StudyPartnerAd:
    if ad.author_id != actor.id:
        raise Forbidden("Only the author may edit this ad.")

    changes = payload.model_dump(exclude_unset=True)
    course_id = changes.get("course_id", ad.course_id)
    _validate_course(db, course_id, ad.university_id)

    for field, value in changes.items():
        setattr(ad, field, value)

    if ad.status == PartnerAdStatus.OPEN:
        ad.closed_at = None
    elif ad.closed_at is None:
        ad.closed_at = utcnow()

    db.commit()
    db.refresh(ad)
    return ad


def list_responses(
    db: Session, *, ad: StudyPartnerAd, actor: User
) -> list[PartnerResponse]:
    if ad.author_id != actor.id:
        require_university_admin(db, actor, ad.university_id)
    return list(
        db.scalars(
            select(PartnerResponse)
            .where(PartnerResponse.ad_id == ad.id)
            .order_by(PartnerResponse.created_at.asc())
        )
    )


def respond(
    db: Session, *, ad: StudyPartnerAd, responder: User, payload: PartnerResponseCreate
) -> PartnerResponse:
    require_active_member(db, responder, ad.university_id)
    if ad.author_id == responder.id:
        raise Forbidden("You cannot respond to your own ad.")
    if ad.status != PartnerAdStatus.OPEN:
        raise Conflict("This ad is no longer accepting responses.")

    existing = db.scalar(
        select(PartnerResponse).where(
            PartnerResponse.ad_id == ad.id,
            PartnerResponse.responder_id == responder.id,
        )
    )
    if existing is not None:
        raise Conflict("You have already responded to this ad.")

    response = PartnerResponse(
        ad_id=ad.id,
        responder_id=responder.id,
        message=payload.message,
        status=ResponseStatus.PENDING,
    )
    db.add(response)
    db.commit()
    db.refresh(response)
    return response


def decide_response(
    db: Session, *, ad: StudyPartnerAd, response_id: uuid.UUID, actor: User, accept: bool
) -> PartnerResponse:
    if ad.author_id != actor.id:
        require_university_admin(db, actor, ad.university_id)

    response = db.get(PartnerResponse, response_id)
    if response is None or response.ad_id != ad.id:
        raise NotFound("Response not found.")
    if response.status != ResponseStatus.PENDING:
        raise Conflict("This response has already been reviewed.")

    response.status = ResponseStatus.ACCEPTED if accept else ResponseStatus.DECLINED
    response.reviewed_at = utcnow()
    if accept:
        other_pending = db.scalars(
            select(PartnerResponse).where(
                PartnerResponse.ad_id == ad.id,
                PartnerResponse.id != response.id,
                PartnerResponse.status == ResponseStatus.PENDING,
            )
        ).all()
        for other in other_pending:
            other.status = ResponseStatus.DECLINED
            other.reviewed_at = response.reviewed_at
        ad.status = PartnerAdStatus.CLOSED
        ad.closed_at = response.reviewed_at

    db.commit()
    db.refresh(response)
    return response


# ---------------------------------------------------------------------------
# Study groups
# ---------------------------------------------------------------------------


def list_groups(
    db: Session,
    *,
    university: University,
    limit: int,
    offset: int,
    course_id: uuid.UUID | None = None,
    q: str | None = None,
    active_only: bool = True,
) -> tuple[list[StudyGroup], int]:
    query = select(StudyGroup).where(StudyGroup.university_id == university.id)
    if active_only:
        query = query.where(StudyGroup.is_active.is_(True))
    if course_id is not None:
        query = query.where(StudyGroup.course_id == course_id)
    if q:
        pattern = f"%{q}%"
        query = query.where(
            or_(StudyGroup.name.ilike(pattern), StudyGroup.description.ilike(pattern))
        )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(
        db.scalars(
            query.order_by(StudyGroup.created_at.desc()).limit(limit).offset(offset)
        ).unique()
    )
    return items, int(total)


def create_group(
    db: Session, *, creator: User, university: University, payload: StudyGroupCreate
) -> StudyGroup:
    require_active_member(db, creator, university.id)
    _validate_course(db, payload.course_id, university.id)
    group = StudyGroup(
        university_id=university.id,
        course_id=payload.course_id,
        created_by=creator.id,
        name=payload.name,
        description=payload.description,
        capacity=payload.capacity,
        is_active=True,
    )
    db.add(group)
    db.flush()
    db.add(GroupMember(group_id=group.id, user_id=creator.id, role=GroupRole.OWNER))
    db.commit()
    db.refresh(group)
    return group


def get_group(db: Session, group_id: uuid.UUID) -> StudyGroup:
    group = db.get(StudyGroup, group_id)
    if group is None:
        raise NotFound("Study group not found.")
    return group


def update_group(
    db: Session, *, group: StudyGroup, actor: User, payload: StudyGroupUpdate
) -> StudyGroup:
    _require_group_owner_or_admin(db, group, actor)
    changes = payload.model_dump(exclude_unset=True)
    course_id = changes.get("course_id", group.course_id)
    _validate_course(db, course_id, group.university_id)
    for field, value in changes.items():
        setattr(group, field, value)
    db.commit()
    db.refresh(group)
    return group


def list_members(db: Session, *, group: StudyGroup) -> list[GroupMember]:
    return list(
        db.scalars(
            select(GroupMember)
            .where(GroupMember.group_id == group.id)
            .order_by(GroupMember.joined_at.asc())
        )
    )


# ---------------------------------------------------------------------------
# Group join requests
# ---------------------------------------------------------------------------


def request_to_join(
    db: Session, *, group: StudyGroup, user: User, payload: GroupJoinRequestCreate
) -> GroupJoinRequest:
    require_active_member(db, user, group.university_id)
    if not group.is_active:
        raise Conflict("This group is no longer active.")
    if db.get(GroupMember, (group.id, user.id)) is not None:
        raise Conflict("You are already a member of this group.")
    pending = db.scalar(
        select(GroupJoinRequest).where(
            GroupJoinRequest.group_id == group.id,
            GroupJoinRequest.user_id == user.id,
            GroupJoinRequest.status == GroupJoinStatus.PENDING,
        )
    )
    if pending is not None:
        raise Conflict("A join request is already pending review.")

    request = GroupJoinRequest(
        group_id=group.id, user_id=user.id, message=payload.message
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


def list_join_requests(db: Session, *, group: StudyGroup, actor: User) -> list[GroupJoinRequest]:
    _require_group_owner_or_admin(db, group, actor)
    return list(
        db.scalars(
            select(GroupJoinRequest)
            .where(GroupJoinRequest.group_id == group.id)
            .order_by(GroupJoinRequest.created_at.desc())
        )
    )


def decide_join_request(
    db: Session,
    *,
    group: StudyGroup,
    request_id: uuid.UUID,
    actor: User,
    approve: bool,
) -> GroupJoinRequest:
    _require_group_owner_or_admin(db, group, actor)
    request = db.get(GroupJoinRequest, request_id)
    if request is None or request.group_id != group.id:
        raise NotFound("Join request not found.")
    if request.status != GroupJoinStatus.PENDING:
        raise Conflict("This join request has already been reviewed.")

    if approve:
        member_count = db.scalar(
            select(func.count())
            .select_from(GroupMember)
            .where(GroupMember.group_id == group.id)
        )
        if group.capacity is not None and int(member_count or 0) >= group.capacity:
            raise Conflict("This group is full.")
        if db.get(GroupMember, (group.id, request.user_id)) is None:
            db.add(
                GroupMember(
                    group_id=group.id,
                    user_id=request.user_id,
                    role=GroupRole.MEMBER,
                )
            )
        request.status = GroupJoinStatus.APPROVED
    else:
        request.status = GroupJoinStatus.REJECTED

    request.reviewed_by = actor.id
    request.reviewed_at = utcnow()
    db.commit()
    db.refresh(request)
    return request


def leave_group(db: Session, *, group: StudyGroup, user: User) -> None:
    membership = _require_group_member(db, group, user)
    if membership.role == GroupRole.OWNER:
        successor = db.scalar(
            select(GroupMember)
            .where(
                GroupMember.group_id == group.id,
                GroupMember.user_id != user.id,
            )
            .order_by(GroupMember.joined_at.asc())
        )
        if successor is None:
            group.is_active = False
        else:
            successor.role = GroupRole.OWNER
    db.delete(membership)
    db.commit()
    db.refresh(group)


# ---------------------------------------------------------------------------
# Study sessions
# ---------------------------------------------------------------------------


def list_sessions(
    db: Session, *, group: StudyGroup, limit: int, offset: int
) -> tuple[list[StudySession], int]:
    query = select(StudySession).where(StudySession.group_id == group.id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(
        db.scalars(
            query.order_by(StudySession.starts_at.asc()).limit(limit).offset(offset)
        )
    )
    return items, int(total)


def create_session(
    db: Session, *, group: StudyGroup, creator: User, payload: StudySessionCreate
) -> StudySession:
    _require_group_member(db, group, creator)
    require_active_member(db, creator, group.university_id)
    session = StudySession(
        group_id=group.id,
        created_by=creator.id,
        title=payload.title,
        description=payload.description,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        location=payload.location,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session(
    db: Session, group: StudyGroup, session_id: uuid.UUID
) -> StudySession:
    session = db.get(StudySession, session_id)
    if session is None or session.group_id != group.id:
        raise NotFound("Study session not found.")
    return session


def update_session(
    db: Session,
    *,
    group: StudyGroup,
    session: StudySession,
    actor: User,
    payload: StudySessionUpdate,
) -> StudySession:
    if session.created_by != actor.id:
        _require_group_owner_or_admin(db, group, actor)
    changes = payload.model_dump(exclude_unset=True)
    starts_at = changes.get("starts_at", session.starts_at)
    ends_at = changes.get("ends_at", session.ends_at)
    if as_utc(ends_at) <= as_utc(starts_at):
        raise InvalidInput("ends_at must be after starts_at.")
    for field, value in changes.items():
        setattr(session, field, value)
    db.commit()
    db.refresh(session)
    return session


def delete_session(
    db: Session, *, group: StudyGroup, session: StudySession, actor: User
) -> None:
    if session.created_by != actor.id:
        _require_group_owner_or_admin(db, group, actor)
    db.delete(session)
    db.commit()
