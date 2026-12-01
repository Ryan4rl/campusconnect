"""Study partner ads, study groups, join requests and sessions."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.models.study import PartnerAdStatus, PartnerMode
from app.schemas.common import Page
from app.schemas.study import (
    Decision,
    GroupJoinRequestCreate,
    GroupJoinRequestPublic,
    GroupMemberPublic,
    PartnerAdCreate,
    PartnerAdPublic,
    PartnerAdUpdate,
    PartnerResponseCreate,
    PartnerResponsePublic,
    StudyGroupCreate,
    StudyGroupPublic,
    StudyGroupUpdate,
    StudySessionCreate,
    StudySessionPublic,
    StudySessionUpdate,
)
from app.services import study as study_service
from app.services import university as university_service

router = APIRouter(prefix="/study", tags=["study"])


# ---------------------------------------------------------------------------
# Study partner ads
# ---------------------------------------------------------------------------


@router.get(
    "/partners", response_model=Page[PartnerAdPublic], summary="List partner ads"
)
def list_ads(
    db: DbSession,
    viewer: OptionalUser,
    university: Annotated[str, Query(min_length=2)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    ad_status: Annotated[PartnerAdStatus | None, Query(alias="status")] = None,
    mode: PartnerMode | None = None,
    course_id: uuid.UUID | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[PartnerAdPublic]:
    tenant = university_service.get_by_slug(db, university)
    items, total = study_service.list_ads(
        db,
        university=tenant,
        limit=limit,
        offset=offset,
        status=ad_status,
        mode=mode,
        course_id=course_id,
        q=q,
    )
    return Page(
        items=[PartnerAdPublic.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/partners",
    response_model=PartnerAdPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Post a study partner ad",
)
def create_ad(
    payload: PartnerAdCreate,
    db: DbSession,
    current_user: CurrentUser,
    university: Annotated[str, Query(min_length=2)],
) -> PartnerAdPublic:
    tenant = university_service.get_by_slug(db, university)
    ad = study_service.create_ad(
        db, author=current_user, university=tenant, payload=payload
    )
    return PartnerAdPublic.model_validate(ad)


@router.get(
    "/partners/{ad_id}", response_model=PartnerAdPublic, summary="Read a partner ad"
)
def get_ad(ad_id: uuid.UUID, db: DbSession, viewer: OptionalUser) -> PartnerAdPublic:
    return PartnerAdPublic.model_validate(study_service.get_ad(db, ad_id))


@router.patch(
    "/partners/{ad_id}", response_model=PartnerAdPublic, summary="Edit my partner ad"
)
def update_ad(
    ad_id: uuid.UUID,
    payload: PartnerAdUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> PartnerAdPublic:
    ad = study_service.get_ad(db, ad_id)
    updated = study_service.update_ad(db, ad=ad, actor=current_user, payload=payload)
    return PartnerAdPublic.model_validate(updated)


@router.get(
    "/partners/{ad_id}/responses",
    response_model=list[PartnerResponsePublic],
    summary="List responses to my ad",
)
def list_responses(
    ad_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> list[PartnerResponsePublic]:
    ad = study_service.get_ad(db, ad_id)
    return [
        PartnerResponsePublic.model_validate(item)
        for item in study_service.list_responses(db, ad=ad, actor=current_user)
    ]


@router.post(
    "/partners/{ad_id}/responses",
    response_model=PartnerResponsePublic,
    status_code=status.HTTP_201_CREATED,
    summary="Respond to a partner ad",
)
def respond(
    ad_id: uuid.UUID,
    payload: PartnerResponseCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> PartnerResponsePublic:
    ad = study_service.get_ad(db, ad_id)
    response = study_service.respond(db, ad=ad, responder=current_user, payload=payload)
    return PartnerResponsePublic.model_validate(response)


@router.put(
    "/partners/{ad_id}/responses/{response_id}",
    response_model=PartnerResponsePublic,
    summary="Accept or decline a response",
)
def decide_response(
    ad_id: uuid.UUID,
    response_id: uuid.UUID,
    payload: Decision,
    db: DbSession,
    current_user: CurrentUser,
) -> PartnerResponsePublic:
    ad = study_service.get_ad(db, ad_id)
    response = study_service.decide_response(
        db, ad=ad, response_id=response_id, actor=current_user, accept=payload.accept
    )
    return PartnerResponsePublic.model_validate(response)


# ---------------------------------------------------------------------------
# Study groups
# ---------------------------------------------------------------------------


@router.get("/groups", response_model=Page[StudyGroupPublic], summary="List study groups")
def list_groups(
    db: DbSession,
    university: Annotated[str, Query(min_length=2)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    course_id: uuid.UUID | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    include_inactive: bool = False,
) -> Page[StudyGroupPublic]:
    tenant = university_service.get_by_slug(db, university)
    items, total = study_service.list_groups(
        db,
        university=tenant,
        limit=limit,
        offset=offset,
        course_id=course_id,
        q=q,
        active_only=not include_inactive,
    )
    return Page(
        items=[StudyGroupPublic.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/groups",
    response_model=StudyGroupPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Create a study group",
)
def create_group(
    payload: StudyGroupCreate,
    db: DbSession,
    current_user: CurrentUser,
    university: Annotated[str, Query(min_length=2)],
) -> StudyGroupPublic:
    tenant = university_service.get_by_slug(db, university)
    group = study_service.create_group(
        db, creator=current_user, university=tenant, payload=payload
    )
    return StudyGroupPublic.model_validate(group)


@router.get(
    "/groups/{group_id}", response_model=StudyGroupPublic, summary="Read a study group"
)
def get_group(group_id: uuid.UUID, db: DbSession) -> StudyGroupPublic:
    return StudyGroupPublic.model_validate(study_service.get_group(db, group_id))


@router.patch(
    "/groups/{group_id}", response_model=StudyGroupPublic, summary="Edit a study group"
)
def update_group(
    group_id: uuid.UUID,
    payload: StudyGroupUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> StudyGroupPublic:
    group = study_service.get_group(db, group_id)
    updated = study_service.update_group(
        db, group=group, actor=current_user, payload=payload
    )
    return StudyGroupPublic.model_validate(updated)


@router.get(
    "/groups/{group_id}/members",
    response_model=list[GroupMemberPublic],
    summary="List group members",
)
def list_members(group_id: uuid.UUID, db: DbSession) -> list[GroupMemberPublic]:
    group = study_service.get_group(db, group_id)
    return [
        GroupMemberPublic.model_validate(item)
        for item in study_service.list_members(db, group=group)
    ]


@router.post(
    "/groups/{group_id}/join-requests",
    response_model=GroupJoinRequestPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Apply to join a study group",
)
def request_to_join(
    group_id: uuid.UUID,
    payload: GroupJoinRequestCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> GroupJoinRequestPublic:
    group = study_service.get_group(db, group_id)
    request = study_service.request_to_join(
        db, group=group, user=current_user, payload=payload
    )
    return GroupJoinRequestPublic.model_validate(request)


@router.get(
    "/groups/{group_id}/join-requests",
    response_model=list[GroupJoinRequestPublic],
    summary="List join requests (owner or admin)",
)
def list_join_requests(
    group_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> list[GroupJoinRequestPublic]:
    group = study_service.get_group(db, group_id)
    return [
        GroupJoinRequestPublic.model_validate(item)
        for item in study_service.list_join_requests(db, group=group, actor=current_user)
    ]


@router.put(
    "/groups/{group_id}/join-requests/{request_id}",
    response_model=GroupJoinRequestPublic,
    summary="Approve or reject a join request",
)
def decide_join_request(
    group_id: uuid.UUID,
    request_id: uuid.UUID,
    payload: Decision,
    db: DbSession,
    current_user: CurrentUser,
) -> GroupJoinRequestPublic:
    group = study_service.get_group(db, group_id)
    request = study_service.decide_join_request(
        db,
        group=group,
        request_id=request_id,
        actor=current_user,
        approve=payload.accept,
    )
    return GroupJoinRequestPublic.model_validate(request)


@router.delete(
    "/groups/{group_id}/members/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Leave a study group",
)
def leave_group(
    group_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> None:
    group = study_service.get_group(db, group_id)
    study_service.leave_group(db, group=group, user=current_user)


# ---------------------------------------------------------------------------
# Study sessions
# ---------------------------------------------------------------------------


@router.get(
    "/groups/{group_id}/sessions",
    response_model=Page[StudySessionPublic],
    summary="List scheduled study sessions",
)
def list_sessions(
    group_id: uuid.UUID,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[StudySessionPublic]:
    group = study_service.get_group(db, group_id)
    items, total = study_service.list_sessions(db, group=group, limit=limit, offset=offset)
    return Page(
        items=[StudySessionPublic.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/groups/{group_id}/sessions",
    response_model=StudySessionPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Schedule a study session (members only)",
)
def create_session(
    group_id: uuid.UUID,
    payload: StudySessionCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> StudySessionPublic:
    group = study_service.get_group(db, group_id)
    session = study_service.create_session(
        db, group=group, creator=current_user, payload=payload
    )
    return StudySessionPublic.model_validate(session)


@router.patch(
    "/groups/{group_id}/sessions/{session_id}",
    response_model=StudySessionPublic,
    summary="Edit a study session",
)
def update_session(
    group_id: uuid.UUID,
    session_id: uuid.UUID,
    payload: StudySessionUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> StudySessionPublic:
    group = study_service.get_group(db, group_id)
    session = study_service.get_session(db, group, session_id)
    updated = study_service.update_session(
        db, group=group, session=session, actor=current_user, payload=payload
    )
    return StudySessionPublic.model_validate(updated)


@router.delete(
    "/groups/{group_id}/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancel a study session",
)
def delete_session(
    group_id: uuid.UUID,
    session_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> None:
    group = study_service.get_group(db, group_id)
    session = study_service.get_session(db, group, session_id)
    study_service.delete_session(db, group=group, session=session, actor=current_user)
